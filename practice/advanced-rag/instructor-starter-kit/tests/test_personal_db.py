
"""Offline regression tests for personal PostgreSQL RAG."""

from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from psycopg import sql
from scripts import personal_db as db
from scripts import ingest
from api.index import retrieve


SCHEMA = "ax2_test_student"
VECTOR = [1.0] + [0.0] * 1535

STATE = {
    "question": "Synthetic retrieval test",
    "live": True,
}


@pytest.fixture(autouse=True)
def isolated_config(monkeypatch):

    config = {
        "DB_HOST": "synthetic.invalid",
        "DB_PORT": "5432",
        "DB_NAME": "postgres",
        "DB_USER": SCHEMA + "_user",
        "DB_PASSWORD": "synthetic-password",
        "DB_SCHEMA": SCHEMA,
        "DB_SSLMODE": "require",
        "RAG_DB_BACKEND": "personal",
        "RAG_DATA_MODE": "legacy",
        "RETRIEVAL_RPC": "poc_match_chunks",
        "ONLINE_INGEST_MODE": "",
        "LIVE_ENABLED": "0",
        "LANGSMITH_TRACING": "false",
    }

    for key, value in config.items():
        monkeypatch.setenv(key, value)

    monkeypatch.delenv("VERCEL", raising=False)
    monkeypatch.delenv("VERCEL_ENV", raising=False)

    with patch(
        "scripts.personal_db.psycopg.connect",
        side_effect=AssertionError("Real DB connection blocked")
    ) as connection, patch(
        "langchain_openai.OpenAIEmbeddings",
        side_effect=AssertionError("Real embedding blocked")
    ), patch(
        "supabase.create_client",
        side_effect=AssertionError("REST connection blocked")
    ), patch(
        "langchain_openai.ChatOpenAI",
        side_effect=AssertionError("Real LLM blocked")
    ):

        yield connection


# 1. Personal DB configuration isolation: 8 tests

@pytest.mark.parametrize("overrides", [
    {"DB_SCHEMA": "public"},
    {"DB_SCHEMA": "ax2_other_synthetic"},
    {"DB_USER": "invalid_user"},
    {"DB_SCHEMA": ""},
    {"DB_PASSWORD": ""},
    {"DB_SSLMODE": "disable"},
    {"VERCEL": "1", "VERCEL_ENV": "preview"},
    {"VERCEL": "1", "VERCEL_ENV": "production"},
])
def test_invalid_configuration_blocked(
    monkeypatch,
    isolated_config,
    overrides,
):

    for key, value in overrides.items():
        monkeypatch.setenv(key, value)

    with pytest.raises(RuntimeError):
        with db.connect_personal_db():
            pytest.fail("Invalid connection accepted")

    isolated_config.assert_not_called()


# 2. Invalid embedding validation: 4 tests

@pytest.mark.parametrize("vector", [
    [1.0] * 10,
    [0.0] * 1536,
    [float("nan")] * 1536,
    [float("inf")] * 1536,
])
def test_invalid_embedding_blocked(vector):

    with pytest.raises(ValueError):
        db.validate_embedding(vector)


# 3. Retrieval configuration: 3 tests

@pytest.mark.parametrize(
    "key,value,error",
    [
        ("RAG_DB_BACKEND", "rest", RuntimeError),
        ("RAG_DB_BACKEND", "invalid", ValueError),
        ("RAG_DATA_MODE", "hybrid", ValueError),
    ]
)
def test_unsafe_retrieval_blocked(
    monkeypatch,
    key,
    value,
    error,
):

    monkeypatch.setenv(key, value)

    with patch(
        "langchain_openai.OpenAIEmbeddings"
    ) as model:

        with pytest.raises(error):
            retrieve(STATE)

        model.assert_not_called()


# 4. MOCK retrieval: 1 test

def test_mock_retrieval_no_embedding():

    with patch(
        "langchain_openai.OpenAIEmbeddings"
    ) as model:

        result = retrieve({
            "question": "Synthetic mock test",
            "live": False,
        })

        assert result == {"evidence": []}
        model.assert_not_called()


# 5. Retrieval preflight failure: 1 test

def test_retrieval_preflight_failure():

    with patch(
        "scripts.personal_db.connect_personal_db",
        side_effect=RuntimeError("Synthetic failure")
    ), patch(
        "langchain_openai.OpenAIEmbeddings"
    ) as model:

        with pytest.raises(RuntimeError):
            retrieve(STATE)

        model.assert_not_called()


# Synthetic DB session helper

@contextmanager
def fake_connection(*, read_only=True):

    conn = MagicMock()

    cursor = conn.cursor.return_value.__enter__.return_value
    cursor.fetchone.return_value = (True, True)

    yield conn, SCHEMA


# 6. Personal retrieval integration: 1 test

def test_personal_retrieval_integration():

    evidence = [{
        "id": "SYN-001",
        "source": "synthetic",
        "page": 1,
        "content": "Synthetic evidence",
        "similarity": 1.0,
    }]

    with patch(
        "scripts.personal_db.connect_personal_db",
        new=fake_connection
    ), patch.object(
        sql.Identifier,
        "as_string",
        return_value='"ax2_test_student"."poc_match_chunks"'
    ), patch(
        "scripts.personal_db.search_chunk_rows",
        return_value=evidence
    ) as search, patch(
        "langchain_openai.OpenAIEmbeddings"
    ) as model:

        model.return_value.embed_query.return_value = VECTOR

        result = retrieve(STATE)

        assert result["evidence"] == evidence
        assert result["usage"]["embedding_calls"] == 1
        assert result["usage"]["llm_calls"] == 0
        assert result["usage"]["http_requests"]["db"] == 0
        assert result["usage"]["db_sql_searches"] == 1

        model.return_value.embed_query.assert_called_once()
        search.assert_called_once()

        assert search.call_args.kwargs["match_count"] == 4


# Synthetic preparation result

@pytest.fixture
def prepared_document():

    return SimpleNamespace(
        code=0,
        sha256="synthetic-hash",
        status="PASS",
        stage="chunk",
        parser="synthetic",
        parser_version="1",
        selection_reason="offline test",
        attempts=[],
        layout_notes=[],
        pages=[],
        document_findings=[],
        chunk_status="PASS",
        message="Synthetic preparation passed",
        rows=[{
            "id": "SYN-001",
            "source": "synthetic",
            "page": 1,
            "content": "Synthetic document",
        }],
        chunk_ids=["SYN-001"],
    )


# 7. Ingest preflight failure: 1 test

def test_ingest_preflight_failure(prepared_document):

    factory = MagicMock()

    with patch(
        "scripts.ingest.prepare",
        return_value=prepared_document
    ), patch(
        "scripts.personal_db.connect_personal_db",
        side_effect=RuntimeError("Synthetic DB failure")
    ), patch(
        "scripts.personal_db.upsert_chunks"
    ) as writer:

        code, report = ingest.run(
            Path("synthetic.pdf"),
            approved=True,
            personal_db=True,
            embedder_factory=factory,
        )

        assert code == 4
        assert report.stage == "db_preflight"
        assert report.embedding_calls == 0
        assert report.db_writes == 0

        factory.assert_not_called()
        writer.assert_not_called()


# 8. Personal ingest integration: 1 test

def test_personal_ingest_integration(prepared_document):

    factory = MagicMock()

    factory.return_value.embed_documents.return_value = [
        VECTOR
    ]

    with patch(
        "scripts.ingest.prepare",
        return_value=prepared_document
    ), patch(
        "scripts.personal_db.connect_personal_db",
        new=fake_connection
    ), patch.object(
        sql.Identifier,
        "as_string",
        return_value='"ax2_test_student"."poc_chunks"'
    ), patch(
        "scripts.personal_db.upsert_chunks"
    ) as writer:

        code, report = ingest.run(
            Path("synthetic.pdf"),
            approved=True,
            personal_db=True,
            embedder_factory=factory,
        )

        assert code == 0
        assert report.status == "PASS"
        assert report.chunks == 1
        assert report.embedding_calls == 1
        assert report.db_writes == 1
        assert report.db_http_requests is None

        writer.assert_called_once()

        rows = writer.call_args.args[0]

        assert len(rows) == 1
        assert rows[0]["embedding"] == VECTOR
        assert rows[0]["id"] == "SYN-001"