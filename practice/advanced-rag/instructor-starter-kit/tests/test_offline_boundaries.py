"""The root conftest blocks real DB connections and network for every test (regression guard: psycopg/libpq is not
stopped by Python socket patches, so the connection boundary itself must be blocked)."""
import socket

import psycopg
import pytest

from scripts import personal_db


def test_psycopg_connection_entry_points_are_blocked():
    for connect in (psycopg.connect, psycopg.Connection.connect, personal_db.psycopg.connect):
        with pytest.raises(AssertionError, match="real database connection"):
            connect("host=db.invalid dbname=x user=x")


def test_non_loopback_socket_is_refused_and_tracing_is_off():
    s = socket.socket()
    try:
        with pytest.raises(AssertionError, match="real network access"):
            s.connect(("203.0.113.1", 443))
    finally:
        s.close()
    import os
    assert os.environ["LANGSMITH_TRACING"] == "false" and os.environ["LANGCHAIN_TRACING_V2"] == "false"
