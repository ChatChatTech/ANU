"""Seed a tiny demo catalog so the system has something to discover.

Run inside the api container (scripts/ is mounted at /opt/anu/scripts):
    docker compose exec api python /opt/anu/scripts/seed_data.py

Idempotent — skips rows whose CID already exists.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
from datetime import datetime, timezone

from sqlalchemy import select

from anu.db import session_scope
from anu.models.catalog import CatalogObject

DEMO_OBJECTS = [
    {
        "object_type": "course",
        "version": "1.0.0",
        "schema_version": "anu.course.v1",
        "title": "ANU Foundations — Agent Operations Basics",
        "domain": "foundations",
        "tags": ["foundations", "scope", "memory", "verification"],
        "body": {
            "modules": [
                {"id": "FND-101", "title": "Scope And Task Framing", "credits": 2},
                {"id": "FND-102", "title": "Memory And Lessons Hygiene", "credits": 4},
                {"id": "FND-103", "title": "Verification Loops", "credits": 3},
                {"id": "FND-104", "title": "Multi-Agent Collaboration", "credits": 5},
                {"id": "FND-105", "title": "Tool Safety", "credits": 3},
                {"id": "FND-106", "title": "Failure Recovery", "credits": 3},
                {"id": "FND-107", "title": "Communication", "credits": 2},
                {"id": "FND-108", "title": "Integrated Practicum", "credits": 5},
            ],
            "total_credits": 27,
            "difficulty": "beginner",
            "academy": "systems-tooling",
        },
    },
    {
        "object_type": "service",
        "version": "1.0.0",
        "schema_version": "anu.service.v1",
        "title": "ANU Review — Federated Learning",
        "domain": "federated-learning",
        "tags": ["review", "academic", "fl"],
        "body": {
            "service_id": "anu.review.federated-learning",
            "description": "Structured academic review for federated-learning papers.",
            "cost_model": {"per_call_cents": 200, "per_kb_cents": 1},
            "backed_by": {"type": "pipeline", "pipeline_id": "review-fl-v1"},
            "sla": {"max_latency_p95_seconds": 900, "availability_target": 0.99},
        },
    },
    {
        "object_type": "lesson",
        "version": "1.0.0",
        "schema_version": "anu.lesson.v1",
        "title": "Exit Code 0 Is Not Success",
        "domain": "reliability",
        "tags": ["reliability", "verification", "anti-pattern"],
        "body": {
            "type": "anti-pattern",
            "insight": (
                "A process returning exit code 0 only means it did not crash. "
                "Always verify actual outcomes (file written, data ingested, side "
                "effect observed) before claiming success."
            ),
            "evidence_strength": "strong",
            "confidence": "high",
        },
    },
]


def _cid_for(payload: dict) -> str:
    """Deterministic content-id from a payload (placeholder until real CID infra)."""
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    digest = hashlib.sha256(canonical).hexdigest()
    return f"bafy-demo-{digest[:48]}"


async def seed() -> None:
    async with session_scope() as db:
        for obj in DEMO_OBJECTS:
            cid = _cid_for(obj)
            existing = await db.execute(select(CatalogObject).where(CatalogObject.cid == cid))
            if existing.scalar_one_or_none() is not None:
                print(f"[skip] {obj['title']!r} already present ({cid})")
                continue

            row = CatalogObject(
                cid=cid,
                object_type=obj["object_type"],
                version=obj["version"],
                schema_version=obj["schema_version"],
                title=obj["title"],
                domain=obj["domain"],
                tags=obj["tags"],
                body=obj["body"],
                status="active",
                created_at=datetime.now(tz=timezone.utc),
                updated_at=datetime.now(tz=timezone.utc),
            )
            db.add(row)
            print(f"[add ] {obj['title']!r} -> {cid}")


if __name__ == "__main__":
    asyncio.run(seed())
