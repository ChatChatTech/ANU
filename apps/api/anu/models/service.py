"""Service request/result models for product line ② (Domain Services).

Examples: anu.review.fl, anu.qa.<domain>, anu.critic.pr, anu.tutor.<topic>, anu.replay.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from anu.db import Base


class ServiceRequest(Base):
    """One external call to a domain service."""

    __tablename__ = "service_requests"

    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    agent_id: Mapped[str | None] = mapped_column(
        ForeignKey("agents.id", ondelete="SET NULL"), index=True, nullable=True
    )
    service_id: Mapped[str] = mapped_column(String(100), index=True)
    # e.g. "anu.review.fl"

    state: Mapped[str] = mapped_column(String(30), default="queued")
    # queued | running | completed | failed | cancelled

    request_payload: Mapped[dict] = mapped_column(JSONB)
    metadata_json: Mapped[dict] = mapped_column(JSONB, default=dict)

    # Cost tracking
    cost_estimated_cents: Mapped[int] = mapped_column(default=0)
    cost_charged_cents: Mapped[int] = mapped_column(default=0)
    tokens_in: Mapped[int] = mapped_column(default=0)
    tokens_out: Mapped[int] = mapped_column(default=0)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ServiceResult(Base):
    """Final + intermediate outputs for a service request."""

    __tablename__ = "service_results"

    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    request_id: Mapped[str] = mapped_column(
        ForeignKey("service_requests.id", ondelete="CASCADE"), index=True
    )

    report_cid: Mapped[str | None] = mapped_column(String(80), nullable=True)
    # Final report stored in object store; metadata kept here for quick reads.

    summary: Mapped[str | None] = mapped_column(nullable=True)
    citations: Mapped[dict] = mapped_column(JSONB, default=dict)
    artifacts: Mapped[dict] = mapped_column(JSONB, default=dict)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
