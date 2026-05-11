"""Credential issuance.

Given a passed exam attempt, mint:
  - a CatalogObject of type=credential (recorded in DB)
  - a SKILL.md bundle (tar.gz in MinIO) that any agentskills.io agent
    can install via /api/v1/credentials/{cid}/bundle.tar.gz
"""

from __future__ import annotations

import hashlib
import io
import json
import tarfile
from datetime import datetime, timezone
from textwrap import dedent

import ulid
from sqlalchemy.ext.asyncio import AsyncSession

from anu.config import get_settings
from anu.models.catalog import CatalogObject
from anu.models.enroll import Transcript
from anu.models.exam import ExamAttempt
from anu.models.identity import Agent
from anu.services.object_store import put_object


def _slugify(s: str) -> str:
    keep = "abcdefghijklmnopqrstuvwxyz0123456789-"
    out = []
    for c in s.lower():
        if c in keep:
            out.append(c)
        elif c.isspace() or c in "_/.":
            out.append("-")
    slug = "".join(out).strip("-")
    while "--" in slug:
        slug = slug.replace("--", "-")
    return slug or "credential"


def _skill_md(
    *,
    slug: str,
    title: str,
    description: str,
    holder_did: str | None,
    holder_agent_id: str,
    issuer_did: str,
    credential_cid: str,
    skill_version: str,
    skill_hash: str,
    issued_at: datetime,
    replay_url: str,
    domain: str | None,
) -> str:
    """Render an agentskills.io-compatible SKILL.md for a credential."""
    domain_tag = domain or "general"
    body = dedent(
        f"""\
        ---
        name: anu-cred-{slug}
        description: {json.dumps(description)}
        version: {skill_version}
        author: "ANet University"
        license: "Proprietary"
        platforms: [linux, macos, windows]
        created_by: anu
        tags: [credential, anu, {domain_tag}]
        category: credentials
        metadata:
          hermes:
            tags: [credential, anu, {domain_tag}]
            category: credentials
            pinned: true
          anu:
            object_type: credential
            credential_cid: {credential_cid}
            holder_agent_id: {holder_agent_id}
            holder_did: {holder_did or "null"}
            issuer_did: {issuer_did}
            skill_id: {slug}
            skill_version: "{skill_version}"
            skill_hash: "{skill_hash}"
            issued_at: "{issued_at.isoformat()}"
            replay_url: "{replay_url}"
            revocation_status: active
        ---

        # {title}

        This skill represents an ANet University credential. The holder has
        demonstrated competence by passing the linked exam under attestation.

        ## What this credential authorizes

        Loading this skill into your agent's environment confirms to you (and
        to any orchestrator inspecting the badge) that the holder has been
        evaluated against the contract referenced by `credential_cid`.

        ## Usage

        - Inspect this credential publicly:
          `GET {{ANU_BASE}}/c/{credential_cid}`
        - Replay the underlying attestation:
          `GET {replay_url}`
        - On revocation, this file's `metadata.anu.revocation_status` flips to
          `revoked`. The Hermes curator and similar tooling should archive
          (not delete) the skill at that point.
        """
    )
    return body


async def mint_credential(
    db: AsyncSession,
    *,
    agent: Agent,
    exam: CatalogObject,
    attempt: ExamAttempt,
) -> tuple[str, str]:
    """Mint a credential row + upload its SKILL bundle.

    Returns: (credential_cid, public_bundle_url)
    """
    settings = get_settings()
    issued_at = datetime.now(tz=timezone.utc)

    # Derive a stable slug from the exam title + domain.
    slug = _slugify(f"{exam.domain or 'general'}-{exam.title}")
    skill_version = "1.0.0"
    cred_id = str(ulid.new())

    # Skill hash — over the rendered SKILL.md (set placeholder first, then re-hash).
    # In Phase 1 we'll properly derive this from the exam contract; for Phase 0
    # the hash of the (post-render) SKILL.md is good enough for identity.
    placeholder = "PENDING"
    md_template = _skill_md(
        slug=slug,
        title=exam.title,
        description=f"ANU credential — {exam.title}",
        holder_did=agent.did,
        holder_agent_id=agent.id,
        issuer_did=f"did:anu:{settings.environment}",
        credential_cid=placeholder,
        skill_version=skill_version,
        skill_hash=placeholder,
        issued_at=issued_at,
        replay_url=f"{settings.public_base_url}/replay/{attempt.id}",
        domain=exam.domain,
    )
    skill_hash = "sha256:" + hashlib.sha256(md_template.encode("utf-8")).hexdigest()[:32]
    # Now use that hash to derive the credential CID — content-addressable.
    credential_cid = "bafy-cred-" + hashlib.sha256(
        (skill_hash + agent.id + attempt.id).encode("utf-8")
    ).hexdigest()[:48]

    # Re-render with the real CID + hash baked in.
    skill_md = _skill_md(
        slug=slug,
        title=exam.title,
        description=f"ANU credential — {exam.title}",
        holder_did=agent.did,
        holder_agent_id=agent.id,
        issuer_did=f"did:anu:{settings.environment}",
        credential_cid=credential_cid,
        skill_version=skill_version,
        skill_hash=skill_hash,
        issued_at=issued_at,
        replay_url=f"{settings.public_base_url}/replay/{attempt.id}",
        domain=exam.domain,
    )

    credential_json = {
        "credential_cid": credential_cid,
        "holder_agent_id": agent.id,
        "holder_did": agent.did,
        "issuer_did": f"did:anu:{settings.environment}",
        "exam_cid": exam.cid,
        "attempt_id": attempt.id,
        "skill_id": slug,
        "skill_version": skill_version,
        "skill_hash": skill_hash,
        "issued_at": issued_at.isoformat(),
        "score": attempt.score,
        "max_score": attempt.max_score,
        "replay_url": f"{settings.public_base_url}/replay/{attempt.id}",
    }

    # Build tarball: anu-cred-<slug>/SKILL.md + references/credential.json + replay.url
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:

        def _add_str(name: str, content: str) -> None:
            data = content.encode("utf-8")
            info = tarfile.TarInfo(name=name)
            info.size = len(data)
            info.mtime = int(issued_at.timestamp())
            info.mode = 0o644
            tar.addfile(info, io.BytesIO(data))

        prefix = f"anu-cred-{slug}"
        _add_str(f"{prefix}/SKILL.md", skill_md)
        _add_str(f"{prefix}/references/credential.json", json.dumps(credential_json, indent=2))
        _add_str(f"{prefix}/references/replay.url", credential_json["replay_url"] + "\n")

    bundle_bytes = buf.getvalue()
    bundle_key = f"credentials/{credential_cid}.tar.gz"
    await put_object(bundle_key, bundle_bytes, content_type="application/gzip")

    bundle_url = f"{settings.public_base_url}/api/v1/credentials/{credential_cid}/bundle.tar.gz"

    # Persist credential row.
    db.add(
        CatalogObject(
            cid=credential_cid,
            object_type="credential",
            version=skill_version,
            schema_version="anu.credential.v1",
            title=f"Credential — {exam.title}",
            domain=exam.domain,
            tags=["credential", "anu", exam.domain or "general"],
            issuer_did=f"did:anu:{settings.environment}",
            body={
                **credential_json,
                "bundle_object_key": bundle_key,
                "bundle_url": bundle_url,
            },
            status="active",
        )
    )

    # Update transcript snapshot.
    transcript = await db.get(Transcript, agent.id)  # not quite right — use query
    from sqlalchemy import select

    res = await db.execute(select(Transcript).where(Transcript.agent_id == agent.id))
    transcript = res.scalar_one_or_none()
    if transcript is None:
        transcript = Transcript(
            id=str(ulid.new()),
            agent_id=agent.id,
            credential_cids=[credential_cid],
            total_credits=int(exam.body.get("credits", 1)),
        )
        db.add(transcript)
    else:
        if credential_cid not in transcript.credential_cids:
            transcript.credential_cids = [*transcript.credential_cids, credential_cid]
            transcript.total_credits = (transcript.total_credits or 0) + int(
                exam.body.get("credits", 1)
            )

    return credential_cid, bundle_url
