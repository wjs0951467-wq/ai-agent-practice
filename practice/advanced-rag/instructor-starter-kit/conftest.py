
"""Isolate the pytest environment from local LIVE RAG settings."""

import os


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


def pytest_unconfigure(config):
    """Restore the original process environment after testing."""

    original = getattr(config, "_rag_original_env", {})

    for key, value in original.items():

        if value is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = value
