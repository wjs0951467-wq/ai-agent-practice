"""Chapter 02 (7-1): original PDF from a PRIVATE Supabase Storage bucket via short-lived signed URLs.

Mounted in api/index.py but fail-closed: without SOURCE_PDF_BUCKET and SOURCE_PDF_TOKEN every request answers 503
and the list endpoint reports enabled=false, so the UI shows no signed-URL button. A real bucket, the uploaded file
and the token need separate approval; until then only the mock/E2E tests exercise this path. The local
SOURCE_PDF_DIR path (api/source_pdf.py) is unchanged and takes precedence in the UI.

Safety model
  * Caller must send `Authorization: Bearer <SOURCE_PDF_TOKEN>`; unset token -> 503 (fail closed), wrong -> 401.
  * Only names in SOURCE_PDFS (same allowlist as the local path). The object key is derived from the registered
    SHA256 (source-pdfs/<sha256>.pdf), never from client input, so path traversal cannot reach another object.
  * The bucket must report public = false; a public bucket is refused (503) instead of handing out links.
  * Signed URL lifetime is clamped to 30..300 s (default 120). The response carries no key or service token.
  * Page must be an integer within the registered page count; the page goes in the URL fragment (#page=N).
Limitation: the server cannot re-hash a remote object without downloading it. Integrity relies on the
content-addressed key, which the upload step must write only after hashing the file (upload is not implemented here).
"""
from __future__ import annotations

import os
import secrets
from dataclasses import dataclass

from fastapi import APIRouter, Header, HTTPException, Query
from fastapi.responses import JSONResponse

from api.source_pdf import SOURCE_PDFS

SOURCE_PDF_PAGES = {"D18.pdf": 3}          # registered page counts (BASELINE / B6 viewer check: 3 pages)
TTL_MIN_S, TTL_MAX_S, TTL_DEFAULT_S = 30, 300, 120


@dataclass(frozen=True)
class StorageConfig:
    bucket: str
    token: str
    ttl_s: int


def storage_config() -> StorageConfig | None:
    bucket = (os.getenv("SOURCE_PDF_BUCKET") or "").strip()
    token = (os.getenv("SOURCE_PDF_TOKEN") or "").strip()
    if not bucket or not token:
        return None
    try:
        ttl = int((os.getenv("SOURCE_PDF_URL_TTL_S") or TTL_DEFAULT_S))
    except ValueError:
        ttl = TTL_DEFAULT_S
    return StorageConfig(bucket, token, min(max(ttl, TTL_MIN_S), TTL_MAX_S))


def object_key(name: str) -> str:
    return f"source-pdfs/{SOURCE_PDFS[name]}.pdf"


def _is_public(bucket_info) -> bool:
    value = bucket_info.get("public") if isinstance(bucket_info, dict) else getattr(bucket_info, "public", None)
    return value is not False          # unknown counts as public: refuse


def _authorized(authorization: str, token: str) -> bool:
    # bytes: compare_digest raises TypeError (-> HTTP 500) for non-ASCII str header values instead of returning False
    return secrets.compare_digest((authorization or "").encode("utf-8"), ("Bearer " + token).encode("utf-8"))


def issue_signed_url(name: str, page: int, authorization: str, storage, config: StorageConfig | None) -> dict:
    if config is None:
        raise HTTPException(503, "Original PDF storage is not configured")
    if not _authorized(authorization, config.token):
        raise HTTPException(401, "Invalid or missing token")
    if name not in SOURCE_PDFS:
        raise HTTPException(404, "Original PDF is not available")
    pages = SOURCE_PDF_PAGES.get(name)
    if not isinstance(page, int) or page < 1 or (pages is not None and page > pages):
        raise HTTPException(422, "page out of range")
    try:
        if _is_public(storage.get_bucket(config.bucket)):
            raise HTTPException(503, "Refusing to serve from a public bucket")
        signed = storage.from_(config.bucket).create_signed_url(object_key(name), config.ttl_s)
    except HTTPException:
        raise
    except Exception:  # noqa: BLE001 - provider messages may echo URLs/keys; return a fixed message
        raise HTTPException(503, "Original PDF storage unavailable") from None
    url = (signed or {}).get("signedURL") or (signed or {}).get("signedUrl")
    if not url:
        raise HTTPException(404, "Original PDF is not available")
    return {"name": name, "page": page, "url": f"{url}#page={page}", "expires_in": config.ttl_s,
            "sha256": SOURCE_PDFS[name]}


def _storage_client():  # pragma: no cover - real client only after approval
    from supabase import create_client
    return create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_ROLE_KEY"]).storage


router = APIRouter(prefix="/api/source-pdf-url", tags=["source-pdf-storage"])

# The signed URL is a bearer credential until it expires: never cached, never sent on as a Referer.
NO_STORE = {"Cache-Control": "no-store", "Pragma": "no-cache", "Referrer-Policy": "no-referrer"}


@router.get("")
def storage_sources():
    """Whether signed-URL access is configured and which names it covers. No secret is returned."""
    enabled = storage_config() is not None
    return {"enabled": enabled, "available": sorted(SOURCE_PDFS) if enabled else []}


@router.get("/{name}")
def signed_source_pdf(name: str, page: int = Query(1), authorization: str = Header(default="")):
    config = storage_config()
    if config is None:
        raise HTTPException(503, "Original PDF storage is not configured")
    if not _authorized(authorization, config.token):
        raise HTTPException(401, "Invalid or missing token")   # before any Storage client is created
    return JSONResponse(issue_signed_url(name, page, authorization, _storage_client(), config), headers=NO_STORE)
