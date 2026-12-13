"""Original-PDF access: hash-verified allowlist, disabled by default, no path traversal."""

import hashlib

import pytest
from fastapi.testclient import TestClient

import api.source_pdf as source_pdf
from api.index import app

client = TestClient(app)
PDF_BYTES = b"%PDF-1.4\n% test fixture, not a real document\n"


@pytest.fixture
def registered(tmp_path, monkeypatch):
    """A fixture PDF registered under its real SHA256 in a temporary directory."""
    (tmp_path / "T.pdf").write_bytes(PDF_BYTES)
    monkeypatch.setitem(source_pdf.SOURCE_PDFS, "T.pdf", hashlib.sha256(PDF_BYTES).hexdigest())
    monkeypatch.setenv("SOURCE_PDF_DIR", str(tmp_path))
    return tmp_path


def test_disabled_by_default(monkeypatch):
    monkeypatch.delenv("SOURCE_PDF_DIR", raising=False)
    assert client.get("/api/source-pdf").json() == {"available": []}
    assert client.get("/api/source-pdf/D18.pdf").status_code == 404


def test_registered_pdf_is_listed_and_served(registered):
    assert "T.pdf" in client.get("/api/source-pdf").json()["available"]
    response = client.get("/api/source-pdf/T.pdf")
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.headers["content-disposition"].startswith("inline")
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.content == PDF_BYTES


def test_hash_mismatch_is_refused(registered):
    (registered / "T.pdf").write_bytes(PDF_BYTES + b"tampered")
    assert "T.pdf" not in client.get("/api/source-pdf").json()["available"]
    assert client.get("/api/source-pdf/T.pdf").status_code == 404


def test_missing_file_is_refused(registered):
    (registered / "T.pdf").unlink()
    assert client.get("/api/source-pdf/T.pdf").status_code == 404


@pytest.mark.parametrize("name", ["unknown.pdf", "..%2F..%2F.env", "%2e%2e%2f.env", "T.pdf%00", "T.PDF"])
def test_only_registered_names_are_served(registered, name):
    (registered / "unknown.pdf").write_bytes(PDF_BYTES)
    assert client.get(f"/api/source-pdf/{name}").status_code == 404


def test_registered_d18_hash_matches_baseline():
    assert source_pdf.SOURCE_PDFS["D18.pdf"] == "d0b34baa035331385acc5dd6929ce5e0ec5a227505ade3c69f2a37f84b6bd83b"
