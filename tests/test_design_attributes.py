"""Test trang điền tay tone và kiểu in."""

import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from training.datasets import design_attributes as attrs  # noqa: E402

HEADER = "design_id,design_tone,print_method\n"
SAMPLES = [{"design_id": "aaa", "design_tone": None, "print_method": None},
           {"design_id": "bbb", "design_tone": None, "print_method": None}]


class ParseTest(unittest.TestCase):
    def test_empty_cells_become_none(self):
        self.assertEqual(attrs.parse_csv(HEADER + "aaa,dark,\n"),
                         {"aaa": {"design_tone": "dark", "print_method": None}})

    def test_unknown_value_is_rejected(self):
        with self.assertRaises(ValueError):
            attrs.parse_csv(HEADER + "aaa,toi,DTG\n")

    def test_wrong_columns_are_rejected(self):
        with self.assertRaises(ValueError):
            attrs.parse_csv("design_id,tone\naaa,dark\n")


class MergeTest(unittest.TestCase):
    def test_fills_matching_design_and_leaves_others(self):
        merged = attrs.merge(SAMPLES, {"aaa": {"design_tone": "all", "print_method": "DTF"}})
        self.assertEqual((merged[0]["design_tone"], merged[0]["print_method"]), ("all", "DTF"))
        self.assertIsNone(merged[1]["design_tone"])
        self.assertIsNone(SAMPLES[0]["design_tone"])

    def test_later_file_keeps_earlier_answers_for_blank_cells(self):
        saved = {"aaa": {"design_tone": "all", "print_method": None}}
        new = {"aaa": {"design_tone": None, "print_method": "DTG"}}
        self.assertEqual(attrs.combine(saved, new), {"aaa": {"design_tone": "all", "print_method": "DTG"}})

    def test_csv_round_trip(self):
        values = {"aaa": {"design_tone": "light", "print_method": None}}
        self.assertEqual(attrs.parse_csv(attrs.to_csv(values)), values)


class SourceTest(unittest.TestCase):
    def test_marks_whether_tone_is_the_ai_estimate_or_a_human_change(self):
        values = {"aaa": {"design_tone": "dark", "print_method": None},
                  "bbb": {"design_tone": "all", "print_method": None}}
        estimates = {"aaa": {"design_tone": "dark", "print_method": None},
                     "bbb": {"design_tone": "light", "print_method": None}}
        merged = attrs.merge(SAMPLES, values, estimates)
        self.assertEqual([s["design_tone_source"] for s in merged], ["ai_estimate", "manual"])


class PageTest(unittest.TestCase):
    def test_page_lists_designs_with_saved_answers(self):
        page = attrs.render_page(["aaa", "bbb"], {"aaa": {"design_tone": "dark", "print_method": None}})
        self.assertIn('"designs": ["aaa", "bbb"]', page)
        self.assertIn('"aaa": {"design_tone": "dark"', page)
        self.assertNotIn("http", page)


if __name__ == "__main__":
    unittest.main()
