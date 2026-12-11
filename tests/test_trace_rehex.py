"""Test tạo bộ trace mới từ bản đã khoá theo bảng màu chuẩn (training/backtracking/trace_rehex.py)."""

import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from training.backtracking import trace_rehex  # noqa: E402

TABLE = {
    "G5000": {"BLACK": "#25282a"},
    "G18500": {"BLACK": "#25282a", "SAND": "#cabfad"},
    "G5000B": {"SAND": "#cabfad", "RED": "#d50032"},
    "G18000B": {"RED": "#d50032"},
    "G18500B": {"RED": "#c00000"},
}
CASES = [
    {"case_id": "t-1", "design_id": "a", "local_path": "a.png", "product_style": "Hoodie", "color_name": "SAND",
     "color_hex": "#c2b280;#d6c9a8"},
    {"case_id": "t-2", "design_id": "b", "local_path": "b.png", "product_style": "Comfort Colors Tee",
     "color_name": "PEPPER", "color_hex": "#4f4c4a"},
    {"case_id": "t-3", "design_id": "c", "local_path": "c.png", "product_style": "Youth", "color_name": "SAND",
     "color_hex": "#c2b280"},
]
LABELS = [{"case_id": "t-1", "label": "hop", "label_source": "x"},
          {"case_id": "t-2", "label": "khong_hop", "label_source": "y"},
          {"case_id": "t-3", "label": "can_nhac", "label_source": "z"}]


class StyleCodeTest(unittest.TestCase):
    def test_product_with_one_code_uses_it(self):
        self.assertEqual(trace_rehex.style_code("Hoodie", "SAND", TABLE), "G18500")

    def test_youth_uses_the_youth_code_that_has_the_colour(self):
        self.assertEqual(trace_rehex.style_code("Youth", "SAND", TABLE), "G5000B")

    def test_youth_colour_with_different_hexes_is_an_error(self):
        with self.assertRaises(ValueError):
            trace_rehex.style_code("Youth", "RED", TABLE)

    def test_colour_not_in_the_standard_gives_none(self):
        self.assertIsNone(trace_rehex.style_code("Comfort Colors Tee", "PEPPER", TABLE))


class RehexTest(unittest.TestCase):
    def setUp(self):
        self.cases, self.labels, self.dropped = trace_rehex.rehex(CASES, LABELS, TABLE)

    def test_cases_switch_to_style_code_and_standard_hex_keeping_ids(self):
        self.assertEqual(self.cases[0], {"case_id": "t-1", "design_id": "a", "local_path": "a.png",
                                         "product_style": "G18500", "product_name": "Hoodie",
                                         "color_name": "SAND", "color_hex": "#cabfad"})
        self.assertEqual(self.cases[1]["product_style"], "G5000B")

    def test_cases_without_standard_hex_are_dropped_with_their_labels(self):
        self.assertEqual([c["case_id"] for c in self.cases], ["t-1", "t-3"])
        self.assertEqual([l["case_id"] for l in self.labels], ["t-1", "t-3"])
        self.assertEqual(self.dropped, ["t-2"])

    def test_labels_are_unchanged(self):
        self.assertEqual(self.labels[1], LABELS[2])

    def test_manifest_points_to_the_previous_version(self):
        manifest = trace_rehex.manifest("trace-v0.3", "trace-v0.2", self.cases, self.labels, self.dropped,
                                        {"cases.jsonl": "aa", "labels.jsonl": "bb"})
        self.assertEqual((manifest["previous"], manifest["cases"], manifest["labels"]),
                         ("trace-v0.2", 2, {"hop": 1, "can_nhac": 1}))
        self.assertIsNone(manifest["frozen"])


if __name__ == "__main__":
    unittest.main()
