"""B6 real-DB CRUD verification server: the existing FastAPI app with a hard SQL guard (local, 127.0.0.1 only).

Run with the Starter Kit venv python, B6_MARKER set to a unique test identifier:
    B6_MARKER=B6-CRUD-<unique> python b6_guarded_crud_server.py

Allowed against the personal `crud_test` table (everything else is refused BEFORE it reaches the database):
  * SET / SELECT (session setup, identity check, list, health)
  * exactly one INSERT whose content starts with B6_MARKER
  * at most one UPDATE and one DELETE, only for the id returned by that INSERT (and an UPDATE whose new content
    still starts with B6_MARKER)
Writes are recorded in B6_STATE (json). No secret or env value is printed. LLM/LangSmith are not used here.
"""
import json
import os
import re
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[4] / "practice" / "advanced-rag" / "instructor-starter-kit"
sys.path.insert(0, str(KIT))
os.chdir(KIT)

from dotenv import load_dotenv  # noqa: E402

load_dotenv(KIT / ".env", override=False)

MARKER = os.environ.get("B6_MARKER", "").strip()
if not re.fullmatch(r"B6-CRUD-[A-Za-z0-9\-]{8,64}", MARKER):
    sys.exit("HOLD: B6_MARKER must look like B6-CRUD-<unique> (no unique test identifier, refusing to start)")
STATE_FILE = Path(os.environ.get("B6_STATE") or (Path(os.environ.get("TEMP", ".")) / "b6_crud_guard.json"))

# no LLM / LangSmith traffic from this process; PDF directory only for the local PDF link check
os.environ["LANGSMITH_TRACING"] = "false"
os.environ["LANGCHAIN_TRACING_V2"] = "false"
os.environ["LIVE_ENABLED"] = "0"
os.environ.setdefault("SOURCE_PDF_DIR", r"C:\temp")

import psycopg  # noqa: E402
import uvicorn  # noqa: E402

import api.index as idx  # noqa: E402  (imports api.crud, which loads .env again)

for name in ("LANGSMITH_API_KEY", "LANGCHAIN_API_KEY", "OPENAI_API_KEY"):
    os.environ.pop(name, None)

state = {"marker": MARKER, "allowed_id": None, "writes": [], "blocked": [], "statements": 0}


def save():
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


orig_execute = psycopg.Cursor.execute


def block(reason, text):
    state["blocked"].append({"reason": reason, "head": text.strip().split()[0].upper() if text.strip() else ""})
    save()
    raise RuntimeError("GUARD: " + reason)


def spy(self, query, params=None, **kw):
    text = query.as_string(self.connection) if hasattr(query, "as_string") else str(query)
    head = text.strip().split()[0].upper() if text.strip() else ""
    state["statements"] += 1
    if head in ("SET", "SELECT", "SHOW"):
        return orig_execute(self, query, params, **kw)
    if "crud_test" not in text:
        block("write outside crud_test", text)
    done = {w["kind"] for w in state["writes"]}
    if head == "INSERT":
        if "INSERT" in done or not params or not isinstance(params[0], str) or not params[0].startswith(MARKER):
            block("INSERT not allowed", text)
        result = orig_execute(self, query, params, **kw)
        row = self.fetchone()
        self.scroll(0, "absolute")
        state["allowed_id"] = row["id"] if isinstance(row, dict) else row[0]
        state["writes"].append({"kind": "INSERT", "id": state["allowed_id"]})
        save()
        return result
    if head in ("UPDATE", "DELETE"):
        allowed = state["allowed_id"]
        if head in done or allowed is None or not params or params[-1] != allowed:
            block(f"{head} not allowed (id mismatch or repeated)", text)
        if head == "UPDATE" and not str(params[0]).startswith(MARKER):
            block("UPDATE content must keep the test marker", text)
        result = orig_execute(self, query, params, **kw)
        state["writes"].append({"kind": head, "id": allowed})
        save()
        return result
    block("statement type not allowed", text)


psycopg.Cursor.execute = spy
save()
print("guarded CRUD server: marker accepted; allowed writes = 1 INSERT, 1 UPDATE, 1 DELETE (own id only)", flush=True)
uvicorn.run(idx.app, host="127.0.0.1", port=8000, log_level="warning")
