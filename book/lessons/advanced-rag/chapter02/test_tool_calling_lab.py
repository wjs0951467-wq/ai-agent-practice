"""Offline tests for tool_calling_lab.py (6-5). Fake chat model; no API, DB or external service."""
import json
import unittest

from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

import tool_calling_lab as tl


def run(calls, policy=None):
    return tl.handle_tool_calls(AIMessage(content="", tool_calls=calls), policy)


class ToolCallingTest(unittest.TestCase):
    def test_valid_call_runs_and_returns_tool_message(self):
        o = run(tl.CASES["valid"])
        self.assertEqual(o.executed, 1)
        m = o.messages[0]
        self.assertIsInstance(m, ToolMessage)
        self.assertEqual((m.tool_call_id, m.status), ("call_1", "success"))
        self.assertEqual(json.loads(m.content)["result"], {"item": "안전대", "required": 8, "actual": 8, "enough": True})

    def test_refusals_do_not_execute(self):
        expected = {"unknown_tool": "UNKNOWN_TOOL", "not_allowed_write": "TOOL_NOT_ALLOWED",
                    "missing_argument": "MISSING_ARGUMENT", "wrong_type": "WRONG_ARGUMENT_TYPE",
                    "out_of_range": "ARGUMENT_OUT_OF_RANGE"}
        for case, code in expected.items():
            with self.subTest(case=case):
                o = run(tl.CASES[case])
                self.assertEqual(o.executed, 0)
                self.assertEqual([e["code"] for e in o.errors], [code])
                self.assertEqual(o.messages[0].status, "error")

    def test_write_tool_needs_explicit_grant_even_when_allowed(self):
        policy = tl.Policy(allowed=frozenset({"check_safety_equipment", "update_stock"}))
        o = run(tl.CASES["not_allowed_write"], policy)
        self.assertEqual([e["code"] for e in o.errors], ["PERMISSION_DENIED"])
        self.assertEqual(o.executed, 0)

    def test_tool_failure_is_returned_not_raised(self):
        o = run(tl.CASES["tool_failure"])
        self.assertEqual(o.errors, [{"tool_call_id": "call_1", "code": "TOOL_FAILED", "error_type": "LookupError"}])
        self.assertEqual(json.loads(o.messages[0].content), {"error": "TOOL_FAILED"})

    def test_call_limit(self):
        o = run(tl.CASES["call_limit"])
        self.assertEqual(o.executed, 2)
        self.assertEqual([e["code"] for e in o.errors], ["CALL_LIMIT_EXCEEDED"])
        self.assertEqual([m.tool_call_id for m in o.messages], ["c0", "c1", "c2"])

    def test_request_and_execution_are_separate_steps_with_a_fake_model(self):
        model = GenericFakeChatModel(messages=iter([
            AIMessage(content="", tool_calls=tl.CASES["valid"]),
            AIMessage(content="안전대 실제 수량은 8개입니다."),
        ]))
        first = model.invoke([HumanMessage(content="안전대 8개 필요. 재고 확인")])
        self.assertEqual(first.tool_calls[0]["name"], "check_safety_equipment")   # request only, nothing ran yet
        o = tl.handle_tool_calls(first)
        final = model.invoke([HumanMessage(content="안전대 8개 필요. 재고 확인"), first, *o.messages])
        self.assertEqual(final.content, "안전대 실제 수량은 8개입니다.")
        self.assertEqual(o.executed, 1)

    def test_fixture_summary(self):
        r = tl.run_fixture()
        self.assertEqual((r["model_api_calls"], r["db_writes"]), (0, 0))
        self.assertEqual(r["cases"]["valid"], {"executed": 1, "errors": [], "tool_messages": 1})


if __name__ == "__main__":
    unittest.main()
