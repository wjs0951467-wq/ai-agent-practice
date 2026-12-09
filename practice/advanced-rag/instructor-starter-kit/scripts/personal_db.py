
"""Personal PostgreSQL connection for local RAG operations."""

import json
import math
import os
import re

from contextlib import contextmanager

import psycopg
from psycopg import sql
from psycopg.rows import dict_row


EMBEDDING_DIM = 1536

REQUIRED_KEYS = (
    "DB_HOST",
    "DB_PORT",
    "DB_NAME",
    "DB_USER",
    "DB_PASSWORD",
    "DB_SCHEMA",
    "DB_SSLMODE",
)


def get_db_config():
    """Validate personal DB configuration before connecting."""

    if os.getenv("VERCEL") or os.getenv("VERCEL_ENV"):
        raise RuntimeError("Personal RAG DB is local-only")

    missing = [
        key for key in REQUIRED_KEYS
        if not os.getenv(key, "").strip()
    ]

    if missing:
        raise RuntimeError(
            "Missing DB configuration: " + ", ".join(missing)
        )

    config = {
        key: os.environ[key]
        for key in REQUIRED_KEYS
    }

    schema = config["DB_SCHEMA"]
    user = config["DB_USER"].split(".")[0]

    if not re.fullmatch(r"ax2_[a-z0-9_]+", schema):
        raise RuntimeError("Invalid personal schema")

    if user != schema + "_user":
        raise RuntimeError("DB account and schema mismatch")

    if config["DB_SSLMODE"] not in (
        "require", "verify-ca", "verify-full"
    ):
        raise RuntimeError("SSL connection required")

    return config


@contextmanager
def connect_personal_db(*, read_only=True):
    """Connect to the personal schema and verify DB identity."""

    config = get_db_config()

    expected_schema = config["DB_SCHEMA"]
    expected_user = config["DB_USER"].split(".")[0]

    with psycopg.connect(
        host=config["DB_HOST"],
        port=int(config["DB_PORT"]),
        dbname=config["DB_NAME"],
        user=config["DB_USER"],
        password=config["DB_PASSWORD"],
        sslmode=config["DB_SSLMODE"],
        connect_timeout=10,
    ) as conn:

        with conn.cursor() as cur:

            if read_only:
                cur.execute("SET TRANSACTION READ ONLY")

            cur.execute(
                sql.SQL(
                    "SET LOCAL search_path TO {}, extensions"
                ).format(
                    sql.Identifier(expected_schema)
                )
            )

            cur.execute("""
                SELECT current_user,
                       session_user,
                       current_schema()
            """)

            identity = cur.fetchone()

            if identity != (
                expected_user,
                expected_user,
                expected_schema,
            ):
                raise RuntimeError("DB identity mismatch")

        yield conn, expected_schema


def validate_embedding(embedding):
    """Validate a 1536-dimensional finite, non-zero vector."""

    if not isinstance(embedding, (list, tuple)):
        raise ValueError("Invalid embedding type")

    if len(embedding) != EMBEDDING_DIM:
        raise ValueError("Invalid embedding dimension")

    if any(
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        for value in embedding
    ):
        raise ValueError("Invalid embedding values")

    if not any(value != 0 for value in embedding):
        raise ValueError("Zero vector is not allowed")

    return json.dumps(
        embedding,
        allow_nan=False,
        separators=(",", ":"),
    )


def write_chunk_batch(conn, schema, rows):
    """Upsert a batch into the personal RAG table."""

    if schema != get_db_config()["DB_SCHEMA"]:
        raise RuntimeError("Unexpected target schema")

    params = []

    for row in rows:

        embedding = validate_embedding(row["embedding"])

        params.append((
            row["id"],
            row["source"],
            row["page"],
            row["content"],
            embedding,
        ))

    query = sql.SQL("""
        INSERT INTO {} (
            id, source, page, content, embedding
        )
        VALUES (
            %s, %s, %s, %s, %s::extensions.vector
        )
        ON CONFLICT (id) DO UPDATE SET
            source = EXCLUDED.source,
            page = EXCLUDED.page,
            content = EXCLUDED.content,
            embedding = EXCLUDED.embedding
    """).format(
        sql.Identifier(schema, "poc_chunks")
    )

    with conn.cursor() as cur:
        cur.executemany(query, params)


def upsert_chunks(rows):
    """Store chunks using the verified personal DB connection."""

    with connect_personal_db(
        read_only=False
    ) as (conn, schema):

        write_chunk_batch(conn, schema, rows)


def search_chunk_rows(conn, schema, embedding, match_count=4):
    """Search chunks through the personal vector function."""

    if schema != get_db_config()["DB_SCHEMA"]:
        raise RuntimeError("Unexpected target schema")

    if (
        isinstance(match_count, bool)
        or not isinstance(match_count, int)
        or not 1 <= match_count <= 10
    ):
        raise ValueError("match_count must be between 1 and 10")

    vector = validate_embedding(embedding)

    query = sql.SQL("""
        SELECT
            id,
            source,
            page,
            content,
            similarity
        FROM {}(
            %s::extensions.vector,
            %s::integer
        )
        ORDER BY similarity DESC, id
    """).format(
        sql.Identifier(schema, "poc_match_chunks")
    )

    with conn.cursor(row_factory=dict_row) as cur:

        cur.execute(
            query,
            (vector, match_count)
        )

        return cur.fetchall()


def search_chunks(embedding, match_count=4):
    """Search using a verified read-only personal DB connection."""

    validate_embedding(embedding)

    with connect_personal_db(
        read_only=True
    ) as (conn, schema):

        return search_chunk_rows(
            conn,
            schema,
            embedding,
            match_count
        )
