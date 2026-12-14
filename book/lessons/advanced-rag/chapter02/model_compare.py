"""Chapter 02 optional: compare an API model, a second API model and a local Ollama model on the SAME input,
and price API usage with OFFICIAL unit prices only.

  python model_compare.py plan                       conditions, targets, official prices, worst-case cost (0 calls)
  python model_compare.py cost                       recorded gpt-6-luna usage priced with the official table (0 calls)
  python model_compare.py preflight --target T [--model M] --evidence F     offline checks (0 model calls)
  python model_compare.py run --approved --target T [--model M] --evidence F [--max-usd X]
                                                     exactly ONE model request; no retry, no fallback. API targets
                                                     need --max-usd: refused if the worst case exceeds it
Targets (only APPROVED models run; an official price never makes a model callable)
  api-base     CHAT_MODEL == APPROVED_BASE_MODEL (gpt-6-luna)        host api.openai.com only
  api-compare  --model <id in APPROVED_COMPARE_MODELS>              host api.openai.com only
               the list is EMPTY: no additional model is confirmed for the course account -> HOLD
  ollama       --model <id in APPROVED_LOCAL_MODELS (qwen2.5:7b)>   127.0.0.1:11434 only (no download/install)
No auto-selection, no fallback to another model.

Same for every target: question, stored B5 evidence (no DB, no embedding), service system prompt and payload
(api.index.build_messages), structured chain + PydanticOutputParser + source contract
(api.structured_rag.generate_structured_answer, prompt_json strategy), max_tokens 2000, temperature not set,
max_retries 0, evaluator prompt_eval.score. Results (they contain model text) go outside the repository.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT = HERE.parents[3] / "practice" / "advanced-rag" / "instructor-starter-kit"
for p in (str(KIT), str(HERE)):
    if p not in sys.path:
        sys.path.insert(0, p)

QUESTION = "안전대 착용 전 점검사항은 무엇인가요?"
ROUTE = "prevention"
MAX_TOKENS = 2000
API_HOST = "api.openai.com"
OLLAMA_BASE = "http://127.0.0.1:11434"

# Official prices, USD per 1M tokens, Standard tier, short context (<= 272K input tokens).
PRICE_SOURCE = {"url": "https://developers.openai.com/api/docs/pricing", "checked": "2026-12-13",
                "reasoning": "reasoning tokens are billed as output tokens and are already inside output_tokens "
                             "(developers.openai.com/api/docs/guides/reasoning); they are not added again",
                "cached": "cached input billed at the cached rate; usage records without a cached count are priced "
                          "as uncached input (upper bound)"}
OFFICIAL_PRICES = {
    "gpt-6-luna": {"input": 0.10, "cached_input": 0.01, "output": 0.50},
    "gpt-6.1-terra": {"input": 1.00, "cached_input": 0.05, "output": 5.00},
    "gpt-6.2-sol": {"input": 2.00, "cached_input": 0.10, "output": 10.00},
    "gpt-6.3-astra": {"input": 8.00, "cached_input": 0.40, "output": 40.00},
}
# ---------------- approved models (the ONLY gate for calls) ----------------
# Base API model used by the course practice and the account (validation 1, BASELINE.md "gpt-6-luna로 변경 후 LIVE 성공").
APPROVED_BASE_MODEL = "gpt-6-luna"
# Additional API comparison models: model -> approval source (lecture or explicit user approval). Empty = HOLD.
APPROVED_COMPARE_MODELS: dict[str, str] = {}
# Local models already installed and verified (validation 14).
APPROVED_LOCAL_MODELS = {
    "qwen2.5:7b": {"download": "4.7GB", "context": "32K", "korean": "Korean named in library readme",
                   "source": "https://ollama.com/library/qwen2.5"},
}
LOCAL_CANDIDATES = APPROVED_LOCAL_MODELS
# History only (why they are not approved). The gate is the approved lists above, not this table.
EXCLUDED_MODELS = {
    "gpt-6.1-terra": "selection error: not a course/account model; 403 permission error recorded (validation 15)",
    "gpt-4.1-mini": "account permission error: not in the account model list (BASELINE.md)",
}
# Documented capabilities (official model pages / Ollama library page, read 2026-12-13). Not measured here.
CAPABILITIES = {
    "gpt-6-luna": {"structured_outputs": "listed", "tool_calling": "listed; Chat Completions only with "
                   "reasoning_effort none (model page). LIVE request/ToolMessage verified (validation 6)"},
    "qwen2.5:7b": {"structured_outputs": "Ollama `format` JSON schema (docs); this test uses prompt JSON",
                   "tool_calling": "'tools' badge on library page. Not measured"},
}


# ---------------- cost (official prices only) ----------------
def request_cost(model: str, input_tokens: int | None, output_tokens: int | None, cached_tokens: int = 0) -> dict:
    price = OFFICIAL_PRICES.get(model)
    if price is None:
        return {"status": "HOLD", "reason": "no official price recorded for this model"}
    if input_tokens is None or output_tokens is None:
        return {"status": "HOLD", "reason": "token usage not recorded"}
    cached = min(cached_tokens or 0, input_tokens)
    c_in = ((input_tokens - cached) * price["input"] + cached * price["cached_input"]) / 1e6
    c_out = output_tokens * price["output"] / 1e6        # reasoning tokens are inside output_tokens
    return {"status": "COMPUTED", "input_usd": c_in, "output_usd": c_out, "total_usd": c_in + c_out,
            "per_100_usd": (c_in + c_out) * 100}


def worst_case(model: str, input_tokens: int, max_tokens: int = MAX_TOKENS) -> dict:
    return request_cost(model, input_tokens, max_tokens)


# Input bound for the pre-call cost check: this exact input measured 1,488 tokens on gpt-6-luna (validation 12.1).
# Output is capped by max_tokens, which includes reasoning tokens (OpenAI reasoning guide).
INPUT_TOKEN_BOUND = 2000


def cost_guard(spec: dict, max_usd: float | None) -> tuple[bool, str]:
    if spec["target"] == "ollama":
        return True, "local model: no API charge"
    if max_usd is None:
        return False, "--max-usd is required for an API target"
    w = worst_case(spec["model"], INPUT_TOKEN_BOUND)
    if w["status"] != "COMPUTED":
        return False, "no official price"
    worst = round(w["total_usd"], 9)
    return worst <= max_usd + 1e-12, f"worst case {worst:.6f} USD (input<={INPUT_TOKEN_BOUND}, output<={MAX_TOKENS})"


def recorded_costs() -> dict:
    from usage_report import MODEL, RECORDS
    rows, skipped = [], []
    for r in RECORDS:
        c = request_cost(MODEL, r["input"], r["output"])
        if c["status"] != "COMPUTED":
            skipped.append(r["id"])
            continue
        rows.append({"id": r["id"], "calls": r["calls"], "input": r["input"], "output": r["output"],
                     "usd": round(c["total_usd"], 7)})
    return {"model": MODEL, "price_source": PRICE_SOURCE, "rows": rows, "skipped_no_split": skipped,
            "total_usd": round(sum(x["usd"] for x in rows), 7)}


# ---------------- shared input ----------------
def load_evidence(path: str) -> list[dict]:
    p = Path(path).resolve()
    if KIT.parents[2] in p.parents:
        raise SystemExit("HOLD: evidence must stay outside the repository")
    ev = json.loads(p.read_text(encoding="utf-8"))
    if not (isinstance(ev, list) and ev and all({"id", "source", "page", "content"} <= set(e) for e in ev)):
        raise SystemExit("HOLD: evidence file invalid")
    return ev


def build_input(evidence: list[dict]) -> tuple[str, str]:
    """The service's own builder: same system text and payload as POST /api/query (legacy data mode)."""
    import api.index as idx
    if idx.data_mode() != "legacy":
        raise SystemExit("HOLD: data mode is not legacy; input would differ from the recorded runs")
    (_, system_text), (_, payload_json) = idx.build_messages({"route": ROUTE, "question": QUESTION, "evidence": evidence})
    return system_text, payload_json


# ---------------- targets ----------------
def resolve(target: str, model: str | None) -> dict:
    """Return a run spec only for an APPROVED model; anything else is HOLD (SystemExit). No fallback."""
    base_model = (os.environ.get("CHAT_MODEL") or "").strip()
    if target == "api-base":
        if base_model != APPROVED_BASE_MODEL:
            raise SystemExit(f"HOLD: CHAT_MODEL is not the approved base model {APPROVED_BASE_MODEL}")
        if model and model != base_model:
            raise SystemExit("HOLD: api-base runs only the approved base model")
        return {"target": target, "model": base_model, "host": API_HOST, "timeout": 20}
    if target == "api-compare":
        if not APPROVED_COMPARE_MODELS:
            raise SystemExit("HOLD: no additional API comparison model is approved for the course account")
        if not model or model not in APPROVED_COMPARE_MODELS:
            raise SystemExit("HOLD: model is not in the approved comparison list (an official price is not approval)")
        if model == APPROVED_BASE_MODEL:
            raise SystemExit("HOLD: comparison model must differ from the base model")
        if model not in OFFICIAL_PRICES:
            raise SystemExit("HOLD: approved comparison model has no official price; the cost guard cannot run")
        return {"target": target, "model": model, "host": API_HOST, "timeout": 20}
    if target == "ollama":
        if model not in APPROVED_LOCAL_MODELS:
            raise SystemExit("HOLD: local model is not in the approved local list")
        return {"target": target, "model": model, "host": "127.0.0.1", "timeout": 60}
    raise SystemExit("HOLD: unknown target")


def capped_client(host: str, timeout: float, counts: dict, transport=None):
    import httpx

    def hook(request):
        counts["requests"] += 1
        if counts["requests"] > 1:
            raise RuntimeError("CAP: second model request blocked")
        if request.url.host != host:
            raise RuntimeError("CAP: unexpected host")
    return httpx.Client(timeout=httpx.Timeout(timeout), event_hooks={"request": [hook]},
                        transport=transport or httpx.HTTPTransport(retries=0))


def make_model(spec: dict, client):
    from langchain_openai import ChatOpenAI
    if spec["target"] == "ollama":
        from local_model_check import local_chat_model
        # existing adapter as is (timeout 60 s, no retry). The model is loaded beforehand by ollama_load().
        return local_chat_model(spec["model"], OLLAMA_BASE + "/v1", http_client=client, max_tokens=MAX_TOKENS)
    base = (os.environ.get("OPENAI_BASE_URL") or "").strip()
    if base and base.rstrip("/") != "https://api.openai.com/v1":
        raise SystemExit("HOLD: unapproved OPENAI_BASE_URL")
    return ChatOpenAI(model=spec["model"], timeout=spec["timeout"], max_retries=0, max_tokens=MAX_TOKENS,
                      http_client=client)


# ---------------- local resource probes (loopback / local commands only) ----------------
def gpu_used_mib() -> int | None:
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=10).stdout.strip().splitlines()
        return int(out[0]) if out else None
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def ollama_ram_mib() -> int | None:
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command",
                              # the model runs in llama-server.exe (Ollama 0.40 runner), not in ollama.exe
                              "(Get-Process -Name 'ollama*','llama-server*' -ErrorAction SilentlyContinue | "
                              "Measure-Object WorkingSet64 -Sum).Sum"], capture_output=True, text=True, timeout=20)
        return round(int(out.stdout.strip() or 0) / 1024 ** 2)
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def ollama_load(model: str, transport=None) -> dict:
    """Loads the model with an empty generate request (local, no tokens) and returns Ollama's load time."""
    import httpx
    with httpx.Client(timeout=300, transport=transport) as c:
        t0 = time.perf_counter()
        r = c.post(OLLAMA_BASE + "/api/generate", json={"model": model, "keep_alive": "10m"})
        r.raise_for_status()
        wall = round((time.perf_counter() - t0) * 1000, 1)
        body = r.json()
        ps = c.get(OLLAMA_BASE + "/api/ps").json()
    loaded = next((m for m in ps.get("models", []) if m.get("name") == model or m.get("model") == model), {})
    # Ollama 0.40.22 returned no load_duration for this request: report None (not 0) and keep the wall time
    reported = body.get("load_duration")
    return {"load_ms": round(reported / 1e6, 1) if reported else None, "load_request_ms": wall,
            "size_bytes": loaded.get("size"),
            "size_vram_bytes": loaded.get("size_vram"), "context_length": loaded.get("context_length")}


# ---------------- one comparison run ----------------
def run_target(spec: dict, evidence: list[dict], transport=None, local_transport=None) -> dict:
    from api.structured_rag import generate_structured_answer
    from prompt_eval import EVAL_SET, score

    system_text, payload_json = build_input(evidence)
    counts = {"requests": 0}
    local = {}
    if spec["target"] == "ollama":
        local["gpu_used_before_mib"] = gpu_used_mib()
        local.update(ollama_load(spec["model"], local_transport))
    model = make_model(spec, capped_client(spec["host"], spec["timeout"], counts, transport))
    t0 = time.perf_counter()
    error = None
    try:
        res = generate_structured_answer(system_text, payload_json, evidence, model)
    except Exception as exc:  # noqa: BLE001 - recorded, never retried, no fallback
        res, error = None, type(exc).__name__
    ms = round((time.perf_counter() - t0) * 1000, 1)
    if spec["target"] == "ollama":
        local["gpu_used_after_mib"] = gpu_used_mib()
        local["ollama_process_ram_mib"] = ollama_ram_mib()
    out = {"target": spec["target"], "model": spec["model"], "requests": counts["requests"], "latency_ms": ms,
           "error": error, "settings": {"max_tokens": MAX_TOKENS, "temperature": "not set (model default)",
                                        "max_retries": 0, "timeout_s": spec["timeout"], "strategy": "prompt_json"},
           "local": local or None, "capabilities": CAPABILITIES.get(spec["model"])}
    if res is None:
        return out
    usage = res["usage"]
    out.update({"answer": res["answer"], "abstained": res["abstained"], "validation": res["validation"],
                "usage": usage, "score": score(EVAL_SET[0], res["answer"], evidence, usage, ms)})
    if usage.get("output_tokens"):     # whole request incl. prompt processing (model already loaded for Ollama)
        out["output_tokens_per_s_end_to_end"] = round(usage["output_tokens"] / (ms / 1000), 2)
    if spec["target"] != "ollama":
        out["cost"] = request_cost(spec["model"], usage.get("input_tokens"), usage.get("output_tokens"))
    else:
        out["cost"] = {"status": "NO_API_CHARGE", "note": "local power and hardware are used"}
    return out


# ---------------- CLI ----------------
def plan() -> dict:
    return {"question": QUESTION, "route": ROUTE, "max_tokens": MAX_TOKENS, "price_source": PRICE_SOURCE,
            "targets": {"api-base": APPROVED_BASE_MODEL,
                        "api-compare": sorted(APPROVED_COMPARE_MODELS) or "HOLD (no approved additional API model)",
                        "ollama": sorted(APPROVED_LOCAL_MODELS)},
            "worst_case_per_request_usd": {m: round(worst_case(m, 2000)["total_usd"], 6)
                                           for m in [APPROVED_BASE_MODEL, *sorted(APPROVED_COMPARE_MODELS)]
                                           if m in OFFICIAL_PRICES},
            "excluded_models": EXCLUDED_MODELS,
            "local_candidates": APPROVED_LOCAL_MODELS, "capabilities": CAPABILITIES, "model_calls": 0}


def preflight(target: str, model: str | None, evidence_path: str | None) -> bool:
    from local_model_check import _port_open
    from prompt_eval import load_env_for_live
    import api.index  # noqa: F401 - FIRST: api/crud.py runs load_dotenv() at import and would re-add removed keys
    load_env_for_live()                     # then: LangSmith off and its keys removed from this process
    rows = []
    try:
        spec = resolve(target, model)
        rows.append((f"target {spec['target']} model {spec['model']}", True))
    except SystemExit as e:
        rows.append((str(e), False))
        spec = None
    try:
        ev = load_evidence(evidence_path or "")
        build_input(ev)
        rows.append((f"evidence outside repo, {len(ev)} rows, service input builder (legacy)", True))
    except (SystemExit, OSError, ValueError) as e:
        rows.append((f"evidence: {e}", False))
    if spec and spec["target"] == "ollama":
        rows.append(("ollama listening on 127.0.0.1:11434", _port_open("127.0.0.1", 11434)))
    else:
        rows.append(("OPENAI_API_KEY set (hidden)", bool((os.environ.get("OPENAI_API_KEY") or "").strip())))
    rows.append(("LangSmith off, key removed", not os.environ.get("LANGSMITH_API_KEY")))
    rows.append(("not on Vercel", not (os.environ.get("VERCEL") or os.environ.get("VERCEL_ENV"))))
    print("MODEL COMPARE PREFLIGHT (model calls=0)")
    for name, ok in rows:
        print(f"  {name:<70} {'PASS' if ok else 'HOLD'}")
    passed = all(ok for _, ok in rows)
    print("PREFLIGHT", "PASS" if passed else "HOLD")
    return passed


def _arg(argv, name):
    return argv[argv.index(name) + 1] if name in argv else None


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")      # Korean text on a Windows console code page
    mode = argv[0] if argv else "plan"
    if mode == "plan":
        print(json.dumps(plan(), ensure_ascii=False, indent=2))
        return 0
    if mode == "cost":
        print(json.dumps(recorded_costs(), ensure_ascii=False, indent=2))
        print("mode=OFFLINE model_api_calls=0")
        return 0
    target, model, ev = _arg(argv, "--target"), _arg(argv, "--model"), _arg(argv, "--evidence")
    if mode == "preflight":
        return 0 if preflight(target, model, ev) else 2
    if mode == "run":
        if "--approved" not in argv:
            print("RUN: HOLD (needs --approved); no call made")
            return 2
        if target != "api-base":            # api-base needs CHAT_MODEL from .env: gated in preflight/resolve
            try:                            # approved-list gate first: no env load, no import, no call
                resolve(target, model)
            except SystemExit as e:
                print(f"RUN: {e}; no call made")
                return 2
        if not preflight(target, model, ev):
            print("RUN: HOLD (preflight failed); no call made")
            return 2
        spec = resolve(target, model)
        max_usd = float(_arg(argv, "--max-usd")) if "--max-usd" in argv else None
        ok, why = cost_guard(spec, max_usd)
        print("COST GUARD", "PASS" if ok else "HOLD", "|", why, "| approved cap", max_usd)
        if not ok:
            print("RUN: HOLD (cost guard); no call made")
            return 2
        out = run_target(spec, load_evidence(ev))
        dest = Path(os.environ.get("EVAL_OUT") or Path(ev).parent)
        name = f"model_compare_{target}_{out['model'].replace(':', '_')}.json"
        (dest / name).write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps({k: out.get(k) for k in ("target", "model", "requests", "latency_ms", "error", "validation",
                                                  "usage", "output_tokens_per_s_end_to_end", "cost", "local")},
                         ensure_ascii=False, indent=2))
        if out.get("score"):
            s = out["score"]
            print("coverage", s["coverage"]["ratio"], "missing", [m["key"] for m in s["coverage"]["missing"]],
                  "source", s["source_accuracy"], "wrong_facts", s["wrong_fact_flags"])
        print("result file:", dest / name)
        return 0
    print("unknown mode")
    return 2


if __name__ == "__main__":
    sys.exit(main())
