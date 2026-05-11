"""AgentNetwork (anet) integration.

Day-0 responsibilities (Phase 0):
  - At API startup, *try* to register ANU's surfaces with the local anet daemon
    so peers on the libp2p mesh can discover us. Failure is non-fatal: ANU's
    primary distribution is MCP + OpenAPI; anet is a bonus surface.

Phase 1+:
  - Forward incoming `anu.*` svc calls onto our internal HTTP API.
  - Use anet credits as a secondary settlement rail alongside Stripe.

This module wraps `anet-sdk` (anet.svc.SvcClient). The SDK reads
ANU_ANET_DAEMON_URL implicitly via base_url; the token is read from
$HOME/.anet/api_token or the explicit kwarg.
"""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path

import httpx

from anu.config import get_settings

logger = logging.getLogger(__name__)


# The 8 logical ANU surfaces. We register them as a SINGLE multi-skill service
# pointing at the API gateway, with skill tags differentiating routes.
_REGISTRATIONS: list[dict] = [
    {
        "name": "anu-gateway",
        "paths": ["/health", "/openapi.json", "/.well-known/ai-plugin.json"],
        "modes": ["rr"],
        "free": True,
        "tags": ["anu.gateway", "anu"],
        "description": "ANet University — front door (status, OpenAPI, plugin manifest).",
    },
    {
        "name": "anu-catalog",
        "paths": ["/api/v1/catalog"],
        "modes": ["rr"],
        "free": True,
        "tags": ["anu.catalog", "anu", "discovery"],
        "description": "ANU catalog: lessons / skills / courses / services / specialists.",
    },
    {
        "name": "anu-enroll",
        "paths": ["/api/v1/enroll"],
        "modes": ["rr"],
        "free": True,
        "tags": ["anu.enroll", "anu", "learning"],
        "description": "ANU enrollment / progress / transcript.",
    },
    {
        "name": "anu-exam",
        "paths": ["/api/v1/exam"],
        "modes": ["rr"],
        "per_call": 2,  # 2 credits — covers LLM grading cost
        "tags": ["anu.exam", "anu", "attestation"],
        "description": "ANU exam state machine (start/submit/finalize).",
    },
    {
        "name": "anu-services",
        "paths": ["/api/v1/services"],
        "modes": ["rr", "server-stream"],
        "per_call": 1,
        "per_kb": 1,
        "tags": ["anu.services", "anu.review", "anu.qa", "anu.critic", "anu.tutor"],
        "description": "ANU domain services: academic review, code critic, QA, tutor.",
    },
    {
        "name": "anu-studio",
        "paths": ["/api/v1/studio"],
        "modes": ["server-stream"],
        "per_kb": 1,
        "tags": ["anu.studio", "anu.specialist", "anu.factory"],
        "description": "ANU Specialist Studio: build a domain expert as a SKILL bundle.",
    },
    {
        "name": "anu-kg",
        "paths": ["/api/v1/kg"],
        "modes": ["rr"],
        "per_call": 1,
        "tags": ["anu.kg", "anu", "planning"],
        "description": "ANU knowledge graph planner.",
    },
    {
        "name": "anu-audit",
        "paths": ["/api/v1/audit"],
        "modes": ["rr"],
        "free": True,
        "tags": ["anu.audit", "anu", "slashing"],
        "description": "ANU telemetry audit + slashing reports.",
    },
]


async def register_with_anet() -> dict:
    """Register all 8 ANU surfaces with the local anet daemon.

    Non-blocking errors are logged and the function still returns; the caller
    treats this as best-effort.
    """
    settings = get_settings()

    # First a reachability check — the daemon may not be up (or installer
    # might have failed at build time). Don't waste 30s on a hung connect.
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(3.0)) as c:
            r = await c.get(f"{settings.anet_daemon_url}/api/status")
            if r.status_code != 200:
                logger.warning("anet.status non-200 (%s) — skipping registration", r.status_code)
                return {"registered": 0, "skipped_reason": f"status={r.status_code}"}
    except (httpx.HTTPError, OSError) as exc:
        logger.warning("anet daemon not reachable at %s: %s — skipping registration",
                       settings.anet_daemon_url, exc)
        return {"registered": 0, "skipped_reason": str(exc)}

    # Daemon is up; try to register.
    try:
        from anet.svc import SvcClient
    except ImportError:
        logger.warning("anet-sdk not installed; cannot register")
        return {"registered": 0, "skipped_reason": "anet-sdk import failed"}

    # Use the daemon's token file (volume-mounted from the anet container).
    token = None
    token_path: Path = settings.anet_token_file
    if token_path.is_file():
        try:
            token = token_path.read_text().strip() or None
        except OSError as exc:
            logger.warning("anet token unreadable: %s", exc)

    def _register_blocking() -> dict:
        # SvcClient is synchronous; offload to a thread.
        registered = 0
        errors: list[str] = []
        try:
            with SvcClient(base_url=settings.anet_daemon_url, token=token) as svc:
                # api host inside the compose network is "api:8000"; the daemon
                # sits on the same network so it can reach it.
                endpoint = "http://api:8000"
                for reg in _REGISTRATIONS:
                    try:
                        svc.register(
                            name=reg["name"],
                            endpoint=endpoint,
                            paths=reg["paths"],
                            modes=reg.get("modes", ["rr"]),
                            free=reg.get("free", False),
                            per_call=reg.get("per_call"),
                            per_kb=reg.get("per_kb"),
                            tags=reg["tags"],
                            description=reg["description"],
                            health_check="/health",
                        )
                        registered += 1
                    except Exception as e:  # noqa: BLE001
                        errors.append(f"{reg['name']}: {e}")
        except Exception as e:  # noqa: BLE001
            errors.append(f"client error: {e}")
        return {"registered": registered, "errors": errors}

    result = await asyncio.to_thread(_register_blocking)
    if result["registered"]:
        logger.info("anet registered %d ANU surfaces", result["registered"])
    if result.get("errors"):
        logger.warning("anet registration partial: %s", result["errors"])
    return result
