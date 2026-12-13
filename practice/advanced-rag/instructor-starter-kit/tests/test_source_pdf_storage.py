"""Chapter 02 (7-1): private-Storage signed URL path, with a fake Storage client (no network, no bucket)."""
import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

import api.index as poc
import api.source_pdf_storage as sps
from tests.offline_helpers import offline  # noqa: F401 (fixture)

SHA = "d0b34baa035331385acc5dd6929ce5e0ec5a227505ade3c69f2a37f84b6bd83b"
CFG = sps.StorageConfig(bucket="private-pdfs", token="t" * 32, ttl_s=120)
AUTH = "Bearer " + "t" * 32


class FakeBucket:
    def __init__(self, store):
        self.store = store

    def create_signed_url(self, path, expires_in):
        self.store.calls.append((path, expires_in))
        if self.store.fail:
            raise RuntimeError("upstream said: key=SECRET-ish url=https://x")
        if path not in self.store.objects:
            return {"error": "not found"}
        return {"signedURL": f"https://storage.test/sign/{path}?token=abc"}


class FakeStorage:
    def __init__(self, public=False, objects=(f"source-pdfs/{SHA}.pdf",), fail=False):
        self.public, self.objects, self.fail, self.calls = public, set(objects), fail, []

    def get_bucket(self, name):
        return {"name": name, "public": self.public}

    def from_(self, bucket):
        return FakeBucket(self)


def issue(name="D18.pdf", page=3, auth=AUTH, storage=None, config=CFG):
    return sps.issue_signed_url(name, page, auth, storage or FakeStorage(), config)


def test_issues_short_lived_url_with_page_fragment():
    st = FakeStorage()
    r = issue(storage=st)
    assert r["url"].endswith("#page=3") and r["expires_in"] == 120 and r["sha256"] == SHA
    assert st.calls == [(f"source-pdfs/{SHA}.pdf", 120)]       # key derived from the registered hash
    assert "SERVICE" not in str(r) and "t" * 32 not in str(r)


@pytest.mark.parametrize("kw,status", [
    ({"config": None}, 503), ({"auth": ""}, 401), ({"auth": "Bearer wrong"}, 401),
    ({"name": "../.env"}, 404), ({"name": "d18.pdf"}, 404), ({"name": "D18.pdf/../x"}, 404),
    ({"page": 0}, 422), ({"page": 4}, 422),
    ({"storage": FakeStorage(public=True)}, 503), ({"storage": FakeStorage(objects=())}, 404),
])
def test_refusals(kw, status):
    with pytest.raises(HTTPException) as e:
        issue(**kw)
    assert e.value.status_code == status


def test_storage_error_does_not_leak_provider_text():
    with pytest.raises(HTTPException) as e:
        issue(storage=FakeStorage(fail=True))
    assert e.value.status_code == 503 and "SECRET" not in e.value.detail and "https" not in e.value.detail


def test_unknown_bucket_visibility_counts_as_public():
    class NoFlag(FakeStorage):
        def get_bucket(self, name):
            return {"name": name}
    with pytest.raises(HTTPException) as e:
        issue(storage=NoFlag())
    assert e.value.status_code == 503


@pytest.mark.parametrize("raw,ttl", [("5", 30), ("100000", 300), ("abc", 120), ("", 120)])
def test_ttl_is_clamped(monkeypatch, raw, ttl):
    monkeypatch.setenv("SOURCE_PDF_BUCKET", "b")
    monkeypatch.setenv("SOURCE_PDF_TOKEN", "x")
    monkeypatch.setenv("SOURCE_PDF_URL_TTL_S", raw)
    assert sps.storage_config().ttl_s == ttl


def test_router_fails_closed_without_configuration(monkeypatch):
    monkeypatch.delenv("SOURCE_PDF_BUCKET", raising=False)
    monkeypatch.delenv("SOURCE_PDF_TOKEN", raising=False)
    app = FastAPI()
    app.include_router(sps.router)
    assert TestClient(app).get("/api/source-pdf-url/D18.pdf?page=3").status_code == 503


# ---------------- mounted on the served app (2026-12-13): fail-closed by default, HTTP end to end with a fake ----------------
def configure(monkeypatch, storage=None):
    monkeypatch.setenv("SOURCE_PDF_BUCKET", "private-pdfs")
    monkeypatch.setenv("SOURCE_PDF_TOKEN", "t" * 32)
    created = []

    def client():
        created.append(1)
        return storage or FakeStorage()
    monkeypatch.setattr(sps, "_storage_client", client)
    return created


def test_mounted_but_disabled_without_configuration(monkeypatch):
    monkeypatch.delenv("SOURCE_PDF_BUCKET", raising=False)
    monkeypatch.delenv("SOURCE_PDF_TOKEN", raising=False)
    c = TestClient(poc.app)
    assert c.get("/api/source-pdf-url").json() == {"enabled": False, "available": []}
    assert c.get("/api/source-pdf-url/D18.pdf?page=3", headers={"Authorization": AUTH}).status_code == 503


def test_http_flow_issues_url_with_no_store_headers(monkeypatch):
    configure(monkeypatch)
    c = TestClient(poc.app)
    assert c.get("/api/source-pdf-url").json() == {"enabled": True, "available": ["D18.pdf"]}
    r = c.get("/api/source-pdf-url/D18.pdf?page=2", headers={"Authorization": AUTH})
    assert r.status_code == 200 and r.json()["url"].endswith("#page=2")
    assert r.headers["cache-control"] == "no-store" and r.headers["referrer-policy"] == "no-referrer"


def test_http_unauthorized_never_creates_a_storage_client(monkeypatch):
    created = configure(monkeypatch)
    c = TestClient(poc.app)
    # non-ASCII header (latin-1 byte) must be a plain 401, not a 500 from str compare_digest
    for h in ({}, {"Authorization": "Bearer wrong"}, {"Authorization": b"Bearer \xe9" + b"t" * 31}):
        assert c.get("/api/source-pdf-url/D18.pdf?page=1", headers=h).status_code == 401
    assert created == []


@pytest.mark.parametrize("path,status", [("/api/source-pdf-url/..%2F.env?page=1", 404),
                                         ("/api/source-pdf-url/D18.pdf?page=9", 422),
                                         ("/api/source-pdf-url/D18.pdf?page=abc", 422),
                                         ("/api/source-pdf-url/other.pdf?page=1", 404)])
def test_http_refusals(monkeypatch, path, status):
    configure(monkeypatch)
    assert TestClient(poc.app).get(path, headers={"Authorization": AUTH}).status_code == status


def test_http_public_bucket_refused(monkeypatch):
    configure(monkeypatch, FakeStorage(public=True))
    assert TestClient(poc.app).get("/api/source-pdf-url/D18.pdf?page=1", headers={"Authorization": AUTH}).status_code == 503


def test_local_pdf_routes_unaffected(monkeypatch):
    monkeypatch.delenv("SOURCE_PDF_DIR", raising=False)
    c = TestClient(poc.app)
    assert c.get("/api/source-pdf").json() == {"available": []}        # local list endpoint still answers
    assert c.get("/api/source-pdf/D18.pdf").status_code == 404           # and still refuses without SOURCE_PDF_DIR
