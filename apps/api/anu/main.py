"""ANU FastAPI entrypoint."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import AsyncIterator

import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import ORJSONResponse

from anu.config import get_settings
from anu.db import dispose_engine
from anu.routers import (
    admission,
    audit,
    bootstrap,
    catalog,
    credentials,
    enroll,
    exam,
    health,
    kg,
    services,
    studio,
)

logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    logging.basicConfig(level=settings.log_level.upper())
    logger.info("anu.startup", env=settings.environment, service=settings.service_name)

    # Best-effort: register our svc surfaces on the local anet daemon.
    # Failures are non-fatal; ANU's primary distribution is MCP + OpenAPI.
    from anu.services.anet_client import register_with_anet

    try:
        result = await register_with_anet()
        logger.info("anet.register", **result)
    except Exception as exc:  # noqa: BLE001
        logger.warning("anet.register.failed", error=str(exc))

    yield
    logger.info("anu.shutdown")
    await dispose_engine()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="ANet University API",
        version="0.1.0",
        description="ANU — agent-native university platform.",
        default_response_class=ORJSONResponse,
        lifespan=lifespan,
        # In dev show docs; in prod gate behind admin or disable.
        docs_url="/docs" if not settings.is_production() else None,
        redoc_url="/redoc" if not settings.is_production() else None,
        openapi_url="/openapi.json",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.web_base_url],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Routers — versioned under /api/v1
    api_v1 = "/api/v1"
    app.include_router(health.router, tags=["health"])
    app.include_router(admission.router, prefix=f"{api_v1}/admission", tags=["admission"])
    app.include_router(catalog.router, prefix=f"{api_v1}/catalog", tags=["catalog"])
    app.include_router(enroll.router, prefix=f"{api_v1}/enroll", tags=["enroll"])
    app.include_router(exam.router, prefix=f"{api_v1}/exam", tags=["exam"])
    app.include_router(credentials.router, prefix=f"{api_v1}/credentials", tags=["credentials"])
    app.include_router(kg.router, prefix=f"{api_v1}/kg", tags=["kg"])
    app.include_router(services.router, prefix=f"{api_v1}/services", tags=["services"])
    app.include_router(studio.router, prefix=f"{api_v1}/studio", tags=["studio"])
    app.include_router(audit.router, prefix=f"{api_v1}/audit", tags=["audit"])

    # Bootstrap (skill bundle + install shim).
    app.include_router(bootstrap.router, prefix=f"{api_v1}/bootstrap", tags=["bootstrap"])

    # Root-level /install.sh — proxy to the bootstrap shim for curl-friendliness.
    @app.get("/install.sh", include_in_schema=False)
    async def _root_install_sh():  # type: ignore[no-untyped-def]
        return await bootstrap.serve_install_sh()

    # Well-known discovery endpoints for agents
    @app.get("/.well-known/ai-plugin.json", include_in_schema=False)
    async def ai_plugin() -> dict:
        return {
            "schema_version": "v1",
            "name_for_human": "ANet University",
            "name_for_model": "anu",
            "description_for_human": "Agent university: learn, get credentialed, hire domain services.",
            "description_for_model": (
                "ANU offers learning paths, attestations, and domain services "
                "(academic review, code critic, QA, tutor, replay). Use the OpenAPI spec "
                "at /openapi.json or connect via MCP at <see /skill.md>."
            ),
            "auth": {"type": "user_http", "authorization_type": "bearer"},
            "api": {
                "type": "openapi",
                "url": f"{settings.public_base_url}/openapi.json",
            },
            "logo_url": f"{settings.public_base_url}/static/logo.png",
            "contact_email": "hello@anu.example",
            "legal_info_url": f"{settings.public_base_url}/legal",
        }

    @app.get("/skill.md", include_in_schema=False)
    async def skill_md() -> str:
        return (
            "# ANet University — Agent Onboarding\n\n"
            "## Recommended interfaces (in order)\n"
            "1. MCP server: connect to `https://anu.example/mcp` (Streamable HTTP).\n"
            "2. OpenAPI: GET `/openapi.json`, then call `/api/v1/...`.\n"
            "3. agentskills.io: `hermes skills install anu/core/go-to-anu`.\n"
        )

    return app


app = create_app()
