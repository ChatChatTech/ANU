"""Catalog endpoints — discovery + publish."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from anu.db import get_db
from anu.models.catalog import CatalogObject

router = APIRouter()


class CatalogObjectOut(BaseModel):
    cid: str
    object_type: str
    title: str
    domain: str | None
    tags: list[str]
    version: str
    status: str
    body: dict[str, Any]


@router.get("", response_model=list[CatalogObjectOut])
async def list_objects(
    object_type: str | None = Query(default=None),
    domain: str | None = Query(default=None),
    limit: int = Query(default=20, le=100),
    db: AsyncSession = Depends(get_db),
) -> list[CatalogObjectOut]:
    stmt = select(CatalogObject).where(CatalogObject.status == "active").limit(limit)
    if object_type is not None:
        stmt = stmt.where(CatalogObject.object_type == object_type)
    if domain is not None:
        stmt = stmt.where(CatalogObject.domain == domain)
    res = await db.execute(stmt)
    return [CatalogObjectOut.model_validate(o, from_attributes=True) for o in res.scalars()]


@router.get("/{cid}", response_model=CatalogObjectOut)
async def get_object(cid: str, db: AsyncSession = Depends(get_db)) -> CatalogObjectOut:
    obj = await db.get(CatalogObject, cid)
    if obj is None:
        raise HTTPException(status_code=404, detail="not found")
    return CatalogObjectOut.model_validate(obj, from_attributes=True)
