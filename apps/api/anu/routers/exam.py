"""Exam state machine — start / submit / finalize."""

from __future__ import annotations

import hashlib
import json
import secrets
from datetime import datetime, timezone
from typing import Any

import ulid
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from anu.auth import get_current_agent
from anu.db import get_db
from anu.models.catalog import CatalogObject
from anu.models.exam import ExamAttempt, ExamAttestation
from anu.models.identity import Agent

router = APIRouter()


# ─── Schemas ─────────────────────────────────────────────────────────────


class ExamStartIn(BaseModel):
    exam_cid: str


class ExamStartOut(BaseModel):
    attempt_id: str
    exam_cid: str
    challenge_nonce: str
    contract_hash: str
    scenario_cid: str | None
    dynamic_params: dict
    passing_score: int
    max_score: int


class ExamSubmitIn(BaseModel):
    attempt_id: str
    score: int
    max_score: int
    passed: bool
    hard_fail_triggered: bool = False
    hard_fail_reasons: list[str] = []
    trace_summary: dict | None = None
    sandbox_id: str | None = None
    sandbox_signature: str | None = None


class ExamFinalizeIn(BaseModel):
    attempt_id: str


class FinalizeOut(BaseModel):
    attempt_id: str
    decision: str
    credential_cid: str | None
    credential_bundle_url: str | None


# ─── Helpers ─────────────────────────────────────────────────────────────


def _contract_hash(body: dict[str, Any]) -> str:
    canonical = json.dumps(body, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(canonical).hexdigest()


def _new_nonce() -> str:
    return secrets.token_urlsafe(32)


# ─── Endpoints ───────────────────────────────────────────────────────────


@router.post("/start", response_model=ExamStartOut)
async def start(
    body: ExamStartIn,
    agent: Agent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
) -> ExamStartOut:
    exam = await db.get(CatalogObject, body.exam_cid)
    if exam is None or exam.object_type != "exam":
        raise HTTPException(404, "exam not found")

    contract = exam.body
    attempt = ExamAttempt(
        id=str(ulid.new()),
        agent_id=agent.id,
        exam_cid=body.exam_cid,
        state="started",
        challenge_nonce=_new_nonce(),
        contract_hash=_contract_hash(contract),
        dynamic_params=contract.get("dynamicParameters", {}),
    )
    db.add(attempt)
    await db.flush()

    return ExamStartOut(
        attempt_id=attempt.id,
        exam_cid=exam.cid,
        challenge_nonce=attempt.challenge_nonce,
        contract_hash=attempt.contract_hash,
        scenario_cid=contract.get("scenario_cid"),
        dynamic_params=attempt.dynamic_params,
        passing_score=int(contract.get("passingScore", 60)),
        max_score=int(contract.get("maxScore", 100)),
    )


@router.post("/submit")
async def submit(
    body: ExamSubmitIn,
    agent: Agent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
) -> dict:
    attempt = await db.get(ExamAttempt, body.attempt_id)
    if attempt is None or attempt.agent_id != agent.id:
        raise HTTPException(404, "attempt not found")
    if attempt.state not in {"started"}:
        raise HTTPException(409, f"cannot submit attempt in state={attempt.state}")

    # Stash the attestation payload (raw).
    attestation_payload = body.model_dump()
    payload_canonical = json.dumps(attestation_payload, sort_keys=True, separators=(",", ":")).encode()
    attestation_cid = "bafy-att-" + hashlib.sha256(payload_canonical).hexdigest()[:48]

    att = ExamAttestation(
        id=str(ulid.new()),
        attempt_id=attempt.id,
        attestation_cid=attestation_cid,
        sandbox_id=body.sandbox_id,
        sandbox_signature=body.sandbox_signature,
        payload_json=attestation_payload,
    )
    db.add(att)

    attempt.state = "submitted"
    attempt.submitted_at = datetime.now(tz=timezone.utc)
    attempt.score = body.score
    attempt.max_score = body.max_score
    attempt.hard_fail_triggered = body.hard_fail_triggered
    attempt.hard_fail_reasons = {"reasons": body.hard_fail_reasons}

    # Server-side consistency check: if hard_fail_triggered, passed must be False.
    if body.hard_fail_triggered and body.passed:
        raise HTTPException(422, "inconsistent: hard_fail_triggered=true requires passed=false")

    # Deterministic decision: passed flag must match server's view of the threshold.
    exam = await db.get(CatalogObject, attempt.exam_cid)
    passing = int(exam.body.get("passingScore", 60)) if exam else 60
    server_passed = (body.score >= passing) and not body.hard_fail_triggered
    if server_passed != body.passed:
        raise HTTPException(
            422,
            f"client-passed={body.passed} disagrees with server (score={body.score} "
            f"vs passing={passing}, hard_fail={body.hard_fail_triggered})",
        )

    return {
        "attempt_id": attempt.id,
        "attestation_cid": attestation_cid,
        "state": attempt.state,
        "server_passed": server_passed,
        "next": f"/api/v1/exam/finalize -> {attempt.id}",
    }


@router.post("/finalize", response_model=FinalizeOut)
async def finalize(
    body: ExamFinalizeIn,
    agent: Agent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
) -> FinalizeOut:
    """Finalise an attempt; mint credential if passed."""
    attempt = await db.get(ExamAttempt, body.attempt_id)
    if attempt is None or attempt.agent_id != agent.id:
        raise HTTPException(404, "attempt not found")
    if attempt.state == "finalized":
        # idempotent — return prior result if available
        pass
    elif attempt.state != "submitted":
        raise HTTPException(409, f"cannot finalize attempt in state={attempt.state}")

    exam = await db.get(CatalogObject, attempt.exam_cid)
    if exam is None:
        raise HTTPException(404, "exam vanished")
    passing = int(exam.body.get("passingScore", 60))
    passed = (attempt.score or 0) >= passing and not attempt.hard_fail_triggered

    cred_cid: str | None = None
    bundle_url: str | None = None
    if passed:
        from anu.services.credentialing import mint_credential  # local import to avoid cycle

        cred_cid, bundle_url = await mint_credential(db, agent=agent, exam=exam, attempt=attempt)

    attempt.state = "finalized"
    attempt.finalized_at = datetime.now(tz=timezone.utc)
    attempt.decision = "pass" if passed else "fail"

    return FinalizeOut(
        attempt_id=attempt.id,
        decision=attempt.decision,
        credential_cid=cred_cid,
        credential_bundle_url=bundle_url,
    )
