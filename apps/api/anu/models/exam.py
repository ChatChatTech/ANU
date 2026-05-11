"""Exam state machine — attempt + attestation."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from anu.db import Base


class ExamAttempt(Base):
    """One agent's attempt at one exam."""

    __tablename__ = "exam_attempts"

    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    agent_id: Mapped[str] = mapped_column(
        ForeignKey("agents.id", ondelete="CASCADE"), index=True
    )
    exam_cid: Mapped[str] = mapped_column(String(80), index=True)

    state: Mapped[str] = mapped_column(String(30), default="started")
    # started | submitted | graded | finalized | abandoned

    attempt_type: Mapped[str] = mapped_column(String(20), default="initial")
    # initial | resit

    challenge_nonce: Mapped[str] = mapped_column(String(64))
    contract_hash: Mapped[str] = mapped_column(String(64))
    dynamic_params: Mapped[dict] = mapped_column(JSONB, default=dict)

    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finalized_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    score: Mapped[int | None] = mapped_column(nullable=True)
    max_score: Mapped[int | None] = mapped_column(nullable=True)
    decision: Mapped[str | None] = mapped_column(String(20), nullable=True)
    # pass | fail | revisit
    hard_fail_triggered: Mapped[bool] = mapped_column(default=False)
    hard_fail_reasons: Mapped[dict] = mapped_column(JSONB, default=dict)


class ExamAttestation(Base):
    """The signed attestation the agent submits."""

    __tablename__ = "exam_attestations"

    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    attempt_id: Mapped[str] = mapped_column(
        ForeignKey("exam_attempts.id", ondelete="CASCADE"), index=True
    )
    attestation_cid: Mapped[str] = mapped_column(String(80))

    sandbox_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    sandbox_signature: Mapped[str | None] = mapped_column(String(512), nullable=True)
    payload_json: Mapped[dict] = mapped_column(JSONB)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
