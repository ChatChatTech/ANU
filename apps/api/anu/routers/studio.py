"""Specialist Studio — product line ③: ANU builds a specialist for the caller."""

from __future__ import annotations

from fastapi import APIRouter, status
from pydantic import BaseModel, Field

router = APIRouter()


class BuildIn(BaseModel):
    domain: str
    evidence_mode: str = Field(default="auto", pattern="^(auto|openreview-first|sample-contrast|deep-read)$")
    target_format: str = Field(default="agentskills", pattern="^(agentskills|hermes|claude-code)$")
    source_pointers: list[str] = []  # arxiv urls, github repos, etc.


@router.post("/build", status_code=status.HTTP_202_ACCEPTED)
async def build(_body: BuildIn) -> dict[str, str]:
    return {"state": "stub", "todo": "enqueue Prefect flow + return build_id + stream URL"}


@router.get("/build/{build_id}")
async def poll_build(build_id: str) -> dict[str, str]:
    return {"build_id": build_id, "state": "stub"}
