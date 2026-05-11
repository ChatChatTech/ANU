"""Centralized config — loaded once at startup, validated via Pydantic."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Environment-driven configuration.

    All variables are read from the process env (set by docker-compose).
    Names use the ANU_ prefix to namespace cleanly.
    """

    model_config = SettingsConfigDict(
        env_prefix="ANU_",
        env_file=None,  # we rely on docker env, not local .env files
        case_sensitive=False,
        extra="ignore",
    )

    # Identity
    service_name: str = "api"
    environment: Literal["development", "staging", "production"] = "development"
    secret_key: SecretStr

    # URLs (used for redirects, email links, OAuth callbacks)
    web_base_url: str = "http://localhost:3000"
    api_base_url: str = "http://localhost:8000"
    public_base_url: str = "http://localhost:8000"

    # Database
    database_url: str  # async (asyncpg)
    database_url_sync: str  # sync (psycopg) — for Alembic
    database_pool_size: int = 10
    database_max_overflow: int = 20

    # Redis
    redis_url: str

    # Object store (S3-compatible)
    object_store_endpoint: str
    object_store_region: str = "us-east-1"
    object_store_access_key: SecretStr
    object_store_secret_key: SecretStr
    object_store_bucket: str = "anu"

    # AgentNetwork
    anet_daemon_url: str = "http://anet-daemon:3998"
    anet_token_file: Path = Path("/var/anet-data/api_token")

    # External APIs — ALL optional. ANU can boot and serve the LLM-free
    # surfaces (admission, catalog, enroll, exam state machine, credential
    # issuance for assertion-only exams) without any of these. Endpoints
    # that need an LLM (semantic grading, review, tutor, studio) will fail
    # cleanly with 503 when their respective key is missing.
    anthropic_api_key: SecretStr | None = None
    anthropic_base_url: str = "https://api.anthropic.com"
    voyage_api_key: SecretStr | None = None
    cohere_api_key: SecretStr | None = None
    firecrawl_api_key: SecretStr | None = None
    e2b_api_key: SecretStr | None = None
    semantic_scholar_api_key: SecretStr | None = None

    def llm_available(self) -> bool:
        """True if at least one LLM provider key is configured."""
        return self.anthropic_api_key is not None

    # Auth (Clerk)
    clerk_secret_key: SecretStr | None = None
    clerk_jwt_audience: str | None = None

    # Payments (Stripe)
    stripe_secret_key: SecretStr | None = None
    stripe_webhook_secret: SecretStr | None = None

    # LLM routing — model names per task tier
    llm_model_grading_default: str = "claude-sonnet-4-6"
    llm_model_grading_premium: str = "claude-opus-4-7"
    llm_model_planner: str = "claude-haiku-4-5"

    # Cost caps
    per_did_daily_token_cap: int = 1_000_000
    per_did_daily_usd_cap_cents: int = 500  # $5/day default

    # Logging / observability
    log_level: Literal["debug", "info", "warning", "error"] = "info"
    log_json: bool = True

    def is_production(self) -> bool:
        return self.environment == "production"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
