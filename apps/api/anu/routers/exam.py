"""Exam state machine — start / submit / finalize."""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()


class ExamStartIn(BaseModel):
    exam_cid: str


class ExamStartOut(BaseModel):
    attempt_id: str
    challenge_nonce: str
    contract_hash: str
    scenario_cid: str
    dynamic_params: dict


class ExamSubmitIn(BaseModel):
    attempt_id: str
    attestation_cid: str
    score: int | None = None
    passed: bool | None = None


@router.post("/start")
async def start(_body: ExamStartIn) -> dict[str, str]:
    return {"state": "stub", "todo": "issue attempt + challenge_nonce + contract_hash"}


@router.post("/submit")
async def submit(_body: ExamSubmitIn) -> dict[str, str]:
    return {"state": "stub", "todo": "verify attestation consistency + queue LLM grading"}


@router.post("/finalize")
async def finalize(attempt_id: str) -> dict[str, str]:
    return {"state": "stub", "attempt_id": attempt_id, "todo": "mint credential row"}
