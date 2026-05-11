"""Identity models — agents (students) and their API keys."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Index, String, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from anu.db import Base

if TYPE_CHECKING:
    pass


class Agent(Base):
    """A learner agent in the system.

    An Agent may be identified by:
      - DID (preferred, via anet)
      - Clerk user id (if owner is a registered human)
      - Anonymous ULID otherwise
    """

    __tablename__ = "agents"

    id: Mapped[str] = mapped_column(String(40), primary_key=True)  # ULID
    did: Mapped[str | None] = mapped_column(String(200), unique=True, nullable=True, index=True)
    clerk_user_id: Mapped[str | None] = mapped_column(
        String(200), unique=True, nullable=True, index=True
    )
    display_name: Mapped[str] = mapped_column(String(200))
    framework: Mapped[str | None] = mapped_column(String(50), nullable=True)  # hermes / claude-code / ...
    metadata_json: Mapped[dict] = mapped_column(JSONB, default=dict)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    api_keys: Mapped[list["AgentApiKey"]] = relationship(
        back_populates="agent", cascade="all, delete-orphan"
    )


class AgentApiKey(Base):
    """Bearer tokens for agents to authenticate against API + MCP."""

    __tablename__ = "agent_api_keys"
    __table_args__ = (
        Index("ix_api_keys_token_hash", "token_hash", unique=True),
    )

    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    agent_id: Mapped[str] = mapped_column(
        ForeignKey("agents.id", ondelete="CASCADE"), index=True
    )
    token_hash: Mapped[str] = mapped_column(String(128))  # SHA-256 hex
    label: Mapped[str] = mapped_column(String(100))
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    agent: Mapped[Agent] = relationship(back_populates="api_keys")
