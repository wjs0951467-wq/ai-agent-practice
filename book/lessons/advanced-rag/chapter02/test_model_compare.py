"""Offline tests for model_compare.py: approved-model gate, official-price cost, target limits, one capped request
on the service input.
No network (non-loopback sockets and DB connections refused), no .env loading, no model download."""
import os

os.environ["PYTHON_DOTENV_DISABLED"] = "1"   # api/crud.py calls load_dotenv() at import: keep local .env out

import io
import json
import socket
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import httpx
import psycopg

import model_compare as mc

EVIDENCE = [{"id": "X:3:0", "source": "D18.pdf", "page": 3, "content": "죔줄의 재봉상태를 확인한다.", "similarity": 0.5}]
GOOD = {"answer": "죔줄의 재봉상태를 확인합니다 [출처: X:3:0]", "sources": ["X:3:0"], "abstained": False}
_real_connect = socket.socket.connect


def _loopback_only(sock, address, *a, **k):
    host = address[0] if isinstance(address, tuple) else address
    if host not in ("127.0.0.1", "::1", "localhost"):
        raise AssertionError("real network access attempted")
    return _real_connect(sock, address, *a, **k)


def _no_db(*a, **k):
    raise AssertionError("real database connection attempted")


def chat_response(content, prompt=1488, completion=636):
    return httpx.Response(200, json={"id": "c", "object": "chat.completion", "created": 0, "model": "m",
                                     "choices": [{"index": 0, "finish_reason": "stop",
                                                  "message": {"role": "assistant", "content": content}}],
                                     "usage": {"prompt_tokens": prompt, "completion_tokens": completion,
                                               "total_tokens": prompt + completion}})


class Base(unittest.TestCase):
    def setUp(self):
        env = {"CHAT_MODEL": "gpt-6-luna", "OPENAI_API_KEY": "placeholder-key", "LANGSMITH_TRACING": "false"}
        for p in (patch.dict(os.environ, env), patch.object(socket.socket, "connect", _loopback_only),
                  patch.object(psycopg, "connect", _no_db)):
            p.start()
            self.addCleanup(p.stop)
        for k in ("RAG_DATA_MODE", "ONLINE_INGEST_MODE", "OPENAI_BASE_URL"):
            os.environ.pop(k, None)


class CostTest(Base):
    def test_official_price_and_reasoning_not_double_counted(self):
        luna = mc.request_cost("gpt-6-luna", 1488, 636)        # 636 output already includes 145 reasoning tokens
        self.assertAlmostEqual(luna["total_usd"], (1488 * 0.10 + 636 * 0.50) / 1e6)
        self.assertAlmostEqual(luna["per_100_usd"], luna["total_usd"] * 100)
        terra = mc.request_cost("gpt-6.1-terra", 1488, 636)
        self.assertAlmostEqual(terra["total_usd"], (1488 * 1.00 + 636 * 5.00) / 1e6)
        cached = mc.request_cost("gpt-6-luna", 1488, 636, cached_tokens=1024)
        self.assertAlmostEqual(cached["input_usd"], (464 * 0.10 + 1024 * 0.01) / 1e6)

    def test_missing_price_or_usage_is_hold_not_estimated(self):
        self.assertEqual(mc.request_cost("unknown-model", 10, 10)["status"], "HOLD")
        self.assertEqual(mc.request_cost("gpt-6-luna", None, 10)["status"], "HOLD")
        self.assertEqual(mc.request_cost("qwen2.5:7b", 10, 10)["status"], "HOLD")

    def test_cost_guard_refuses_above_the_approved_cap(self):
        # terra is not approved (resolve refuses it); a literal spec checks only the price arithmetic of the guard
        luna, terra = mc.resolve("api-base", None), {"target": "api-compare", "model": "gpt-6.1-terra"}
        self.assertTrue(mc.cost_guard(luna, 0.0012)[0])           # 2000*0.10 + 2000*0.50 per 1M
        self.assertTrue(mc.cost_guard(terra, 0.012)[0])           # 2000*1.00 + 2000*5.00 per 1M
        self.assertFalse(mc.cost_guard(terra, 0.0119)[0])
        self.assertFalse(mc.cost_guard(terra, None)[0])
        self.assertTrue(mc.cost_guard(mc.resolve("ollama", "qwen2.5:7b"), None)[0])

    def test_recorded_costs_use_only_split_records(self):
        r = mc.recorded_costs()
        self.assertIn("5.2-batch", r["skipped_no_split"])
        self.assertAlmostEqual(r["total_usd"], sum(x["usd"] for x in r["rows"]), places=7)
        self.assertEqual(r["price_source"]["checked"], "2026-12-13")


class TargetTest(Base):
    def test_targets_are_restricted(self):
        self.assertEqual(mc.resolve("api-base", None)["model"], "gpt-6-luna")
        for target, model in (("api-compare", None), ("api-compare", "gpt-6-luna"), ("api-compare", "not-priced"),
                              ("ollama", "llama3:70b"), ("other", "x")):
            with self.assertRaises(SystemExit):
                mc.resolve(target, model)
        self.assertEqual(mc.resolve("ollama", "qwen2.5:7b")["host"], "127.0.0.1")

    def test_evidence_inside_the_repository_is_refused(self):
        with self.assertRaises(SystemExit):
            mc.load_evidence(str(Path(mc.__file__).parent / "evidence.json"))

    def test_run_without_approval_makes_no_call(self):
        out = io.StringIO()
        with redirect_stdout(out):
            code = mc.main(["run", "--target", "api-compare", "--model", "gpt-6.1-terra", "--evidence", "x.json"])
        self.assertEqual(code, 2)
        self.assertIn("no call made", out.getvalue())


class ApprovedModelTest(Base):
    def test_approved_base_model_is_allowed_and_mismatch_is_hold(self):
        self.assertEqual(mc.APPROVED_BASE_MODEL, "gpt-6-luna")
        spec = mc.resolve("api-base", None)
        self.assertEqual((spec["model"], spec["host"]), ("gpt-6-luna", "api.openai.com"))
        with patch.dict(os.environ, {"CHAT_MODEL": "gpt-6.1-terra"}), self.assertRaises(SystemExit):
            mc.resolve("api-base", None)
        with self.assertRaises(SystemExit):
            mc.resolve("api-base", "gpt-4.1-mini")

    def test_unapproved_model_is_blocked(self):
        with patch.dict(mc.APPROVED_COMPARE_MODELS, {"gpt-6.2-sol": "test approval"}):
            for model in ("gpt-4.1-mini", "not-a-model", None):
                with self.assertRaises(SystemExit) as e:
                    mc.resolve("api-compare", model)
                self.assertIn("not in the approved", str(e.exception))
        with self.assertRaises(SystemExit):
            mc.resolve("ollama", "llama3.1:8b")

    def test_price_table_only_model_is_blocked(self):
        for model in ("gpt-6.1-terra", "gpt-6.2-sol", "gpt-6.3-astra"):
            self.assertIn(model, mc.OFFICIAL_PRICES)                  # has an official price ...
            self.assertNotIn(model, mc.APPROVED_COMPARE_MODELS)      # ... but no approval
            with self.assertRaises(SystemExit):
                mc.resolve("api-compare", model)
        self.assertIn("gpt-6.1-terra", mc.EXCLUDED_MODELS)
        self.assertIn("gpt-4.1-mini", mc.EXCLUDED_MODELS)

    def test_empty_approved_list_is_hold(self):
        self.assertEqual(mc.APPROVED_COMPARE_MODELS, {})
        with self.assertRaises(SystemExit) as e:
            mc.resolve("api-compare", "gpt-6.1-terra")
        self.assertIn("HOLD: no additional API comparison model is approved", str(e.exception))
        self.assertEqual(mc.plan()["targets"]["api-compare"], "HOLD (no approved additional API model)")
        self.assertEqual(list(mc.plan()["worst_case_per_request_usd"]), ["gpt-6-luna"])

    def test_approval_comes_only_from_the_list(self):
        with patch.dict(mc.APPROVED_COMPARE_MODELS, {"gpt-6.2-sol": "test approval"}):
            self.assertEqual(mc.resolve("api-compare", "gpt-6.2-sol")["model"], "gpt-6.2-sol")
            with self.assertRaises(SystemExit):
                mc.resolve("api-compare", "gpt-6.1-terra")                # priced, still not approved
        with patch.dict(mc.APPROVED_COMPARE_MODELS, {"approved-but-unpriced": "test approval"}):
            with self.assertRaises(SystemExit):                            # no official price: guard cannot run
                mc.resolve("api-compare", "approved-but-unpriced")

    def test_hold_makes_zero_api_calls(self):
        for argv in (["run", "--approved", "--target", "api-compare", "--model", "gpt-6.1-terra"],
                     ["run", "--approved", "--target", "api-compare", "--model", "gpt-4.1-mini"],
                     ["run", "--approved", "--target", "ollama", "--model", "llama3.1:8b"]):
            out = io.StringIO()
            with patch.object(mc, "run_target", side_effect=AssertionError("model call attempted")) as rt, \
                    patch.object(mc, "preflight", side_effect=AssertionError("env/preflight reached")) as pf, \
                    patch.object(mc, "make_model", side_effect=AssertionError("client built")) as mm, \
                    redirect_stdout(out):
                code = mc.main(argv + ["--evidence", "x.json", "--max-usd", "1"])
            self.assertEqual(code, 2)
            self.assertIn("HOLD", out.getvalue())
            self.assertIn("no call made", out.getvalue())
            self.assertEqual((rt.call_count, pf.call_count, mm.call_count), (0, 0, 0))


class RunTest(Base):
    def test_one_capped_request_on_the_service_input(self):
        import api.index as idx
        seen = []

        def handler(request):
            seen.append(request)
            return chat_response(json.dumps(GOOD, ensure_ascii=False))
        res = mc.run_target(mc.resolve("api-base", None), EVIDENCE, transport=httpx.MockTransport(handler))
        self.assertEqual((res["requests"], len(seen), res["error"]), (1, 1, None))
        body = json.loads(seen[0].content)
        (_, system_text), (_, payload) = idx.build_messages({"route": "prevention", "question": mc.QUESTION,
                                                             "evidence": EVIDENCE})
        self.assertTrue(body["messages"][0]["content"].startswith(system_text))       # service system prompt
        self.assertEqual(body["messages"][1]["content"], payload)                       # service payload, unchanged
        self.assertEqual(body.get("max_completion_tokens", body.get("max_tokens")), 2000)
        self.assertNotIn("temperature", body)
        self.assertEqual(seen[0].url.host, "api.openai.com")
        self.assertEqual(res["validation"]["schema"], "PASS")
        self.assertEqual(res["validation"]["source_ids"], "PASS")
        self.assertEqual(res["cost"]["status"], "COMPUTED")
        self.assertIn("coverage", res["score"])

    def test_second_request_and_other_hosts_are_blocked(self):
        counts = {"requests": 0}
        client = mc.capped_client("api.openai.com", 5, counts,
                                  transport=httpx.MockTransport(lambda r: httpx.Response(200)))
        client.get("https://api.openai.com/v1/x")
        with self.assertRaises(RuntimeError):
            client.get("https://api.openai.com/v1/x")
        other = mc.capped_client("api.openai.com", 5, {"requests": 0},
                                 transport=httpx.MockTransport(lambda r: httpx.Response(200)))
        with self.assertRaises(RuntimeError):
            other.get("https://example.com/")

    def test_bad_model_output_is_recorded_not_retried(self):
        seen = []

        def handler(request):
            seen.append(request)
            return chat_response("JSON 아님")
        res = mc.run_target(mc.resolve("api-base", None), EVIDENCE, transport=httpx.MockTransport(handler))
        self.assertEqual(len(seen), 1)
        self.assertEqual(res["validation"]["schema"], "FAIL")
        self.assertTrue(res["abstained"])

    def test_ollama_uses_loopback_and_reports_local_metrics(self):
        def local(request):
            if request.url.path == "/api/generate":
                return httpx.Response(200, json={"load_duration": 2_500_000_000, "done": True})
            return httpx.Response(200, json={"models": [{"name": "qwen2.5:7b", "size": 6_000_000_000,
                                                         "size_vram": 5_500_000_000, "context_length": 8192}]})
        seen = []

        def chat(request):
            seen.append(request)
            return chat_response(json.dumps(GOOD, ensure_ascii=False), 1700, 500)
        with patch.object(mc, "gpu_used_mib", side_effect=[100, 5800]), patch.object(mc, "ollama_ram_mib", return_value=900):
            res = mc.run_target(mc.resolve("ollama", "qwen2.5:7b"), EVIDENCE, transport=httpx.MockTransport(chat),
                                local_transport=httpx.MockTransport(local))
        self.assertEqual(seen[0].url.host, "127.0.0.1")
        self.assertEqual(res["local"]["load_ms"], 2500.0)
        self.assertIsInstance(res["local"]["load_request_ms"], float)
        self.assertEqual((res["local"]["gpu_used_before_mib"], res["local"]["gpu_used_after_mib"]), (100, 5800))
        self.assertEqual(res["cost"]["status"], "NO_API_CHARGE")
        self.assertIn("output_tokens_per_s_end_to_end", res)

    def test_missing_load_duration_is_none_not_zero(self):
        def local(request):
            if request.url.path == "/api/generate":
                return httpx.Response(200, json={"done": True})
            return httpx.Response(200, json={"models": []})
        info = mc.ollama_load("qwen2.5:7b", httpx.MockTransport(local))
        self.assertIsNone(info["load_ms"])
        self.assertGreaterEqual(info["load_request_ms"], 0)


if __name__ == "__main__":
    unittest.main()
