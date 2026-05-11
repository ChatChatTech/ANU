"""Bootstrap router — serves install.sh, the go-to-anu skill bundle, and a manifest.

Endpoints:
    GET /install.sh                          (canonical installer, root)
    GET /api/v1/bootstrap/install.sh         (same content, versioned URL)
    GET /api/v1/bootstrap/skills/go-to-anu.tar.gz   (skill bundle)
    GET /api/v1/bootstrap/manifest                 (machine-readable summary)
"""

from __future__ import annotations

import io
import tarfile
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import PlainTextResponse, Response

router = APIRouter()

# Inside the API container, /app is the project root.
_APP_ROOT = Path(__file__).resolve().parent.parent.parent
_SKILL_BUNDLE_DIR = _APP_ROOT / "anu_skills" / "go-to-anu"
# install.sh ships at the repo root; the Dockerfile's `COPY . /app` brings it in.
_INSTALL_SH_PATH = _APP_ROOT / "install.sh"


@router.get("/install.sh", response_class=PlainTextResponse, include_in_schema=False)
async def serve_install_sh() -> PlainTextResponse:
    """Return the canonical installer with the running instance's base URL baked in."""
    from anu.config import get_settings

    if not _INSTALL_SH_PATH.is_file():
        raise HTTPException(500, f"install.sh missing at {_INSTALL_SH_PATH}")

    settings = get_settings()
    base = settings.public_base_url.rstrip("/")
    script = _INSTALL_SH_PATH.read_text()
    # Replace only the DEFAULT — explicit env / argv still win at runtime.
    script = script.replace(
        'ANU_BASE_URL_DEFAULT="https://anu.example"',
        f'ANU_BASE_URL_DEFAULT="{base}"',
    )
    return PlainTextResponse(content=script, media_type="text/x-shellscript")


@router.get("/skills/go-to-anu.tar.gz", include_in_schema=False)
async def serve_go_to_anu_bundle() -> Response:
    """Return a fresh tarball of the go-to-anu skill bundle."""
    if not _SKILL_BUNDLE_DIR.is_dir():
        raise HTTPException(500, f"go-to-anu skill missing on disk at {_SKILL_BUNDLE_DIR}")

    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        # Add under prefix "go-to-anu/" so install.sh's --strip-components=1
        # lands files cleanly in the target dir.
        for p in sorted(_SKILL_BUNDLE_DIR.rglob("*")):
            if p.is_file():
                arcname = "go-to-anu/" + str(p.relative_to(_SKILL_BUNDLE_DIR))
                tar.add(p, arcname=arcname)
    buf.seek(0)

    return Response(
        content=buf.getvalue(),
        media_type="application/gzip",
        headers={
            "Content-Disposition": 'attachment; filename="go-to-anu.tar.gz"',
            "Cache-Control": "public, max-age=300",
        },
    )


@router.get("/manifest", include_in_schema=True)
async def bootstrap_manifest() -> dict:
    """Tell installers + agents what this ANU instance offers."""
    from anu.config import get_settings

    settings = get_settings()
    base = settings.public_base_url.rstrip("/")
    return {
        "anu_base_url": base,
        "version": "0.1.0",
        "mcp": {
            "transport": "http",
            "url": f"{base}/mcp",
            "fallback_internal": "http://localhost:7900/mcp",
        },
        "install_sh": f"{base}/install.sh",
        "static_install_sh": f"{base}/static/install.sh",
        "go_to_anu_skill": f"{base}/api/v1/bootstrap/skills/go-to-anu.tar.gz",
        "openapi": f"{base}/openapi.json",
        "ai_plugin": f"{base}/.well-known/ai-plugin.json",
        "skill_md_for_humans": f"{base}/skill.md",
    }
