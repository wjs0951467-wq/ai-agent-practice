"""Offline tests for execution_policy.py (6-7) and local_model_check.py (6-6). No remote call, no download."""
import json
import socket
import unittest
from unittest.mock import patch

import httpx
from langchain_core.runnables import RunnableLambda

import execution_policy as ep
import local_model_check as lm
from api.structured_rag import answer_sequential, generate_structured_answer

GOOD = {"answer": "안전대 실제 수량은 8개 [출처: FALL-01]", "sources": ["FALL-01"], "abstained": False}


def chat_response(content):
    return httpx.Response(200, json={"id": "c", "object": "chat.completion", "created": 0, "model": "local",
                                     "choices": [{"index": 0, "finish_reason": "stop",
                                                  "message": {"role": "assistant", "content": content}}],
                                     "usage": {"prompt_tokens": 30, "completion_tokens": 12, "total_tokens": 42}})


class PolicyTest(unittest.TestCase):
    def test_values_come_from_code(self):
        o, l = ep.online_settings(), ep.local_settings()
        self.assertEqual(o["timeouts_s"], {"LIVE_TIMEOUT_EMBED_S": 15, "LIVE_TIMEOUT_DB_S": 15, "LIVE_TIMEOUT_CHAT_S": 20})
        self.assertEqual(o["max_retries"], [0])
        self.assertEqual((o["chat_max_tokens_default"], o["chat_max_tokens_range"]), (800, (1, 4000)))
        self.assertEqual(o["function_max_duration_s"], 120)
        self.assertFalse(o["query_streaming"])
        self.assertEqual((l["max_concurrency"], l["max_retries"]), ([2], [0]))
        table = ep.table()
        self.assertEqual(table.count("\n"), 10)   # header + rule + 9 policy rows
        for item in ("실행 방식", "동시성 상한", "제한 시간", "호출 한도", "오류 처리", "재시도 정책", "Streaming",
                     "토큰·비용 관리", "응답 계약"):
            self.assertIn(f"| {item} |", table)

    def test_cli_batch_and_api_path_share_the_answer_contract(self):
        evidence = [{"id": "FALL-01", "source": "s", "page": 1, "content": "8개"}]
        model = RunnableLambda(lambda pv: json.dumps(GOOD, ensure_ascii=False))
        payload = json.dumps({"role": "prevention", "question": "q", "evidence": evidence}, ensure_ascii=False)
        cli = RunnableLambda(lambda p: generate_structured_answer("SYS", p, evidence, model)).batch(
            [payload, payload], config={"max_concurrency": 2})
        api = answer_sequential("q", live=True, retrieve=lambda q: evidence, model=model, route=lambda q: "prevention",
                                build_payload=lambda q, r, ev: ("SYS", payload))
        for r in cli:
            self.assertEqual((r["answer"], r["cited_ids"], r["abstained"], r["validation"]),
                             (api["answer"], api["cited_ids"], api["abstained"], api["validation"]))


class LocalModelTest(unittest.TestCase):
    def test_remote_base_url_is_refused(self):
        for url in ("https://api.openai.com/v1", "http://10.0.0.5:11434/v1", "ftp://127.0.0.1/v1"):
            with self.assertRaises(ValueError):
                lm.check_base_url(url)
        self.assertEqual(lm.check_base_url("http://127.0.0.1:11434/v1"), "http://127.0.0.1:11434/v1")

    def test_preflight_touches_loopback_only(self):
        real = socket.socket.connect_ex

        def only_loopback(sock, addr):
            if addr[0] not in ("127.0.0.1", "::1"):
                raise AssertionError("remote")
            return real(sock, addr)
        with patch.object(socket.socket, "connect_ex", only_loopback):
            p = lm.preflight()
        self.assertEqual(p["network_calls"], 0)
        self.assertIn("ollama_on_path", p)

    def test_local_adapter_keeps_the_same_contract(self):
        seen = []

        def handler(request):
            seen.append(request.url)
            return chat_response(json.dumps(GOOD, ensure_ascii=False))
        model = lm.local_chat_model("local-test", http_client=httpx.Client(transport=httpx.MockTransport(handler)))
        res = generate_structured_answer("SYS", "{}", lm.SYNTHETIC_EVIDENCE, model)
        self.assertEqual(seen[0].host, "127.0.0.1")
        self.assertEqual((res["answer"], res["cited_ids"]), (GOOD["answer"], ["FALL-01"]))
        self.assertEqual((res["usage"]["input_tokens"], res["usage"]["output_tokens"]), (30, 12))

    def test_bad_local_output_is_held_not_repaired(self):
        model = lm.local_chat_model("local-test", http_client=httpx.Client(
            transport=httpx.MockTransport(lambda r: chat_response("8개요"))))
        res = generate_structured_answer("SYS", "{}", lm.SYNTHETIC_EVIDENCE, model)
        self.assertEqual(res["validation"]["error"], "INVALID_JSON")


if __name__ == "__main__":
    unittest.main()
