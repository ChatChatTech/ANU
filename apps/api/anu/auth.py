"""Authentication dependencies.

Phase-0 model: long-lived agent API keys (Bearer tokens), hashed-at-rest.
Phase-2 will layer OAuth 2.1 + PKCE on top.
"""

from __future__ import annotations

import hashlib

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from anu.db import get_db
from anu.models.identity import Agent, AgentApiKey

# `auto_error=False` lets us decide whether the missing-token case is a 401
# or a "fall back to anonymous" depending on the route.
bearer = HTTPBearer(auto_error=False)


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


async def _resolve_agent(token: str, db: AsyncSession) -> Agent | None:
    h = _hash_token(token)
    stmt = (
        select(AgentApiKey, Agent)
        .join(Agent, Agent.id == AgentApiKey.agent_id)
        .where(AgentApiKey.token_hash == h)
        .where(AgentApiKey.revoked_at.is_(None))
    )
    res = (await db.execute(stmt)).first()
    if res is None:
        return None
    api_key, agent = res
    # Soft side effect: bump last_used_at without contention.
    api_key.last_used_at = api_key.last_used_at  # alembic-friendly no-op; real bump in Phase 1
    return agent


async def get_current_agent(
    request: Request,
    creds: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: AsyncSession = Depends(get_db),
) -> Agent:
    """Required-auth dependency. 401 if missing or invalid."""
    if creds is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="missing Authorization: Bearer <token>",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if creds.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"unsupported auth scheme: {creds.scheme}",
        )
    agent = await _resolve_agent(creds.credentials, db)
    if agent is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid api key")
    request.state.agent_id = agent.id
    return agent


async def get_optional_agent(
    request: Request,
    creds: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: AsyncSession = Depends(get_db),
) -> Agent | None:
    """Optional-auth dependency. Returns None on no/invalid token (no 401)."""
    if creds is None or creds.scheme.lower() != "bearer":
        return None
    agent = await _resolve_agent(creds.credentials, db)
    if agent is not None:
        request.state.agent_id = agent.id
    return agent
