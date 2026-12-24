"""FastAPI router: /api/v1/ppc/* — story pack distribution for the PPC launcher.

GET /api/v1/ppc/items
    The weapon-command item catalog.
GET /api/v1/ppc/packs
    Story packs under $PINKPOP_DATA_ROOT/ppc_packs/*.ppcpack that verify
    against the trusted signer keys. Packs that fail are left out.
GET /api/v1/ppc/packs/{pack_id}/download
    The pack file itself. Clients verify it again with their own pinned keys;
    the server listing is a convenience, not the trust anchor.

Read-only, VIEWER role. Publishing is done offline: sign with
``python -m ppc_sdk build`` and copy the file into the packs directory.

PPC_TRUSTED_KEYS  comma-separated Ed25519 public keys (hex) of pack signers
"""

from __future__ import annotations

import logging
import os
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from cure_oracle.security import Role, require_role
from ppc_sdk import SDK_VERSION
from ppc_sdk.items import builtin_catalog
from ppc_sdk.storypack import PackError, StoryPack, load_pack_file

router = APIRouter(prefix="/api/v1/ppc", tags=["ppc"])
_log = logging.getLogger(__name__)


def packs_dir() -> Path:
    return Path(os.getenv("PINKPOP_DATA_ROOT", ".")) / "ppc_packs"


def trusted_keys() -> set[str]:
    return {k.strip().lower() for k in os.getenv("PPC_TRUSTED_KEYS", "").split(",") if k.strip()}


class PackSummary(BaseModel):
    pack_id: str
    title: str
    version: str
    signer: str
    sha256: str
    size: int
    chapters: list[str]


class PackList(BaseModel):
    sdk_version: str
    packs: list[PackSummary]


def _verified_packs() -> dict[str, tuple[Path, StoryPack]]:
    keys = trusted_keys()
    found: dict[str, tuple[Path, StoryPack]] = {}
    directory = packs_dir()
    if not keys or not directory.is_dir():
        return found
    for path in sorted(directory.glob("*.ppcpack")):
        if path.is_symlink() or not path.is_file():
            continue
        try:
            pack = load_pack_file(path, keys)
        except (PackError, OSError) as exc:
            _log.warning("skipping %s: %s", path.name, exc)
            continue
        current = found.get(pack.pack_id)
        if current is None or _semver(pack.version) > _semver(current[1].version):
            found[pack.pack_id] = (path, pack)
    return found


def _semver(v: str) -> tuple[int, ...]:
    return tuple(int(x) for x in v.split("."))


@router.get("/items")
def ppc_items(_role: Role = Depends(require_role(Role.VIEWER))) -> dict:
    return {"sdk_version": SDK_VERSION, "items": [i.to_dict() for i in builtin_catalog()]}


@router.get("/packs", response_model=PackList)
def ppc_packs(_role: Role = Depends(require_role(Role.VIEWER))) -> PackList:
    packs = [
        PackSummary(
            pack_id=p.pack_id, title=p.title, version=p.version, signer=p.signer,
            sha256=p.sha256, size=path.stat().st_size,
            chapters=[c.chapter_id for c in p.chapters],
        )
        for path, p in _verified_packs().values()
    ]
    return PackList(sdk_version=SDK_VERSION, packs=packs)


@router.get("/packs/{pack_id}/download")
def ppc_pack_download(pack_id: str, _role: Role = Depends(require_role(Role.VIEWER))) -> FileResponse:
    entry = _verified_packs().get(pack_id)
    if entry is None:
        raise HTTPException(status_code=404, detail="pack not found")
    path, pack = entry
    return FileResponse(
        path, media_type="application/zip",
        filename=f"{pack.pack_id}-{pack.version}.ppcpack",
        headers={"X-PPC-Pack-SHA256": pack.sha256},
    )
