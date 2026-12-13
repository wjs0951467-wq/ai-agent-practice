"""Original-PDF access for search citations (Chapter 02 / B6).

Safety model:
  * Only file names in SOURCE_PDFS are ever served (no client-supplied path reaches the filesystem).
  * A file is served only if its SHA256 equals the registered hash (a replaced or edited file is refused).
  * Disabled unless SOURCE_PDF_DIR names a local directory. Vercel deployments exclude *.pdf (.vercelignore) and do
    not set it, so nothing is exposed there; the UI then shows no PDF links.
"""

import hashlib
import os
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

# source name as stored in poc_chunks.source -> expected SHA256 (BASELINE.md, D18.pdf)
SOURCE_PDFS = {
    "D18.pdf": "d0b34baa035331385acc5dd6929ce5e0ec5a227505ade3c69f2a37f84b6bd83b",
}

router = APIRouter(prefix="/api/source-pdf", tags=["source-pdf"])

# name -> (path, size, mtime_ns, expected_hash, verified)
_cache: dict = {}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def verified_path(name: str):
    """Path of a registered, hash-verified PDF, or None."""
    expected = SOURCE_PDFS.get(name)
    base = (os.getenv("SOURCE_PDF_DIR") or "").strip()
    if expected is None or not base:
        return None
    path = Path(base) / name
    try:
        stat = path.stat()
    except OSError:
        return None
    if not path.is_file():
        return None
    fingerprint = (str(path), stat.st_size, stat.st_mtime_ns, expected)
    cached = _cache.get(name)
    if cached is None or cached[0] != fingerprint:
        try:
            ok = _sha256(path) == expected
        except OSError:
            return None
        cached = (fingerprint, ok)
        _cache[name] = cached
    return path if cached[1] else None


@router.get("")
def available_sources():
    """Names the UI may link to. Empty when the directory is unset or a hash does not match."""
    return {"available": [name for name in SOURCE_PDFS if verified_path(name) is not None]}


@router.get("/{name}")
def get_source_pdf(name: str):
    path = verified_path(name)
    if path is None:
        raise HTTPException(404, "Original PDF is not available in this deployment")
    return FileResponse(
        path,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'inline; filename="{name}"',
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "private, no-store",
        },
    )
