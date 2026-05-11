#!/usr/bin/env python3
"""Install an ANU credential bundle into ~/.hermes/skills/anu/cred/<slug>/.

Used by the go-to-anu skill after `anu_finalize_exam` returns a bundle URL.

Usage:
    python install_credential.py https://anu.example/api/v1/credentials/<cid>/bundle.tar.gz
"""

from __future__ import annotations

import io
import os
import sys
import tarfile
import urllib.request
from pathlib import Path


def install(bundle_url: str) -> None:
    skills_root = Path.home() / ".hermes" / "skills" / "anu" / "cred"
    skills_root.mkdir(parents=True, exist_ok=True)

    # Auth header optional — many bundle URLs are pre-signed.
    api_key = os.environ.get("ANU_API_KEY")
    headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}

    req = urllib.request.Request(bundle_url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as resp:  # noqa: S310
        if resp.status >= 400:
            sys.exit(f"download failed: HTTP {resp.status}")
        data = resp.read()

    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
        # Find the SKILL.md to derive the slug.
        skill_md = next((m for m in tar.getmembers() if m.name.endswith("SKILL.md")), None)
        if skill_md is None:
            sys.exit("bundle has no SKILL.md")
        f = tar.extractfile(skill_md)
        if f is None:
            sys.exit("could not read SKILL.md from bundle")
        content = f.read().decode("utf-8", errors="replace")
        slug = _extract_slug(content)
        target = skills_root / slug
        target.mkdir(parents=True, exist_ok=True)

        # Re-open and extract everything stripping the first path component.
        for m in tar.getmembers():
            parts = Path(m.name).parts
            if len(parts) <= 1:
                continue
            rel = Path(*parts[1:])
            out = target / rel
            if m.isdir():
                out.mkdir(parents=True, exist_ok=True)
                continue
            out.parent.mkdir(parents=True, exist_ok=True)
            extracted = tar.extractfile(m)
            if extracted is None:
                continue
            out.write_bytes(extracted.read())

    print(f"installed: {target}")
    print(f"invoke with: /{slug}")


def _extract_slug(skill_md: str) -> str:
    """Read `name:` from the frontmatter."""
    in_fm = False
    for line in skill_md.splitlines():
        line = line.strip()
        if line == "---":
            in_fm = not in_fm
            continue
        if in_fm and line.startswith("name:"):
            return line.split(":", 1)[1].strip().strip("\"'")
    sys.exit("could not find `name:` in SKILL.md frontmatter")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: install_credential.py <bundle_url>")
    install(sys.argv[1])
