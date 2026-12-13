"""B5 real RAG verification driver. Since the LCEL integration it goes through POST /api/query (FastAPI TestClient,
in-process, LIVE gate with a process-only random token), i.e. the real service path incl. the LCEL answer chain.

Usage (Starter Kit venv python):
  python b5_real_rag_check.py preflight            offline checks only (no network, no DB connection)
  python b5_real_rag_check.py run --approved       exactly one embedding request, one read-only DB search,
                                                   one LLM request (hard-capped); needs explicit approval
  python b5_real_rag_check.py dry-run              same service path with every external boundary blocked in-process
                                                   (psycopg connect, OpenAI HTTP, LangSmith): 0 external calls
  add --format structured to the commands          ANSWER_FORMAT=structured: plain sequential Python path with
                                                   the PydanticOutputParser chain; runtime spies prove which path ran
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
        fmt = idx.answer_format()
        add(f"ANSWER_FORMAT={fmt} valid", True)
        if fmt == "structured":
            import api.structured_rag as sr
            add("structured path present (run_sequential, PydanticOutputParser)",
                callable(getattr(idx, "run_sequential", None)) and type(sr.ANSWER_PARSER).__name__ == "PydanticOutputParser")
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


class DryRunBlocked(RuntimeError):
    pass


def run(dry=False):
    import httpx
    import psycopg
    from langsmith import tracing_context

    import api.index as idx

    dry_hits = []    # boundaries reached and blocked (the service may turn a block into an HTTP error response)
    if dry:
        # psycopg/libpq opens its own sockets (Python socket patches do not stop it): block the connection itself.
        def no_db(*a, **k):
            dry_hits.append("db")
            raise DryRunBlocked("DRY-RUN: DB connection blocked")
        psycopg.connect = no_db
        psycopg.Connection.connect = classmethod(no_db)

    # ---------- hard caps ----------
    def capped_client(counts, name, timeout):
        counts.setdefault(name, 0)

        def hook(request):
            if dry:
                dry_hits.append(name)
                raise DryRunBlocked(f"DRY-RUN: {name} request blocked")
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

    # structured-mode spies: which execution path, which chain, whether PydanticOutputParser actually parsed
    path = {"graph_invoke": 0, "run_sequential": 0, "structured_chain_built": 0, "pydantic_parse": 0, "steps": None}
    import api.structured_rag as sr
    real_graph, real_seq, real_ssc = idx.graph, idx.run_sequential, sr.build_structured_chain

    class _GraphSpy:
        def invoke(self, *a, **k):
            path["graph_invoke"] += 1
            return real_graph.invoke(*a, **k)

    def seq_spy(*a, **k):
        path["run_sequential"] += 1
        return real_seq(*a, **k)

    def ssc_spy(model, strategy="prompt_json"):
        chain = real_ssc(model, strategy)
        path["structured_chain_built"] += 1
        path["steps"] = [type(x).__name__ for x in getattr(chain, "bound", chain).steps]
        return chain
    parser_cls = type(sr.ANSWER_PARSER)
    real_parse = parser_cls.parse

    def parse_spy(self, text):
        path["pydantic_parse"] += 1
        return real_parse(self, text)
    idx.graph, idx.run_sequential, sr.build_structured_chain = _GraphSpy(), seq_spy, ssc_spy
    parser_cls.parse = parse_spy

    token = secrets.token_urlsafe(24)  # process-only gate credential; never printed or stored
    os.environ["POC_TOKEN"], os.environ["LIVE_ENABLED"] = token, "1"
    out = {"question": QUESTION}
    try:
        with tracing_context(enabled=False):
            resp = TestClient(idx.app).post("/api/query", json={"question": QUESTION, "live": True},
                                            headers={"Authorization": "Bearer " + token})
        if dry:
            raise DryRunBlocked(f"HTTP {resp.status_code}")
        if resp.status_code != 200:
            raise RuntimeError(f"HTTP {resp.status_code}")
        result = resp.json()
    except Exception as e:  # noqa: BLE001
        if dry:
            ok = bool(dry_hits) and not stmts
            print("DRY-RUN:", "PASS" if ok else "FAIL", "| blocked boundaries:", dry_hits, "| outcome:", str(e)[:40],
                  "| DB statements:", len(stmts), "| execution path:", path)
            return 0 if ok else 1
        tb = e.__traceback__
        while tb is not None and tb.tb_next is not None:
            tb = tb.tb_next
        where = f"{Path(tb.tb_frame.f_code.co_filename).name}:{tb.tb_lineno}" if tb else "?"
        print("RUN: FAIL error_type=", type(e).__name__, "where=", where)
        print("DB statements executed:", [s["kind"] for s in stmts])
        print("execution path:", path)
        return 1
    finally:
        psycopg.Cursor.execute = orig_execute
        parser_cls.parse = real_parse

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
        "execution_path": path,
        "db_statements": stmts,
    })
    name = "b5_result_structured.json" if idx.answer_format() == "structured" else "b5_result_lcel.json"
    (SCRATCH / name).write_text(json.dumps(out, ensure_ascii=False, indent=2, default=str), encoding="utf-8")

    print("route:", result.get("route"))
    print("usage:", json.dumps({k: usage.get(k) for k in (
        "embedding_calls", "llm_calls", "http_requests", "input_tokens", "output_tokens", "reasoning_tokens",
        "finish_reason", "truncated", "empty_answer", "db_sql_searches", "chain", "citations", "execution",
        "structured", "usage_reported")}, ensure_ascii=False))
    print("execution path:", path)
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
    if "--format" in sys.argv:
        os.environ["ANSWER_FORMAT"] = sys.argv[sys.argv.index("--format") + 1]   # process only
    if mode == "preflight":
        sys.exit(0 if preflight() else 2)
    if mode == "dry-run":
        sys.exit(run(dry=True) if preflight() else 2)
    if mode == "run":
        if "--approved" not in sys.argv:
            sys.exit("RUN: HOLD (external calls require explicit approval: --approved); no call made")
        if not preflight():
            print("RUN: HOLD (preflight failed; no external call made)")
            sys.exit(2)
        sys.exit(run())
    sys.exit("unknown mode")
