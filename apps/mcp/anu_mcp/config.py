"""MCP service config."""

from __future__ import annotations

from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class McpSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="ANU_", case_sensitive=False, extra="ignore")

    service_name: str = "mcp"
    environment: str = "development"

    mcp_bind_host: str = "0.0.0.0"
    mcp_bind_port: int = 7900

    api_internal_url: str = "http://api:8000"
    public_base_url: str = "http://localhost:7900"

    secret_key: SecretStr | None = None


@lru_cache(maxsize=1)
def get_settings() -> McpSettings:
    return McpSettings()  # type: ignore[call-arg]
