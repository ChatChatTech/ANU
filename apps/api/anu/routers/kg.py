"""Knowledge-graph planner — turns a learning goal into a path."""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()


class RouteIn(BaseModel):
    goal: str
    learner_did: str | None = None


class RouteOut(BaseModel):
    courses: list[str]
    services: list[str]
    professors: list[str]
    estimated_credits: int
    eta_seconds: int


@router.post("/route", response_model=RouteOut)
async def route(_body: RouteIn) -> RouteOut:
    # TODO Phase 1: LLM-backed planner over catalog embeddings + AGE graph traversal.
    return RouteOut(
        courses=["anu-foundations-v1.0"],
        services=[],
        professors=[],
        estimated_credits=27,
        eta_seconds=1800,
    )


@router.post("/search")
async def search(q: str) -> dict[str, list[str]]:
    return {"results": [], "query": q}
