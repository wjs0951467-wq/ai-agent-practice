"""CRUD API gates that must hold BEFORE any database access (no DB is configured or touched in these tests)."""

import pytest
from fastapi.testclient import TestClient

import api.crud as crud
from api.index import app

client = TestClient(app)
ROUTES = [
    ("GET", "/api/crud/health", None),
    ("GET", "/api/crud", None),
    ("POST", "/api/crud", {"content": "x"}),
    ("PUT", "/api/crud/1", {"content": "x"}),
    ("DELETE", "/api/crud/1", None),
]


def call(method, path, body, token=None):
    headers = {"Authorization": f"Bearer {token}"} if token is not None else {}
    return client.request(method, path, json=body, headers=headers)


@pytest.mark.parametrize("method,path,body", ROUTES)
def test_token_not_configured_fails_closed(monkeypatch, method, path, body):
    monkeypatch.delenv("CRUD_API_TOKEN", raising=False)
    assert call(method, path, body, "anything").status_code == 503


@pytest.mark.parametrize("method,path,body", ROUTES)
def test_missing_or_wrong_token_is_rejected(monkeypatch, method, path, body):
    monkeypatch.setenv("CRUD_API_TOKEN", "expected-token")
    assert call(method, path, body).status_code == 401
    assert call(method, path, body, "wrong-token").status_code == 401


@pytest.mark.parametrize("method,path,body", ROUTES)
def test_crud_disabled_blocks_before_database(monkeypatch, method, path, body):
    monkeypatch.setenv("CRUD_API_TOKEN", "expected-token")
    monkeypatch.delenv("CRUD_ENABLED", raising=False)

    def forbidden(*args, **kwargs):
        raise AssertionError("database connection attempted while CRUD is disabled")

    monkeypatch.setattr(crud.psycopg, "connect", forbidden)
    assert call(method, path, body, "expected-token").status_code == 403


def test_input_validation(monkeypatch):
    monkeypatch.setenv("CRUD_API_TOKEN", "expected-token")
    assert call("POST", "/api/crud", {"content": ""}, "expected-token").status_code == 422
    assert call("POST", "/api/crud", {"content": "x" * 1001}, "expected-token").status_code == 422
