"""B5 real RAG verification driver. Since the LCEL integration it goes through POST /api/query (FastAPI TestClient,
in-process, LIVE gate with a process-only random token), i.e. the real service path incl. the LCEL answer chain.

Usage (Starter Kit venv python):
  python b5_real_rag_check.py preflight            offline checks only (no network, no DB connection)
  python b5_real_rag_check.py run --approved       exactly one embedding request, one read-only DB search,
                                                   one LLM request (hard-capped); needs explicit approval
Secrets/env values are never printed. The result JSON (contains document text) is written outside the
repository: $B5_OUT or the system temp directory.
"""
import json
import os
import re
import sys
import tempfile
from pathlib import Path

KIT = Path(__file__).resolve().parents[4] / "practice" / "advanced-rag" / "instructor-starter-kit"
SCRATCH = Path(os.environ.get("B5_OUT") or tempfile.gettempdir())
sys.path.insert(0, str(KIT))
os.chdir(KIT)

from dotenv import load_dotenv  # noqa: E402

load_dotenv(KIT / ".env", override=False)

# Import the pipeline FIRST: api/crud.py calls load_dotenv() at import time and would re-add removed keys.
import api.index  # noqa: E402,F401

# --- no LangSmith traffic of any kind: tracing off AND no key in this process
os.environ["LANGSMITH_TRACING"] = "false"
os.environ["LANGCHAIN_TRACING_V2"] = "false"
for name in ("LANGSMITH_API_KEY", "LANGCHAIN_API_KEY", "LANGSMITH_AGENT_ID", "LANGSMITH_AGENT_ENVIRONMENT"):
    os.environ.pop(name, None)
# baseline setting (800 exhausted reasoning tokens -> empty answer); process-only
os.environ["CHAT_MAX_TOKENS"] = "2000"

QUESTION = "안전대 착용 전 점검사항은 무엇인가요?"   # scripts/eval_questions.example.json, gold_pages=[3]
GOLD_PAGES = [3]
APPROVED_BASE = "https://api.openai.com/v1"


def preflight():
    rows = []

    def add(name, ok, note=""):
        rows.append((name, bool(ok), note))

    def is_set(k):
        return bool(os.environ.get(k, "").strip())

    add("OPENAI_API_KEY", is_set("OPENAI_API_KEY"), "set (hidden)" if is_set("OPENAI_API_KEY") else "MISSING")
    add("CHAT_MODEL", is_set("CHAT_MODEL"), os.environ.get("CHAT_MODEL", "MISSING"))
    bases = [os.environ.get("OPENAI_BASE_URL", "").strip(), os.environ.get("OPENAI_API_BASE", "").strip()]
    add("OPENAI base url default", all(not b or b.rstrip("/") == APPROVED_BASE for b in bases))
    add("not on Vercel", not (os.environ.get("VERCEL") or os.environ.get("VERCEL_ENV")))
    try:
        import api.index as idx
        add("RAG_DB_BACKEND=postgres", (os.getenv("RAG_DB_BACKEND") or "").strip().lower() in ("postgres", "personal"))
        add("data_mode=legacy", idx.data_mode() == "legacy")
        add("retrieval rpc=poc_match_chunks", idx.retrieval_rpc() == "poc_match_chunks")
        add("ONLINE_INGEST_MODE unset", not (os.getenv("ONLINE_INGEST_MODE") or "").strip())
    except Exception as e:  # noqa: BLE001
        add("pipeline config import", False, type(e).__name__)
    try:
        from scripts.personal_db import get_db_config
        cfg = get_db_config()
        add("personal DB config valid (offline)", bool(cfg), "schema/account match, sslmode ok")
    except Exception as e:  # noqa: BLE001
        add("personal DB config valid (offline)", False, type(e).__name__)
    add("LangSmith key removed / tracing off",
        not is_set("LANGSMITH_API_KEY") and os.environ["LANGSMITH_TRACING"] == "false")
    ok = all(r[1] for r in rows)
    print("B5 PREFLIGHT (network calls=0, DB connections=0)")
    for name, passed, note in rows:
        print(f"  {name:<40} {'PASS' if passed else 'HOLD'}  {note}")
    print("PREFLIGHT", "PASS" if ok else "HOLD")
    return ok


def run():
    import httpx
    import psycopg
    from langsmith import tracing_context

    import api.index as idx

    # ---------- hard caps ----------
    def capped_client(counts, name, timeout):
        counts.setdefault(name, 0)

        def hook(request):
            counts[name] += 1
            if counts[name] > 1:
                raise RuntimeError(f"CAP: second {name} request blocked")
            if request.url.host != "api.openai.com":
                raise RuntimeError(f"CAP: unexpected host for {name}")

        return httpx.Client(timeout=httpx.Timeout(timeout), transport=httpx.HTTPTransport(retries=0),
                            event_hooks={"request": [hook]})

    idx.counted_client = capped_client

    stmts = []
    forbidden = re.compile(r"^\s*(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|TRUNCATE|GRANT|REVOKE|COPY|CALL|DO|MERGE)\b", re.I)
    orig_execute = psycopg.Cursor.execute

    def spy(self, query, params=None, **kw):
        text = query.as_string(self.connection) if hasattr(query, "as_string") else str(query)
        if forbidden.match(text):
            raise RuntimeError("CAP: write statement blocked")
        stmts.append({"kind": text.strip().split()[0].upper(),
                      "search": "poc_match_chunks" in text and "has_function_privilege" not in text})
        return orig_execute(self, query, params, **kw)

    psycopg.Cursor.execute = spy

    # LCEL chain spy: counts how often the service builds/invokes the chain (does not alter it)
    import secrets
    from fastapi.testclient import TestClient
    chain_runs = []
    real_build = idx.build_answer_chain

    def spy_build(model):
        chain = real_build(model)
        real_invoke = chain.invoke
        steps = [type(x).__name__ for x in (getattr(chain, "bound", chain).steps)]

        def invoke(value, *a, **k):
            chain_runs.append({"steps": steps, "variables": sorted(value)})
            return real_invoke(value, *a, **k)
        return _Wrapped(chain, invoke)
    idx.build_answer_chain = spy_build

    class _Wrapped:
        def __init__(self, chain, invoke):
            self.chain, self.invoke = chain, invoke

    token = secrets.token_urlsafe(24)  # process-only gate credential; never printed or stored
    os.environ["POC_TOKEN"], os.environ["LIVE_ENABLED"] = token, "1"
    out = {"question": QUESTION}
    try:
        with tracing_context(enabled=False):
            resp = TestClient(idx.app).post("/api/query", json={"question": QUESTION, "live": True},
                                            headers={"Authorization": "Bearer " + token})
        if resp.status_code != 200:
            raise RuntimeError(f"HTTP {resp.status_code}")
        result = resp.json()
    except Exception as e:  # noqa: BLE001
        tb = e.__traceback__
        while tb is not None and tb.tb_next is not None:
            tb = tb.tb_next
        where = f"{Path(tb.tb_frame.f_code.co_filename).name}:{tb.tb_lineno}" if tb else "?"
        print("RUN: FAIL error_type=", type(e).__name__, "where=", where)
        print("DB statements executed:", [s["kind"] for s in stmts])
        return 1
    finally:
        psycopg.Cursor.execute = orig_execute

    usage = result.get("usage") or {}
    evidence = result.get("sources") or []        # API response sources (id, source, page, similarity)
    out.update({
        "route": result.get("route"),
        "response_keys": sorted(result),
        "mode": result.get("mode"),
        "answer": result.get("answer"),
        "evidence": evidence,
        "usage": usage,
        "chain_runs": chain_runs,
        "db_statements": stmts,
    })
    (SCRATCH / "b5_result_lcel.json").write_text(json.dumps(out, ensure_ascii=False, indent=2, default=str), encoding="utf-8")

    print("route:", result.get("route"))
    print("usage:", json.dumps({k: usage.get(k) for k in (
        "embedding_calls", "llm_calls", "http_requests", "input_tokens", "output_tokens", "reasoning_tokens",
        "finish_reason", "truncated", "empty_answer", "db_sql_searches", "chain", "citations")}, ensure_ascii=False))
    print("response keys:", sorted(result), "mode:", result.get("mode"))
    print("LCEL chain invocations:", chain_runs)
    print("DB statements:", [("SEARCH" if s["search"] else s["kind"]) for s in stmts])
    print("retrieved:")
    for rank, r in enumerate(evidence, 1):
        print(f"  #{rank} id={r['id']} source={r['source']} page={r['page']} similarity={r.get('similarity')}")
    print("gold page hit:", [rank for rank, r in enumerate(evidence, 1) if r["page"] in GOLD_PAGES])
    print("ANSWER:\n" + (result.get("answer") or ""))
    return 0


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "preflight"
    if mode == "preflight":
        sys.exit(0 if preflight() else 2)
    if mode == "run":
        if "--approved" not in sys.argv:
            sys.exit("RUN: HOLD (external calls require explicit approval: --approved); no call made")
        if not preflight():
            print("RUN: HOLD (preflight failed; no external call made)")
            sys.exit(2)
        sys.exit(run())
    sys.exit("unknown mode")
