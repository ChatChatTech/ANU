"""Telemetry audit + replay (slashing pipeline)."""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()


class AuditReport(BaseModel):
    credential_cid: str
    trace_cid: str
    reporter_did: str
    hard_fail: bool
    reasons: list[str] = []


@router.post("/report")
async def report(_body: AuditReport) -> dict[str, str]:
    return {"state": "stub", "todo": "enqueue replay sandbox + revocation pipeline"}
