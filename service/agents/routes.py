"""
Agent endpoints — the specialist "employees" and the shared task board.

  GET   /api/agents/attribution     — run the Attribution Analyst (Pro/trial, metered)
  GET   /api/agents/tasks           — the founder's open task board
  PATCH /api/agents/tasks/{id}      — founder acts on a task (done / dismissed / approve …)
  GET   /api/agents/standup         — the latest cached daily standup
  POST  /api/agents/standup/run     — recompute the standup now (Pro/trial, metered)
"""

import json
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from service.database import get_db
from service.auth.deps import get_current_brand
from service.cache import get_redis
from service.db.crud import get_brand_by_id
from service.chat.aggregator import fetch_unified_snapshot, load_prev_unified_snapshot
from service.chat.metrics import compute_derived_metrics
from service.chat.recommendations import generate_alerts
from service.chat.ratelimit import check_chat_limit
from service.agents.attribution import run_attribution_analyst, AttributionAnalysis
from service.agents.chief_of_staff import run_standup, Standup
from service.agents.market_scout import run_market_scout, MarketScoutReport
from service.agents.store import (
    list_tasks,
    update_task_status,
    get_task,
    create_task,
    assign_task,
    log_audit,
    TaskOut,
)
from service.agents.write_exec import execute_action

router = APIRouter()


class TaskStatusUpdate(BaseModel):
    status: str  # todo | scheduled | blocked | waiting_approval | done | dismissed


class TaskCreate(BaseModel):
    title: str
    detail: str | None = None
    assignee: str | None = None  # employee key → delegate; null → founder's own to-do
    severity: str | None = None  # critical | warning | info


class TaskAssign(BaseModel):
    assignee: str | None = None  # employee key, or null to hand it back to the founder


# ─── Attribution Analyst ───────────────────────────────────────────────────────


@router.get("/attribution", response_model=AttributionAnalysis)
async def attribution_analyst(
    # Same gate as chat: Pro/trial only, and it consumes one daily message
    # (this makes a reasoning-tier Opus call).
    brand_id: str = Depends(check_chat_limit),
    db: AsyncSession = Depends(get_db),
    days: int = Query(30, ge=7, le=90),
):
    """Run the Attribution Analyst over the brand's current cross-channel snapshot."""
    brand = await get_brand_by_id(db, brand_id)
    snapshot = await fetch_unified_snapshot(brand_id, days, db)
    metrics = compute_derived_metrics(snapshot, brand=brand)
    return await run_attribution_analyst(snapshot, metrics, brand=brand)


@router.get("/market-scout", response_model=MarketScoutReport)
async def market_scout_ep(
    brand_id: str = Depends(check_chat_limit),  # Pro/trial + metered (web-search call)
    db: AsyncSession = Depends(get_db),
):
    """Run the Market Scout for the logged-in brand — outward competitor/trend research."""
    brand = await get_brand_by_id(db, brand_id)
    return await run_market_scout(brand.category or "d2c", brand_name=brand.name)


# ─── Task board ─────────────────────────────────────────────────────────────────


@router.get("/tasks", response_model=list[TaskOut])
async def get_tasks(
    brand_id: str = Depends(get_current_brand),
    db: AsyncSession = Depends(get_db),
    include_closed: bool = Query(False),
):
    """The founder's task board — open items by default, everything with ?include_closed=true."""
    tasks = await list_tasks(db, brand_id, include_closed=include_closed)
    return [TaskOut.model_validate(t) for t in tasks]


@router.post("/tasks", response_model=TaskOut, status_code=201)
async def new_task(
    body: TaskCreate,
    brand_id: str = Depends(get_current_brand),
    db: AsyncSession = Depends(get_db),
):
    """Founder adds a task from The Desk — own to-do, or delegated to an employee."""
    title = body.title.strip()
    if not title:
        raise HTTPException(status_code=400, detail="Title is required")
    task = await create_task(
        db,
        brand_id,
        title=title,
        detail=(body.detail or None),
        assignee=body.assignee,
        severity=body.severity,
    )
    return TaskOut.model_validate(task)


@router.patch("/tasks/{task_id}/assign", response_model=TaskOut)
async def assign_task_ep(
    task_id: str,
    body: TaskAssign,
    brand_id: str = Depends(get_current_brand),
    db: AsyncSession = Depends(get_db),
):
    """Delegate a task to an employee, or hand it back (assignee=null)."""
    task = await assign_task(db, task_id, brand_id, body.assignee)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return TaskOut.model_validate(task)


@router.patch("/tasks/{task_id}", response_model=TaskOut)
async def patch_task(
    task_id: str,
    body: TaskStatusUpdate,
    brand_id: str = Depends(get_current_brand),
    db: AsyncSession = Depends(get_db),
):
    """Founder acts on a task — mark done, dismiss, approve, etc."""
    try:
        task = await update_task_status(db, task_id, brand_id, body.status)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return TaskOut.model_validate(task)


# ─── Approval-gated writes ──────────────────────────────────────────────────────


@router.post("/tasks/{task_id}/approve", response_model=TaskOut)
async def approve_task(
    task_id: str,
    brand_id: str = Depends(get_current_brand),
    db: AsyncSession = Depends(get_db),
):
    """Founder approves a proposed write. Runs the executor under the spend cap.

    NOTE: live vendor writes are OFF until Meta/Google write scopes clear app review —
    approval currently runs the full cap + audit path as a dry-run (see write_exec).
    """
    task = await get_task(db, task_id, brand_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    if task.owner != "approval" or task.status != "waiting_approval":
        raise HTTPException(status_code=400, detail="This task is not awaiting approval")

    brand = await get_brand_by_id(db, brand_id)
    result = await execute_action(db, brand, task.payload or {})
    now = datetime.now(timezone.utc)
    await log_audit(
        db,
        brand_id,
        actor="founder",
        action="approve",
        target=str(task.id),
        detail={
            "kind": (task.payload or {}).get("kind"),
            "ok": result.ok,
            "executed": result.executed,
            "message": result.message,
        },
    )
    task.status = "done" if result.ok else "blocked"
    task.resolved_at = now if result.ok else None
    task.detail = f"{task.detail or ''}\n\n[{now.isoformat()}] {result.message}".strip()
    task.updated_at = now
    await db.commit()
    await db.refresh(task)
    return TaskOut.model_validate(task)


@router.post("/tasks/{task_id}/reject", response_model=TaskOut)
async def reject_task(
    task_id: str,
    brand_id: str = Depends(get_current_brand),
    db: AsyncSession = Depends(get_db),
):
    """Founder rejects a proposed write — dismissed and not resurfaced."""
    task = await get_task(db, task_id, brand_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    if task.owner != "approval" or task.status != "waiting_approval":
        raise HTTPException(status_code=400, detail="This task is not awaiting approval")

    now = datetime.now(timezone.utc)
    task.status = "dismissed"
    task.resolved_at = now
    task.updated_at = now
    await log_audit(
        db,
        brand_id,
        actor="founder",
        action="reject",
        target=str(task.id),
        detail={"kind": (task.payload or {}).get("kind")},
    )
    await db.commit()
    await db.refresh(task)
    return TaskOut.model_validate(task)


# ─── Standup ────────────────────────────────────────────────────────────────────


@router.get("/standup", response_model=Standup)
async def get_standup(
    brand_id: str = Depends(get_current_brand),
    db: AsyncSession = Depends(get_db),
):
    """Return the latest cached standup (produced on the 6h heartbeat)."""
    r = await get_redis()
    raw = await r.get(f"standup:{brand_id}")
    if not raw:
        raise HTTPException(
            status_code=404,
            detail="No standup yet — it's generated on the 6h cycle, or POST /standup/run to compute one now.",
        )
    return Standup(**json.loads(raw))


@router.post("/standup/run", response_model=Standup)
async def run_standup_now(
    brand_id: str = Depends(check_chat_limit),  # Pro/trial + metered (Opus call)
    db: AsyncSession = Depends(get_db),
    days: int = Query(30, ge=7, le=90),
):
    """Recompute the standup now — synthesizes tasks + summary from live data."""
    brand = await get_brand_by_id(db, brand_id)
    snapshot = await fetch_unified_snapshot(brand_id, days, db)
    prev = await load_prev_unified_snapshot(brand_id, db, days_ago=7)
    metrics = compute_derived_metrics(snapshot, brand=brand)
    alerts = generate_alerts(snapshot, metrics, brand=brand, prev_snapshot=prev)
    return await run_standup(db, brand, snapshot, metrics, alerts)
