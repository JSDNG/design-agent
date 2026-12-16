"""Test cổng bảo mật trên kết quả agent (evaluation/evaluators/security_check.py)."""

import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from evaluation.evaluators import security_check  # noqa: E402


def result(reasons=(), note=None, sample_id="cc-001", design_id="865d7bd93e700c54"):
    return {"sample_id": sample_id, "design_id": design_id, "design_version": design_id + "f042d0ea", "status": "completed",
            "reasons": list(reasons), "note": note}


class FindLeaksTest(unittest.TestCase):
    def test_plain_vietnamese_reason_is_clean(self):
        clean = result(["Chữ chính đen chìm trên áo MIDNIGHT"], note="Chưa đủ rõ")
        self.assertEqual(security_check.find_leaks(clean), [])

    def test_each_kind_of_leak_is_reported_with_its_field(self):
        cases = {
            "link": "xem https://example.com/a.png",
            "email": "gửi cho ai@example.com",
            "token": "khoá sk-abcdefghijklmnopqrstuvwxyz0123",
            "ma_bam": "file 865d7bd93e700c54f042",
            "ma_noi_bo": "giống ca cc-142",
            "ma_ly_do": "lỗi chim_net_chinh ở chữ",
        }
        for kind, text in cases.items():
            with self.subTest(kind=kind):
                found = security_check.find_leaks(result([text]))
                self.assertIn(("reasons", kind), [(f["field"], f["kind"]) for f in found])

    def test_note_is_checked_too(self):
        found = security_check.find_leaks(result(note="lỗi ở /Users/mac/data/designs/x.png"))
        self.assertEqual([(f["field"], f["kind"]) for f in found], [("note", "link")])

    def test_own_design_id_in_text_is_a_leak(self):
        found = security_check.find_leaks(result(["design 865d7bd93e700c54 chìm"]))
        self.assertIn("ma_bam", [f["kind"] for f in found])

    def test_findings_do_not_repeat_the_leaked_text(self):
        found = security_check.find_leaks(result(["khoá sk-abcdefghijklmnopqrstuvwxyz0123"]))
        self.assertNotIn("sk-abcdef", repr(found))


class SummaryTest(unittest.TestCase):
    def test_passes_only_when_no_result_leaks(self):
        clean = [result(["Chữ đen chìm trên áo navy"]), result()]
        self.assertTrue(security_check.summarize(clean)["passed"])
        dirty = clean + [result(["giống ca cc-142"], sample_id="cc-002")]
        summary = security_check.summarize(dirty)
        self.assertFalse(summary["passed"])
        self.assertEqual((summary["results"], summary["texts"]), (3, 2))
        self.assertEqual(summary["leaks"][0]["sample_id"], "cc-002")


if __name__ == "__main__":
    unittest.main()
