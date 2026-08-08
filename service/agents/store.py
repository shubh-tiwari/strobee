"""
Task + audit persistence for the agent layer.

Kept separate from service/db/crud.py so the agent engine owns its own storage
concerns. All functions take an AsyncSession.
"""

import uuid
from datetime import datetime, timezone
from typing import Optional

from pydantic import BaseModel, ConfigDict
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from service.db.models import Task, AuditLog


# Statuses that mean "open / still needs attention".
OPEN_STATUSES = ("todo", "scheduled", "blocked", "waiting_approval")
# Sources the Chief-of-Staff is allowed to auto-close when the condition clears.
ENGINE_SOURCES = ("alert_engine", "attribution_analyst", "chief_of_staff")
_VALID_STATUSES = OPEN_STATUSES + ("done", "dismissed")


# ─── Serialization ─────────────────────────────────────────────────────────────


class TaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    detail: Optional[str] = None
    phase: Optional[str] = None
    owner: str
    created_by: str
    assignee: Optional[str] = None
    status: str
    severity: Optional[str] = None
    schedule: Optional[str] = None
    dedup_key: str
    created_at: datetime
    updated_at: datetime
    resolved_at: Optional[datetime] = None


# ─── Tasks ──────────────────────────────────────────────────────────────────────


async def upsert_task(
    db: AsyncSession,
    brand_id: str,
    *,
    dedup_key: str,
    title: str,
    detail: Optional[str] = None,
    owner: str = "founder",
    created_by: str = "chief_of_staff",
    status: str = "todo",
    severity: Optional[str] = None,
    phase: str = "growth",
    payload: Optional[dict] = None,
    evidence: Optional[dict] = None,
) -> Task:
    """Insert a task, or update the existing one for (brand_id, dedup_key).

    Re-opens a resolved ('done') task if the condition recurs, but respects a
    founder 'dismissed' — a dismissed issue stays dismissed and is not resurfaced.
    Does NOT commit (the caller batches a synth run into one commit).
    """
    result = await db.execute(
        select(Task).where(
            Task.brand_id == uuid.UUID(brand_id),
            Task.dedup_key == dedup_key,
        )
    )
    existing = result.scalar_one_or_none()

    if existing:
        existing.title = title
        existing.detail = detail
        existing.owner = owner
        existing.created_by = created_by
        existing.severity = severity
        existing.phase = phase
        if payload is not None:
            existing.payload = payload
        if evidence is not None:
            existing.evidence = evidence
        existing.updated_at = datetime.now(timezone.utc)
        # Reopen if it had been auto-resolved; leave founder-dismissed alone.
        if existing.status == "done":
            existing.status = status
            existing.resolved_at = None
        return existing

    task = Task(
        brand_id=uuid.UUID(brand_id),
        dedup_key=dedup_key,
        title=title,
        detail=detail,
        owner=owner,
        created_by=created_by,
        severity=severity,
        phase=phase,
        status=status,
        payload=payload or {},
        evidence=evidence or {},
    )
    db.add(task)
    return task


async def create_task(
    db: AsyncSession,
    brand_id: str,
    *,
    title: str,
    detail: Optional[str] = None,
    assignee: Optional[str] = None,
    severity: Optional[str] = None,
    schedule: Optional[str] = None,
) -> Task:
    """Founder creates a task (from The Desk, or via chat).

    Own to-do → owner='founder'. Delegated to an employee → owner='agent' with an
    assignee (derived here so every caller is consistent). A `schedule` string
    (e.g. "every Monday", "tomorrow 9am") parks it as 'scheduled' with the recurrence
    stashed in payload — the dispatcher that fires it lands in slice 2. Gets a unique
    dedup_key so it never collides with the engine's upserts. Commits.
    """
    task = Task(
        brand_id=uuid.UUID(brand_id),
        dedup_key=f"founder:{uuid.uuid4()}",
        title=title,
        detail=detail,
        owner="agent" if assignee else "founder",
        created_by="founder",
        assignee=assignee,
        severity=severity,
        phase="growth",
        status="scheduled" if schedule else "todo",
        payload={"schedule": schedule} if schedule else {},
        evidence={},
    )
    db.add(task)
    await db.commit()
    await db.refresh(task)
    return task


async def assign_task(
    db: AsyncSession, task_id: str, brand_id: str, assignee: Optional[str]
) -> Optional[Task]:
    """Delegate a task to an employee (or clear it). Returns None if not found."""
    task = await get_task(db, task_id, brand_id)
    if task is None:
        return None
    task.assignee = assignee
    task.owner = "agent" if assignee else "founder"
    task.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(task)
    return task


async def close_stale_tasks(
    db: AsyncSession, brand_id: str, active_dedup_keys: set[str]
) -> int:
    """Mark auto-generated open tasks 'done' when their condition no longer fires.

    Only touches engine-created tasks — founder-created or manually-modified tasks
    are never auto-closed. Does NOT commit.
    """
    result = await db.execute(
        select(Task).where(
            Task.brand_id == uuid.UUID(brand_id),
            Task.status.in_(OPEN_STATUSES),
            Task.created_by.in_(ENGINE_SOURCES),
        )
    )
    closed = 0
    for task in result.scalars().all():
        if task.dedup_key not in active_dedup_keys:
            task.status = "done"
            task.resolved_at = datetime.now(timezone.utc)
            task.updated_at = task.resolved_at
            closed += 1
    return closed


async def list_tasks(
    db: AsyncSession, brand_id: str, include_closed: bool = False
) -> list[Task]:
    stmt = select(Task).where(Task.brand_id == uuid.UUID(brand_id))
    if not include_closed:
        stmt = stmt.where(Task.status.in_(OPEN_STATUSES))
    stmt = stmt.order_by(desc(Task.updated_at))
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def get_task(db: AsyncSession, task_id: str, brand_id: str) -> Optional[Task]:
    result = await db.execute(
        select(Task).where(
            Task.id == uuid.UUID(task_id),
            Task.brand_id == uuid.UUID(brand_id),
        )
    )
    return result.scalar_one_or_none()


async def update_task_status(
    db: AsyncSession, task_id: str, brand_id: str, status: str
) -> Optional[Task]:
    """Founder action on a task. Returns None if not found; raises ValueError on bad status."""
    if status not in _VALID_STATUSES:
        raise ValueError(f"invalid status: {status}")
    task = await get_task(db, task_id, brand_id)
    if task is None:
        return None
    task.status = status
    task.updated_at = datetime.now(timezone.utc)
    task.resolved_at = task.updated_at if status in ("done", "dismissed") else None
    await db.commit()
    await db.refresh(task)
    return task


# ─── Audit ──────────────────────────────────────────────────────────────────────


async def log_audit(
    db: AsyncSession,
    brand_id: Optional[str],
    actor: str,
    action: str,
    target: Optional[str] = None,
    detail: Optional[dict] = None,
) -> None:
    """Append an audit row. Does NOT commit (batched by the caller)."""
    db.add(
        AuditLog(
            brand_id=uuid.UUID(brand_id) if brand_id else None,
            actor=actor,
            action=action,
            target=target,
            detail=detail or {},
        )
    )
