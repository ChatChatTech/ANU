"""Audit log — append-only, never deleted in app code."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Index, String, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from anu.db import Base


class AuditLog(Base):
    """Generic structured audit row.

    Sources: credential issuance, credential revocation, professor stake events,
    service-request charges, T&S decisions, etc.
    """

    __tablename__ = "audit_log"
    __table_args__ = (
        Index("ix_audit_actor", "actor_did"),
        Index("ix_audit_event", "event_type"),
        Index("ix_audit_created", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    event_type: Mapped[str] = mapped_column(String(60))
    actor_did: Mapped[str | None] = mapped_column(String(200), nullable=True)
    subject_cid: Mapped[str | None] = mapped_column(String(80), nullable=True)
    payload: Mapped[dict] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
