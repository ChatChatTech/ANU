"""S3-compatible object store helper (MinIO in dev, R2 in prod).

The bucket is created at first-startup by the `minio-init` compose service.
We use aioboto3 for async-friendly puts/gets.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncIterator

import aioboto3

from anu.config import get_settings


@asynccontextmanager
async def _client() -> AsyncIterator[object]:
    s = get_settings()
    session = aioboto3.Session()
    async with session.client(
        "s3",
        endpoint_url=s.object_store_endpoint,
        region_name=s.object_store_region,
        aws_access_key_id=s.object_store_access_key.get_secret_value(),
        aws_secret_access_key=s.object_store_secret_key.get_secret_value(),
    ) as c:
        yield c


async def put_object(key: str, body: bytes, content_type: str = "application/octet-stream") -> str:
    """Upload bytes, return the bucket-relative key."""
    s = get_settings()
    async with _client() as c:
        await c.put_object(
            Bucket=s.object_store_bucket,
            Key=key,
            Body=body,
            ContentType=content_type,
        )
    return key


async def get_object(key: str) -> bytes:
    s = get_settings()
    async with _client() as c:
        resp = await c.get_object(Bucket=s.object_store_bucket, Key=key)
        async with resp["Body"] as stream:
            return await stream.read()


async def presigned_url(key: str, expires_in: int = 600) -> str:
    s = get_settings()
    async with _client() as c:
        return await c.generate_presigned_url(
            "get_object",
            Params={"Bucket": s.object_store_bucket, "Key": key},
            ExpiresIn=expires_in,
        )
