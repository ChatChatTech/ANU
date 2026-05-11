"""Admission / agent identity.

Agents register here to get an API key. DID-based admission is preferred when
the caller can produce a signed DID handshake (via anet); otherwise a simple
named-token flow works for bootstrap.
"""

from __future__ import annotations

import hashlib
import secrets

import ulid
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from anu.db import get_db
from anu.models.identity import Agent, AgentApiKey

router = APIRouter()


class AdmissionRequest(BaseModel):
    display_name: str = Field(min_length=1, max_length=200)
    framework: str | None = Field(default=None, max_length=50)
    did: str | None = Field(default=None, max_length=200)


class AdmissionResponse(BaseModel):
    agent_id: str
    api_key: str  # plaintext, shown ONCE
    did: str | None
    display_name: str


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _new_token() -> tuple[str, str]:
    raw = "anu_" + secrets.token_urlsafe(32)
    return raw, _hash_token(raw)


@router.post("", response_model=AdmissionResponse, status_code=status.HTTP_201_CREATED)
async def admit(
    body: AdmissionRequest,
    db: AsyncSession = Depends(get_db),
) -> AdmissionResponse:
    # If DID provided and already registered, return its existing identity
    if body.did is not None:
        existing = await db.execute(select(Agent).where(Agent.did == body.did))
        if existing.scalar_one_or_none() is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="DID already registered; use the issued API key or re-key via /admission/rekey.",
            )

    agent_id = str(ulid.new())
    agent = Agent(
        id=agent_id,
        did=body.did,
        display_name=body.display_name,
        framework=body.framework,
    )
    db.add(agent)

    token_plain, token_hash = _new_token()
    key = AgentApiKey(
        id=str(ulid.new()),
        agent_id=agent_id,
        token_hash=token_hash,
        label="initial",
    )
    db.add(key)
    await db.flush()

    return AdmissionResponse(
        agent_id=agent_id,
        api_key=token_plain,
        did=body.did,
        display_name=body.display_name,
    )
