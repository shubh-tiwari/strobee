"""
Reusable database query functions.
All functions take an AsyncSession and return ORM objects.
"""

import uuid
from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import select, update, desc
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.dialects.postgresql import insert as pg_insert

from service.db.models import Brand, Integration, Snapshot, CSVUpload, ConversationDB, WeeklyReport
from service.crypto import encrypt, decrypt, encrypt_dict, decrypt_dict


# ─── Brands ──────────────────────────────────────────────────────────────────


async def get_brand_by_email(db: AsyncSession, email: str) -> Optional[Brand]:
    result = await db.execute(select(Brand).where(Brand.email == email))
    return result.scalar_one_or_none()


async def get_brand_by_id(db: AsyncSession, brand_id: str) -> Optional[Brand]:
    result = await db.execute(
        select(Brand).where(Brand.id == uuid.UUID(brand_id))
    )
    return result.scalar_one_or_none()


async def create_brand(
    db: AsyncSession, name: str, email: str, password_hash: str
) -> Brand:
    brand = Brand(name=name, email=email, password_hash=password_hash)
    db.add(brand)
    await db.commit()
    await db.refresh(brand)
    return brand


async def get_all_brands(db: AsyncSession) -> list[Brand]:
    """Get all brands (for cron loops)."""
    result = await db.execute(select(Brand))
    return list(result.scalars().all())


# ─── Integrations ────────────────────────────────────────────────────────────


async def get_active_integrations(
    db: AsyncSession, brand_id: str
) -> list[Integration]:
    result = await db.execute(
        select(Integration).where(
            Integration.brand_id == uuid.UUID(brand_id),
            Integration.is_active == True,
        )
    )
    return list(result.scalars().all())


async def get_integration(
    db: AsyncSession, brand_id: str, platform: str
) -> Optional[Integration]:
    result = await db.execute(
        select(Integration).where(
            Integration.brand_id == uuid.UUID(brand_id),
            Integration.platform == platform,
        )
    )
    return result.scalar_one_or_none()


async def upsert_integration(
    db: AsyncSession,
    brand_id: str,
    platform: str,
    access_token: Optional[str] = None,
    refresh_token: Optional[str] = None,
    shop_domain: Optional[str] = None,
    account_id: Optional[str] = None,
    token_expiry: Optional[datetime] = None,
    meta_data: Optional[dict] = None,
) -> Integration:
    """Insert or update an integration for a brand+platform pair.
    Tokens and sensitive meta_data fields are encrypted before storage."""
    existing = await get_integration(db, brand_id, platform)

    if existing:
        if access_token is not None:
            existing.access_token = encrypt(access_token)
        if refresh_token is not None:
            existing.refresh_token = encrypt(refresh_token)
        if shop_domain is not None:
            existing.shop_domain = shop_domain
        if account_id is not None:
            existing.account_id = account_id
        if token_expiry is not None:
            existing.token_expiry = token_expiry
        if meta_data is not None:
            existing.meta_data = encrypt_dict(meta_data)
        existing.is_active = True
        existing.connected_at = datetime.now(timezone.utc)
        await db.commit()
        await db.refresh(existing)
        return existing

    integration = Integration(
        brand_id=uuid.UUID(brand_id),
        platform=platform,
        access_token=encrypt(access_token) if access_token else None,
        refresh_token=encrypt(refresh_token) if refresh_token else None,
        shop_domain=shop_domain,
        account_id=account_id,
        token_expiry=token_expiry,
        meta_data=encrypt_dict(meta_data) if meta_data else {},
    )
    db.add(integration)
    await db.commit()
    await db.refresh(integration)
    return integration


def decrypt_integration(integration: Integration) -> dict:
    """Return decrypted credentials from an integration row.
    Call this when you need to USE the tokens (API calls, token refresh)."""
    return {
        "access_token": decrypt(integration.access_token) if integration.access_token else None,
        "refresh_token": decrypt(integration.refresh_token) if integration.refresh_token else None,
        "meta_data": decrypt_dict(integration.meta_data) if integration.meta_data else {},
    }


async def deactivate_integration(
    db: AsyncSession, brand_id: str, platform: str
) -> bool:
    """Soft-delete: set is_active=False."""
    result = await db.execute(
        update(Integration)
        .where(
            Integration.brand_id == uuid.UUID(brand_id),
            Integration.platform == platform,
        )
        .values(is_active=False)
    )
    await db.commit()
    return result.rowcount > 0


async def get_all_active_integrations(db: AsyncSession) -> list[Integration]:
    """Get all active integrations across all brands (for cron)."""
    result = await db.execute(
        select(Integration).where(Integration.is_active == True)
    )
    return list(result.scalars().all())


# ─── Snapshots ───────────────────────────────────────────────────────────────


async def save_snapshot(
    db: AsyncSession, brand_id: str, platform: str, data: dict
) -> Snapshot:
    snapshot = Snapshot(
        brand_id=uuid.UUID(brand_id), platform=platform, data=data
    )
    db.add(snapshot)
    await db.commit()
    return snapshot


async def get_latest_snapshot(
    db: AsyncSession, brand_id: str, platform: str
) -> Optional[Snapshot]:
    result = await db.execute(
        select(Snapshot)
        .where(
            Snapshot.brand_id == uuid.UUID(brand_id),
            Snapshot.platform == platform,
        )
        .order_by(desc(Snapshot.fetched_at))
        .limit(1)
    )
    return result.scalar_one_or_none()


async def get_snapshot_near(
    db: AsyncSession,
    brand_id: str,
    platform: str,
    target_days_ago: int = 7,
    tolerance_days: int = 3,
) -> Optional[Snapshot]:
    """
    Find the snapshot closest to `target_days_ago` for the given platform.
    Used by Batch 6A fatigue detection to establish a WoW baseline.

    Returns None when no snapshot falls inside
        [target_days_ago - tolerance, target_days_ago + tolerance]
    — i.e. brand hasn't been tracked long enough for a reliable comparison.
    """
    from datetime import datetime, timedelta, timezone

    now = datetime.now(timezone.utc)
    target = now - timedelta(days=target_days_ago)
    lower = now - timedelta(days=target_days_ago + tolerance_days)
    upper = now - timedelta(days=max(0, target_days_ago - tolerance_days))

    # Pick the snapshot in the window that's closest to the target day.
    # abs(fetched_at - target) via ordering on the unix diff isn't trivial in
    # portable SQL, so fetch candidates and pick in Python — there'll be at most
    # a handful inside a 6-day window at 4 snapshots/day.
    result = await db.execute(
        select(Snapshot)
        .where(
            Snapshot.brand_id == uuid.UUID(brand_id),
            Snapshot.platform == platform,
            Snapshot.fetched_at >= lower,
            Snapshot.fetched_at <= upper,
        )
        .order_by(desc(Snapshot.fetched_at))
    )
    candidates = list(result.scalars().all())
    if not candidates:
        return None
    return min(candidates, key=lambda s: abs((s.fetched_at - target).total_seconds()))


# ─── CSV Uploads ─────────────────────────────────────────────────────────────


async def save_csv_upload(
    db: AsyncSession,
    brand_id: str,
    platform: str,
    filename: str,
    parsed_data: dict,
) -> CSVUpload:
    upload = CSVUpload(
        brand_id=uuid.UUID(brand_id),
        platform=platform,
        filename=filename,
        parsed_data=parsed_data,
    )
    db.add(upload)
    await db.commit()
    return upload


async def get_latest_csv_upload(
    db: AsyncSession, brand_id: str, platform: str
) -> Optional[CSVUpload]:
    result = await db.execute(
        select(CSVUpload)
        .where(
            CSVUpload.brand_id == uuid.UUID(brand_id),
            CSVUpload.platform == platform,
        )
        .order_by(desc(CSVUpload.uploaded_at))
        .limit(1)
    )
    return result.scalar_one_or_none()


# ─── Conversations ───────────────────────────────────────────────────────────

MAX_MESSAGES = 20


async def get_or_create_conversation(
    db: AsyncSession, brand_id: str, conversation_id: Optional[str] = None
) -> ConversationDB:
    if conversation_id:
        result = await db.execute(
            select(ConversationDB).where(
                ConversationDB.id == uuid.UUID(conversation_id),
                ConversationDB.brand_id == uuid.UUID(brand_id),
            )
        )
        conv = result.scalar_one_or_none()
        if conv:
            return conv

    conv = ConversationDB(brand_id=uuid.UUID(brand_id), messages=[])
    db.add(conv)
    await db.commit()
    await db.refresh(conv)
    return conv


async def save_conversation_messages(
    db: AsyncSession, conversation_id: str, messages: list[dict]
):
    """Save messages, trimming to last MAX_MESSAGES."""
    trimmed = messages[-MAX_MESSAGES:]
    await db.execute(
        update(ConversationDB)
        .where(ConversationDB.id == uuid.UUID(conversation_id))
        .values(messages=trimmed, updated_at=datetime.now(timezone.utc))
    )
    await db.commit()


async def list_conversations(
    db: AsyncSession, brand_id: str
) -> list[ConversationDB]:
    result = await db.execute(
        select(ConversationDB)
        .where(ConversationDB.brand_id == uuid.UUID(brand_id))
        .order_by(desc(ConversationDB.updated_at))
    )
    return list(result.scalars().all())


async def delete_conversation(db: AsyncSession, conversation_id: str) -> bool:
    result = await db.execute(
        select(ConversationDB).where(
            ConversationDB.id == uuid.UUID(conversation_id)
        )
    )
    conv = result.scalar_one_or_none()
    if conv:
        await db.delete(conv)
        await db.commit()
        return True
    return False


# ─── Weekly Reports ─────────────────────────────────────────────────────────


async def get_latest_report(
    db: AsyncSession, brand_id: str
) -> Optional[WeeklyReport]:
    result = await db.execute(
        select(WeeklyReport)
        .where(WeeklyReport.brand_id == uuid.UUID(brand_id))
        .order_by(desc(WeeklyReport.created_at))
        .limit(1)
    )
    return result.scalar_one_or_none()


async def list_reports(
    db: AsyncSession, brand_id: str, limit: int = 10
) -> list[WeeklyReport]:
    result = await db.execute(
        select(WeeklyReport)
        .where(WeeklyReport.brand_id == uuid.UUID(brand_id))
        .order_by(desc(WeeklyReport.created_at))
        .limit(limit)
    )
    return list(result.scalars().all())


async def get_report_by_id(
    db: AsyncSession, report_id: str, brand_id: str
) -> Optional[WeeklyReport]:
    result = await db.execute(
        select(WeeklyReport).where(
            WeeklyReport.id == uuid.UUID(report_id),
            WeeklyReport.brand_id == uuid.UUID(brand_id),
        )
    )
    return result.scalar_one_or_none()
