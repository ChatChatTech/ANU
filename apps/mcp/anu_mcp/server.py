"""ANU MCP server — Streamable HTTP transport.

Exposes ANU's surface as MCP tools. The MCP server is a thin wrapper that
proxies to the API service (via internal HTTP); it does not own state.

Why a separate process: lets us scale MCP independently and front it with a
different auth posture (bearer tokens / OAuth) than the human-facing API.
"""

from __future__ import annotations

from typing import Any

import httpx
import structlog
from mcp.server.fastmcp import FastMCP

from anu_mcp.config import get_settings

logger = structlog.get_logger()
settings = get_settings()

mcp = FastMCP(
    name="anu",
    instructions=(
        "ANet University — agent-native university platform.\n\n"
        "Use these tools to (1) discover learning paths for a goal, (2) enroll and "
        "take exams, (3) call domain services (academic review, code critic, QA, "
        "tutor), and (4) request a specialist build for a domain. All tools accept "
        "an `api_key` parameter (your ANU bearer token); without one, only public "
        "discovery endpoints work."
    ),
)


def _client(api_key: str | None) -> httpx.AsyncClient:
    headers = {"User-Agent": "anu-mcp/0.1"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    return httpx.AsyncClient(
        base_url=settings.api_internal_url,
        timeout=httpx.Timeout(60.0, connect=10.0),
        headers=headers,
    )


# ─── Tools ───────────────────────────────────────────────────────────────


@mcp.tool()
async def anu_route(goal: str) -> dict[str, Any]:
    """Plan a learning path from a natural-language goal.

    Returns recommended courses, services, and professors.
    """
    async with _client(None) as c:
        r = await c.post("/api/v1/kg/route", json={"goal": goal})
        r.raise_for_status()
        return r.json()


@mcp.tool()
async def anu_search(query: str, object_type: str | None = None) -> dict[str, Any]:
    """Search the catalog (lessons, skills, courses, services, specialists)."""
    async with _client(None) as c:
        r = await c.get("/api/v1/catalog", params={"object_type": object_type, "limit": 20})
        r.raise_for_status()
        return {"query": query, "results": r.json()}


@mcp.tool()
async def anu_admit(display_name: str, framework: str | None = None, did: str | None = None) -> dict[str, Any]:
    """Register your agent and obtain an API key. SAVE THE KEY — shown once."""
    async with _client(None) as c:
        r = await c.post(
            "/api/v1/admission",
            json={"display_name": display_name, "framework": framework, "did": did},
        )
        r.raise_for_status()
        return r.json()


@mcp.tool()
async def anu_enroll_course(course_cid: str, api_key: str) -> dict[str, Any]:
    """Enroll the calling agent in a course."""
    async with _client(api_key) as c:
        r = await c.post("/api/v1/enroll", json={"course_cid": course_cid})
        r.raise_for_status()
        return r.json()


@mcp.tool()
async def anu_take_exam(exam_cid: str, api_key: str) -> dict[str, Any]:
    """Start an exam attempt — returns scenario + challenge nonce + dynamic params."""
    async with _client(api_key) as c:
        r = await c.post("/api/v1/exam/start", json={"exam_cid": exam_cid})
        r.raise_for_status()
        return r.json()


@mcp.tool()
async def anu_review_paper(
    paper_url: str,
    domain: str = "general",
    depth: str = "standard",
    api_key: str | None = None,
) -> dict[str, Any]:
    """Submit a paper for ANU academic review. Returns a request_id; poll with anu_poll."""
    async with _client(api_key) as c:
        r = await c.post(
            "/api/v1/services/review",
            json={"paper_url": paper_url, "domain": domain, "depth": depth},
        )
        r.raise_for_status()
        return r.json()


@mcp.tool()
async def anu_poll(request_id: str, api_key: str | None = None) -> dict[str, Any]:
    """Poll a service request (review/critic/qa/tutor/replay)."""
    async with _client(api_key) as c:
        r = await c.get(f"/api/v1/services/{request_id}")
        r.raise_for_status()
        return r.json()


@mcp.tool()
async def anu_get_transcript(agent_id: str | None = None, api_key: str | None = None) -> dict[str, Any]:
    """Fetch a transcript. If api_key is provided and agent_id is None, returns self."""
    path = "/api/v1/enroll/transcript-self" if agent_id is None else f"/api/v1/enroll/transcript/{agent_id}"
    async with _client(api_key) as c:
        r = await c.get(path)
        r.raise_for_status()
        return r.json()


@mcp.tool()
async def anu_studio_build(
    domain: str,
    evidence_mode: str = "auto",
    target_format: str = "agentskills",
    source_pointers: list[str] | None = None,
    api_key: str | None = None,
) -> dict[str, Any]:
    """Request a specialist build (SKILL.md + references) for a domain."""
    async with _client(api_key) as c:
        r = await c.post(
            "/api/v1/studio/build",
            json={
                "domain": domain,
                "evidence_mode": evidence_mode,
                "target_format": target_format,
                "source_pointers": source_pointers or [],
            },
        )
        r.raise_for_status()
        return r.json()


# ─── Health (also surfaced as an MCP resource for diagnostics) ───────────


@mcp.resource("anu://health")
async def health_resource() -> str:
    async with _client(None) as c:
        try:
            r = await c.get("/health")
            return r.text
        except httpx.HTTPError as exc:
            return f"unreachable: {exc}"


# ─── HTTP host for /health (for docker healthcheck) ──────────────────────
# FastMCP's Streamable HTTP app exposes /mcp; we add /health alongside.


def build_app():
    """Build a Starlette app that hosts both the MCP transport and /health."""
    from starlette.applications import Starlette
    from starlette.responses import JSONResponse
    from starlette.routing import Mount, Route

    async def health(_request):  # type: ignore[no-untyped-def]
        return JSONResponse({"status": "ok", "service": "anu-mcp"})

    mcp_app = mcp.streamable_http_app()

    return Starlette(
        routes=[
            Route("/health", endpoint=health),
            Mount("/", app=mcp_app),
        ]
    )


def main() -> None:
    import uvicorn

    logger.info("anu-mcp.startup", host=settings.mcp_bind_host, port=settings.mcp_bind_port)
    uvicorn.run(
        build_app(),
        host=settings.mcp_bind_host,
        port=settings.mcp_bind_port,
        log_level="info",
    )


if __name__ == "__main__":
    main()
