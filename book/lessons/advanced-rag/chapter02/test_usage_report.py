"""Offline tests for usage_report.py (6-1 / 6-4): derived values come only from recorded numbers."""
import unittest

import usage_report as ur


class UsageReportTest(unittest.TestCase):
    def test_totals_and_section9_difference_are_reported_not_hidden(self):
        t = ur.token_summary()
        self.assertEqual(t["advanced_session_sum_of_sections_5_6"], 2593)
        self.assertEqual(t["advanced_session_unexplained_difference"], 109)
        self.assertEqual(t["total_tokens_recorded"], sum(r["total"] for r in ur.RECORDS))

    def test_derived_streaming_and_error_rates(self):
        d = ur.derived()
        self.assertEqual(d["stream"]["first_chunk"], {"median": 978.994, "min": 855.549, "max": 1042.262})
        self.assertEqual(d["stream"]["after_first_chunk_median"], 109.502)
        self.assertEqual(d["modes"]["async_before"]["error_rate"], 0.5)
        self.assertEqual(d["modes"]["invoke"]["tokens_per_success"], 94.0)
        self.assertIsNone(d["modes"]["batch"]["min_ms"])          # not recorded -> not invented

    def test_cost_needs_an_approved_price(self):
        self.assertEqual(ur.cost(ur.RECORDS, None, None)["status"], "NOT_COMPUTED")
        c = ur.cost(ur.RECORDS, 1.0, 2.0)                       # test-only prices
        self.assertEqual(c["status"], "COMPUTED")
        self.assertIn("5.2-batch", c["skipped_no_split"])        # no input/output split -> left out, not guessed
        self.assertAlmostEqual(c["total_cost"], (8010 * 1.0 + 3369 * 2.0) / 1e6)


if __name__ == "__main__":
    unittest.main()
