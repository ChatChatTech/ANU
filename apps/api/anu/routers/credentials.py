"""Credential download + public view."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession

from anu.db import get_db
from anu.models.catalog import CatalogObject
from anu.services.object_store import get_object

router = APIRouter()


@router.get("/{cid}/bundle.tar.gz", include_in_schema=False)
async def download_bundle(cid: str, db: AsyncSession = Depends(get_db)) -> Response:
    obj = await db.get(CatalogObject, cid)
    if obj is None or obj.object_type != "credential":
        raise HTTPException(404, "credential not found")
    if obj.status == "revoked":
        # Still allow download for transparency, but inform the consumer.
        pass
    key = obj.body.get("bundle_object_key")
    if not key:
        raise HTTPException(500, "credential has no object-store key")
    try:
        data = await get_object(key)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(502, f"object store fetch failed: {exc}") from exc
    return Response(
        content=data,
        media_type="application/gzip",
        headers={
            "Content-Disposition": f'attachment; filename="anu-cred-{cid}.tar.gz"',
            "X-Anu-Revocation-Status": obj.status,
        },
    )


@router.get("/{cid}")
async def view_credential(cid: str, db: AsyncSession = Depends(get_db)) -> dict:
    obj = await db.get(CatalogObject, cid)
    if obj is None or obj.object_type != "credential":
        raise HTTPException(404, "credential not found")
    body = dict(obj.body)
    # Drop the internal object-store key from the public view.
    body.pop("bundle_object_key", None)
    body["revocation_status"] = obj.status
    return body
