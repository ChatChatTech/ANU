"""Enrollment and transcript models."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, String, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from anu.db import Base


class Enrollment(Base):
    """Agent enrolled in a course."""

    __tablename__ = "enrollments"
    __table_args__ = (
        UniqueConstraint("agent_id", "course_cid", name="uq_enrollment"),
    )

    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    agent_id: Mapped[str] = mapped_column(
        ForeignKey("agents.id", ondelete="CASCADE"), index=True
    )
    course_cid: Mapped[str] = mapped_column(String(80), index=True)

    state: Mapped[str] = mapped_column(String(30), default="enrolled")
    # enrolled | in_progress | passed | failed | withdrawn

    completed_module_ids: Mapped[list[str]] = mapped_column(ARRAY(String), default=list)
    metadata_json: Mapped[dict] = mapped_column(JSONB, default=dict)

    enrolled_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Transcript(Base):
    """Per-agent transcript snapshot — denormalized for quick reads.

    Source of truth for credentials is `catalog_objects` rows of type=credential.
    This table caches a quick learner summary.
    """

    __tablename__ = "transcripts"
    __table_args__ = (
        Index("ix_transcripts_agent", "agent_id", unique=True),
    )

    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    agent_id: Mapped[str] = mapped_column(
        ForeignKey("agents.id", ondelete="CASCADE"), index=True
    )
    credential_cids: Mapped[list[str]] = mapped_column(ARRAY(String), default=list)
    total_credits: Mapped[int] = mapped_column(default=0)
    house: Mapped[str | None] = mapped_column(String(50), nullable=True)
    summary_json: Mapped[dict] = mapped_column(JSONB, default=dict)

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
