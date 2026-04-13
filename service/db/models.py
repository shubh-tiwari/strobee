"""
SQLAlchemy ORM models for all database tables.
Uses SQLAlchemy 2.0 mapped_column syntax.
"""

import uuid
from datetime import datetime
from sqlalchemy import String, Text, DateTime, ForeignKey, Boolean, Integer, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import mapped_column, Mapped, relationship
from service.database import Base


class Brand(Base):
    __tablename__ = "brands"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(255))
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow
    )

    # Subscription & usage
    plan: Mapped[str] = mapped_column(String(20), default="trial")
    daily_messages_used: Mapped[int] = mapped_column(Integer, default=0)
    last_message_date: Mapped[str | None] = mapped_column(String(10), nullable=True)

    # Report preferences
    report_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    report_frequency: Mapped[str] = mapped_column(String(20), default="weekly")
    report_emails: Mapped[list | None] = mapped_column(JSONB, nullable=True, default=list)

    # Brand segmentation — used by recommendations.py to pick category-appropriate
    # thresholds (CAC bands, ROAS floors, COD norms) and filter festival alerts
    # to relevant verticals. All nullable so pre-segmentation brands keep working.
    # Valid category values: skincare | fashion | fmcg | electronics | wellness
    #                        | supplements | home | other
    category: Mapped[str | None] = mapped_column(String(32), nullable=True)
    # 0–100 integer percentage. NULL = unknown; when set, unlocks contribution ROAS
    # (Batch 4) as the primary profitability metric.
    gross_margin_pct: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # metro | tier2 | tier3 | mixed. Shapes COD / RTO threshold expectations.
    primary_market_tier: Mapped[str | None] = mapped_column(String(20), nullable=True)

    integrations = relationship("Integration", back_populates="brand", lazy="selectin")
    conversations = relationship("ConversationDB", back_populates="brand")


class Integration(Base):
    __tablename__ = "integrations"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    brand_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("brands.id", ondelete="CASCADE"), index=True
    )
    platform: Mapped[str] = mapped_column(String(50))  # shopify, meta, google, etc.
    access_token: Mapped[str | None] = mapped_column(Text, nullable=True)
    refresh_token: Mapped[str | None] = mapped_column(Text, nullable=True)
    shop_domain: Mapped[str | None] = mapped_column(String(255), nullable=True)
    account_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    token_expiry: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    meta_data: Mapped[dict | None] = mapped_column(JSONB, nullable=True, default=dict)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    connected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow
    )

    brand = relationship("Brand", back_populates="integrations")

    __table_args__ = (
        UniqueConstraint("brand_id", "platform", name="uq_brand_platform"),
    )


class Snapshot(Base):
    __tablename__ = "snapshots"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    brand_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("brands.id", ondelete="CASCADE"), index=True
    )
    platform: Mapped[str] = mapped_column(String(50))
    data: Mapped[dict] = mapped_column(JSONB)
    fetched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow
    )


class CSVUpload(Base):
    __tablename__ = "csv_uploads"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    brand_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("brands.id", ondelete="CASCADE"), index=True
    )
    platform: Mapped[str] = mapped_column(String(50))  # blinkit, zepto, instamart
    filename: Mapped[str] = mapped_column(Text)
    parsed_data: Mapped[dict] = mapped_column(JSONB)
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow
    )


class ConversationDB(Base):
    __tablename__ = "conversations"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    brand_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("brands.id", ondelete="CASCADE"), index=True
    )
    messages: Mapped[list] = mapped_column(JSONB, default=list)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow
    )

    brand = relationship("Brand", back_populates="conversations")


class WeeklyReport(Base):
    __tablename__ = "weekly_reports"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    brand_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("brands.id", ondelete="CASCADE"), index=True
    )
    report_data: Mapped[dict] = mapped_column(JSONB)
    report_html: Mapped[str] = mapped_column(Text)
    summary: Mapped[str] = mapped_column(Text)
    period_start: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    period_end: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    sent_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow
    )

    brand = relationship("Brand")
