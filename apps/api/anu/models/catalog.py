"""Catalog model — Lesson / Skill / Course / Exam / Service / Specialist / Professor.

Stored polymorphically in one table with object_type discriminator + JSONB body.
This keeps Phase-0 simple; we can normalize specific tables later if needed.
"""

from __future__ import annotations

from datetime import datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import DateTime, Index, String, func
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from anu.db import Base


class CatalogObject(Base):
    """Single polymorphic table for all addressable learning objects.

    `body` is the schema-validated payload (validated at write time via Pydantic).
    `embedding` is a voyage-3 or text-embedding-3-large vector for KG/search.
    """

    __tablename__ = "catalog_objects"
    __table_args__ = (
        Index("ix_catalog_type_domain", "object_type", "domain"),
        Index("ix_catalog_tags", "tags", postgresql_using="gin"),
        Index("ix_catalog_body", "body", postgresql_using="gin"),
    )

    cid: Mapped[str] = mapped_column(String(80), primary_key=True)  # IPFS-style CID
    object_type: Mapped[str] = mapped_column(String(30), index=True)
    # one of: lesson | skill | course | exam | service | specialist | professor | credential
    version: Mapped[str] = mapped_column(String(30))
    schema_version: Mapped[str] = mapped_column(String(30))

    title: Mapped[str] = mapped_column(String(300))
    domain: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    tags: Mapped[list[str]] = mapped_column(ARRAY(String), default=list)
    issuer_did: Mapped[str | None] = mapped_column(String(200), nullable=True, index=True)

    body: Mapped[dict] = mapped_column(JSONB)
    embedding: Mapped[list[float] | None] = mapped_column(Vector(1024), nullable=True)

    # Lifecycle
    status: Mapped[str] = mapped_column(String(20), default="active", index=True)
    # active | deprecated | revoked | archived
    supersedes_cid: Mapped[str | None] = mapped_column(String(80), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
