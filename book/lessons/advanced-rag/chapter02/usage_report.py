"""Chapter 02 Advanced 6-1 / 6-4: derived metrics and cost from ALREADY RECORDED measurements (0 API calls).

Every number below is copied from validation.md (section noted per record). Nothing is re-measured or estimated.
Missing values stay None and are reported as NOT_RECORDED.

  python usage_report.py                                   tokens and derived timing; cost = NOT_COMPUTED
  python usage_report.py --price-in X --price-out Y        cost with an approved price (USD per 1M tokens)
"""
from __future__ import annotations

import argparse
import json
import statistics

MODEL = "gpt-6-luna"

# kind: what was measured; calls: model requests that succeeded and reported usage; tokens as recorded.
RECORDS = [
    {"id": "5.1-invoke", "section": "5.1", "date": "2026-12-11", "calls": 1, "input": 54, "output": 15, "total": 69},
    {"id": "5.2-invoke", "section": "5.2", "date": "2026-12-11", "calls": 6, "input": None, "output": None, "total": 564},
    {"id": "5.2-batch", "section": "5.2", "date": "2026-12-11", "calls": 6, "input": None, "output": None, "total": 558},
    {"id": "5.2-async-before", "section": "5.2", "date": "2026-12-11", "calls": 3, "input": None, "output": None, "total": 278,
     "attempted": 6},
    {"id": "5.3-async-after", "section": "5.3", "date": "2026-12-11", "calls": 6, "input": 312, "output": 239, "total": 551},
    {"id": "5.5-stream-usage", "section": "5.5", "date": "2026-12-11", "calls": 1, "input": 52, "output": 38, "total": 90},
    {"id": "5.6-stream-structured", "section": "5.6", "date": "2026-12-11", "calls": 1, "input": 103, "output": 70, "total": 173},
    {"id": "6-tool-request", "section": "6", "date": "2026-12-11", "calls": 1, "input": 116, "output": 27, "total": 143},
    {"id": "6-tool-message", "section": "6", "date": "2026-12-11", "calls": 1, "input": 131, "output": 36, "total": 167},
    {"id": "B2-structured", "section": "10.2 (user-provided)", "date": "user-provided", "calls": 1, "input": 135,
     "output": 79, "total": 214},
    {"id": "B5-before-lcel", "section": "10.5", "date": "2026-12-11", "calls": 1, "input": 1369, "output": 455, "total": 1824},
    {"id": "B5-after-lcel", "section": "10.9", "date": "2026-12-13", "calls": 1, "input": 1369, "output": 577, "total": 1946},
    {"id": "B5-structured", "section": "12.1", "date": "2026-12-13", "calls": 1, "input": 1488, "output": 636, "total": 2124},
    {"id": "prompt-V1", "section": "12.2", "date": "2026-12-13", "calls": 1, "input": 1369, "output": 444, "total": 1813},
    {"id": "prompt-V2", "section": "12.2", "date": "2026-12-13", "calls": 1, "input": 1512, "output": 753, "total": 2265},
]
SECTION9_SESSION_TOTAL = 2702      # validation.md 9: "확인 가능한 Usage 합계" for the 2026-12-11 Advanced session
SECTION9_ATTEMPTS = 39

# Timing as recorded (ms). Invoke/Batch/Async min/max per round were not recorded.
MODES = {
    "invoke": {"median_ms": 2568.880, "throughput_rps": 0.779, "ok": 6, "attempted": 6, "per_round": 2},
    "batch": {"median_ms": 1414.102, "throughput_rps": 1.414, "ok": 6, "attempted": 6, "per_round": 2},
    "async_before": {"median_ms": 1380.247, "throughput_rps": 0.725, "ok": 3, "attempted": 6, "per_round": 2},
    "async_after": {"median_ms": 1307.826, "throughput_rps": 1.529, "ok": 6, "attempted": 6, "per_round": 2},
}
STREAM_RUNS = [{"first_ms": 855.549, "total_ms": 987.878, "chunks": 16},
               {"first_ms": 978.994, "total_ms": 1081.104, "chunks": 16},
               {"first_ms": 1042.262, "total_ms": 1151.764, "chunks": 16}]
STREAM_STRUCTURED = {"first_chunk_ms": 2650.191, "first_text_ms": 2651.066, "total_ms": 2789.793, "chunks": 26}


def derived() -> dict:
    modes = {}
    for name, m in MODES.items():
        rec = next((r for r in RECORDS if r["id"] in (f"5.2-{name.replace('_before', '-before')}",
                                                       "5.3-async-after" if name == "async_after" else "")), None)
        tokens = rec["total"] if rec else None
        modes[name] = {**m, "error_rate": round(1 - m["ok"] / m["attempted"], 3),
                       "tokens_per_success": round(tokens / m["ok"], 1) if tokens else None,
                       "min_ms": None, "max_ms": None, "warmup": "1 request per mode (5.2)", "repeats": 3}
    firsts = [r["first_ms"] for r in STREAM_RUNS]
    totals = [r["total_ms"] for r in STREAM_RUNS]
    stream = {"first_chunk": {"median": statistics.median(firsts), "min": min(firsts), "max": max(firsts)},
              "total": {"median": statistics.median(totals), "min": min(totals), "max": max(totals)},
              "after_first_chunk_median": round(statistics.median(t - f for f, t in zip(firsts, totals)), 3),
              "first_text": "NOT_RECORDED for 5.4 (recorded only in 5.6)",
              "structured": {**STREAM_STRUCTURED,
                             "first_text_minus_first_chunk_ms": round(STREAM_STRUCTURED["first_text_ms"]
                                                                       - STREAM_STRUCTURED["first_chunk_ms"], 3)}}
    return {"modes": modes, "stream": stream}


def token_summary(records=RECORDS) -> dict:
    session = [r for r in records if r["date"] == "2026-12-11" and r["section"].startswith(("5", "6"))]
    known_io = [r for r in records if r["input"] is not None and r["output"] is not None]
    return {
        "records": len(records),
        "successful_calls_with_usage": sum(r["calls"] for r in records),
        "total_tokens_recorded": sum(r["total"] for r in records),
        "advanced_session_sum_of_sections_5_6": sum(r["total"] for r in session),
        "advanced_session_total_in_section_9": SECTION9_SESSION_TOTAL,
        "advanced_session_unexplained_difference": SECTION9_SESSION_TOTAL - sum(r["total"] for r in session),
        "records_with_input_output_split": len(known_io),
        "input_tokens_known": sum(r["input"] for r in known_io),
        "output_tokens_known": sum(r["output"] for r in known_io),
    }


def cost(records, price_in: float | None, price_out: float | None) -> dict:
    """USD with an approved per-1M-token price. Records without an input/output split are left out (not guessed)."""
    if price_in is None or price_out is None:
        return {"status": "NOT_COMPUTED", "reason": "approved unit price for this model not confirmed"}
    rows, skipped = [], []
    for r in records:
        if r["input"] is None or r["output"] is None:
            skipped.append(r["id"])
            continue
        c_in, c_out = r["input"] / 1e6 * price_in, r["output"] / 1e6 * price_out
        rows.append({"id": r["id"], "input_cost": c_in, "output_cost": c_out, "cost": c_in + c_out, "calls": r["calls"]})
    total = sum(x["cost"] for x in rows)
    calls = sum(x["calls"] for x in rows)
    return {"status": "COMPUTED", "rows": rows, "skipped_no_split": skipped,
            "input_cost": sum(x["input_cost"] for x in rows), "output_cost": sum(x["output_cost"] for x in rows),
            "total_cost": total, "per_request": total / calls if calls else None,
            "per_successful_answer": total / calls if calls else None}


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--price-in", type=float)
    p.add_argument("--price-out", type=float)
    a = p.parse_args(argv)
    print(json.dumps({"model": MODEL, "tokens": token_summary(), "derived": derived(),
                      "cost": cost(RECORDS, a.price_in, a.price_out)}, ensure_ascii=False, indent=2))
    print("mode=OFFLINE model_api_calls=0")


if __name__ == "__main__":
    main()
