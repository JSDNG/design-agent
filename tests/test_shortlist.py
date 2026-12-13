"""Test luật chọn sơ bộ màu áo: giữ thứ tự bán chạy, bỏ màu code đo là chìm rõ, giữ tối đa `limit` màu."""

import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agents.color_classifier import shortlist  # noqa: E402


def color(name, status, label=None, source=None, reasons=()):
    return {"name": name, "result": {"status": status, "label": label, "decision_source": source,
                                     "reason_codes": ["chim"] if reasons else [], "reasons": list(reasons)}}


def measured(*colors):
    return {"colors": list(colors)}


class PickTest(unittest.TestCase):
    def test_clear_misfit_measured_by_code_is_excluded_with_its_reason(self):
        picked = shortlist.pick(measured(color("BLACK", "completed", "khong_hop", "code", ["72% phần in chìm"]),
                                         color("WHITE", "completed", "hop", "code")), limit=10)
        self.assertEqual(picked["selected"], ["WHITE"])
        self.assertEqual(picked["excluded"], [{"color": "BLACK", "reason_codes": ["chim"], "reasons": ["72% phần in chìm"]}])

    def test_hard_case_is_kept_because_code_is_not_sure(self):
        picked = shortlist.pick(measured(color("SAND", "needs_vision")), limit=10)
        self.assertEqual(picked["selected"], ["SAND"])

    def test_misfit_from_ai_is_not_used_to_exclude(self):
        # Chọn sơ bộ chỉ dùng code; nhãn AI chưa đủ tin để loại màu (review 12/12).
        picked = shortlist.pick(measured(color("NAVY", "completed", "khong_hop", "gpt_vision", ["Chìm"])), limit=10)
        self.assertEqual(picked["selected"], ["NAVY"])
        self.assertEqual(picked["excluded"], [])

    def test_keeps_the_best_selling_order_and_stops_at_the_limit(self):
        picked = shortlist.pick(measured(color("A", "completed", "hop", "code"), color("B", "completed", "khong_hop", "code"),
                                         color("C", "needs_vision"), color("D", "completed", "hop", "code"),
                                         color("E", "completed", "hop", "code")), limit=2)
        self.assertEqual(picked["selected"], ["A", "C"])
        self.assertEqual(picked["spare"], ["D", "E"])
        self.assertEqual([item["color"] for item in picked["excluded"]], ["B"])

    def test_error_colour_is_kept_not_excluded(self):
        picked = shortlist.pick(measured(color("RED", "error")), limit=10)
        self.assertEqual(picked["selected"], ["RED"])

    def test_limit_must_be_positive(self):
        with self.assertRaises(ValueError):
            shortlist.pick(measured(color("A", "needs_vision")), limit=0)


if __name__ == "__main__":
    unittest.main()
