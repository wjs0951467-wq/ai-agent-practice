"""Offline tests for prompt_eval.py (6-3 / 7-3). No model, embedding or DB call."""
import io
import socket
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import prompt_eval as pe


class PromptEvalTest(unittest.TestCase):
    def test_v1_is_the_service_prompt(self):
        # read the constant from the source instead of importing api.index (that import loads the local .env)
        import ast
        tree = ast.parse((pe.KIT / "api" / "index.py").read_text(encoding="utf-8"))
        value = next(n.value.value for n in tree.body if isinstance(n, ast.Assign)
                     and getattr(n.targets[0], "id", "") == "LEGACY_SYSTEM")
        self.assertEqual(pe.PROMPT_V1, value)

    def test_v2_extends_v1_without_naming_expected_items(self):
        self.assertTrue(pe.PROMPT_V2.startswith(pe.PROMPT_V1))
        for word in ("죔줄", "재봉", "훅", "D링", "2m"):
            self.assertNotIn(word, pe.PROMPT_V2)   # generic rules only, no answer leakage

    def test_fixture_scores(self):
        r = pe.run_fixture()
        v1, v2 = r["D18"]["V1"], r["D18"]["V2"]
        self.assertEqual(r["model_api_calls"], 0)
        self.assertEqual([m["key"] for m in v1["coverage"]["missing"]], ["lanyard_stitch"])
        self.assertEqual(v1["coverage"]["missing"][0]["cause"], "GENERATION_OMISSION")
        self.assertEqual(v2["coverage"]["ratio"], 1.0)
        for s in (v1, v2):
            self.assertTrue(s["source_accuracy"]["gold_cited"])
            self.assertTrue(s["format_ok"] and s["correct_abstention"])
            self.assertEqual(s["cost"], "NOT_COMPUTED")
            self.assertEqual(s["semantic_grounding"], "NOT_VERIFIED")
        self.assertTrue(r["control"]["correct_abstention"])

    def test_checklist_contains_lanyard_stitch_item(self):
        self.assertIn("lanyard_stitch", [i.key for i in pe.D18_CHECKLIST])
        self.assertEqual(len(pe.D18_CHECKLIST), 14)

    def test_retrieval_miss_vs_generation_omission(self):
        cov = pe.coverage("훅 스프링 확인", pe.D18_CHECKLIST, evidence_text="훅 스프링. 죔줄의 재봉상태.")
        causes = {m["key"]: m["cause"] for m in cov["missing"]}
        self.assertEqual(causes["lanyard_stitch"], "GENERATION_OMISSION")
        self.assertEqual(causes["length_2m"], "RETRIEVAL_MISS")
        self.assertIn("hook_spring", cov["covered"])

    def test_wrong_number_and_wrong_abstention(self):
        case = pe.EVAL_SET[0]
        s = pe.score(case, "죔줄은 3m 이내로 사용 [출처: fixturedoc01:3:0]", pe.FIXTURE_EVIDENCE)
        self.assertEqual(s["wrong_fact_flags"], [{"code": "NUMBER_NOT_IN_SOURCE", "value": "3m"}])
        held = pe.score(case, "근거 부족으로 답변을 보류합니다.", pe.FIXTURE_EVIDENCE)
        self.assertFalse(held["correct_abstention"])   # answerable question must not be held
        ctrl = pe.score(pe.EVAL_SET[1], "가격은 3만원 [출처: fixturedoc01:3:0]", pe.FIXTURE_EVIDENCE)
        self.assertFalse(ctrl["correct_abstention"])   # unanswerable question must be held

    def test_unknown_source_is_reported(self):
        s = pe.score(pe.EVAL_SET[0], "훅 스프링 [출처: zzzzzzzz:9:9]", pe.FIXTURE_EVIDENCE)
        self.assertTrue(s["source_accuracy"]["unknown"])
        self.assertFalse(s["source_accuracy"]["gold_cited"])

    def test_cost_only_with_explicit_prices(self):
        u = {"input_tokens": 1_000_000, "output_tokens": 500_000}
        s = pe.score(pe.EVAL_SET[0], pe.FIXTURE_ANSWERS["V2"], pe.FIXTURE_EVIDENCE, u,
                     price_per_1m={"input": 1.0, "output": 2.0})   # test-only prices, not a real price list
        self.assertEqual(s["cost"], 2.0)

    def test_live_without_approval_makes_no_call(self):
        def refuse(*a, **k):
            raise AssertionError("network")
        with patch.object(socket, "create_connection", refuse), redirect_stdout(io.StringIO()) as out:
            self.assertEqual(pe.main(["live"]), 2)
            self.assertEqual(pe.main(["live", "--evidence", "x.json"]), 2)
        self.assertIn("no call made", out.getvalue())

    def test_connection_item_accepts_the_question_form(self):
        cov = pe.coverage("- 체결 확인: 고리와 연결장치가 단단히 연결됐는지 본다", pe.D18_CHECKLIST)   # synthetic wording
        self.assertIn("connection", cov["covered"])

    def test_labelled_citation_counts_as_the_gold_source(self):
        s = pe.score(pe.EVAL_SET[0], "훅 스프링 [출처: fixture.pdf p.3, ID `fixturedoc01:3:0`]", pe.FIXTURE_EVIDENCE)
        self.assertTrue(s["source_accuracy"]["gold_cited"])
        self.assertFalse(s["source_accuracy"]["unknown"])


if __name__ == "__main__":
    unittest.main()
