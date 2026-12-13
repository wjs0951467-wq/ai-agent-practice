
"""Isolate the pytest environment from local LIVE RAG settings."""

import os
import socket

import pytest


ISOLATED_ENV_KEYS = (
    "DB_HOST",
    "DB_PORT",
    "DB_NAME",
    "DB_USER",
    "DB_PASSWORD",
    "DB_SCHEMA",
    "DB_SSLMODE",
    "RAG_DB_BACKEND",
    "OPENAI_API_KEY",
    "SUPABASE_URL",
    "SUPABASE_SERVICE_ROLE_KEY",
    "POC_TOKEN",
    "LANGSMITH_API_KEY",
)

SAFE_TEST_ENV = {
    "PYTHON_DOTENV_DISABLED": "1",
    "LIVE_ENABLED": "0",
    "LANGSMITH_TRACING": "false",
}


def pytest_configure(config):
    """Isolate local credentials before test collection."""

    keys = set(ISOLATED_ENV_KEYS) | set(SAFE_TEST_ENV)

    config._rag_original_env = {
        key: os.environ.get(key)
        for key in keys
    }

    for key in ISOLATED_ENV_KEYS:
        os.environ.pop(key, None)

    os.environ.update(SAFE_TEST_ENV)


@pytest.fixture(autouse=True)
def _offline_boundaries(monkeypatch):
    """Hard boundaries for every test. psycopg (libpq) opens its own sockets and is not stopped by Python socket
    patches, so the DB connection itself is blocked. Non-loopback sockets (LLM, embedding, Supabase, LangSmith) are
    refused. A test may still replace these with its own fake (its monkeypatch runs later and wins)."""
    import psycopg

    def no_db(*a, **k):
        raise AssertionError("real database connection attempted in tests")

    monkeypatch.setattr(psycopg, "connect", no_db)
    monkeypatch.setattr(psycopg.Connection, "connect", classmethod(no_db))
    monkeypatch.setattr(psycopg.AsyncConnection, "connect", classmethod(no_db))

    real_connect = socket.socket.connect

    def loopback_only(sock, address, *a, **k):
        host = address[0] if isinstance(address, tuple) else address
        if host not in ("127.0.0.1", "::1", "localhost"):
            raise AssertionError(f"real network access attempted: {host}")
        return real_connect(sock, address, *a, **k)

    monkeypatch.setattr(socket.socket, "connect", loopback_only)
    monkeypatch.setenv("LANGSMITH_TRACING", "false")
    monkeypatch.setenv("LANGCHAIN_TRACING_V2", "false")


def pytest_unconfigure(config):
    """Restore the original process environment after testing."""

    original = getattr(config, "_rag_original_env", {})

    for key, value in original.items():

        if value is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = value
