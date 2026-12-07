"""Test tool A: áp luật v0 lên số đo."""

import sys
import unittest
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agents.color_classifier import decision  # noqa: E402

RULES = decision.load_rules()
WHITE, BLACK, CLEAR = (255, 255, 255, 255), (0, 0, 0, 255), (0, 0, 0, 0)


def canvas(*pixels):
    return np.array([pixels], dtype=np.uint8)


def classify(pixels, *hexes):
    return decision.classify(canvas(*pixels), "NAVY", list(hexes), RULES)


class DecisionTest(unittest.TestCase):
    def test_mostly_same_lightness_is_rejected_with_a_reason(self):
        result = classify([BLACK, BLACK, BLACK, WHITE], "#000000")
        self.assertEqual((result["label"], result["status"], result["source"]), ("khong_hop", "decided", "code"))
        self.assertEqual(result["reason_codes"], ["tuong_phan_thap_vung_lon"])
        self.assertIn("75%", result["reasons"][0])
        self.assertIn("NAVY", result["reasons"][0])

    def test_nothing_close_to_shirt_color_is_accepted(self):
        self.assertEqual(classify([WHITE, CLEAR], "#000000")["label"], "hop")

    def test_in_between_waits_for_vision_without_a_label(self):
        result = classify([BLACK, WHITE, WHITE, WHITE], "#000000")
        self.assertEqual((result["label"], result["status"], result["source"]), (None, "needs_vision", None))

    def test_hexes_that_disagree_become_a_hard_case(self):
        self.assertEqual(classify([WHITE], "#000000", "#ffffff")["status"], "needs_vision")

    def test_output_carries_metrics_and_versions(self):
        result = classify([BLACK, CLEAR], "#000000")
        self.assertEqual(set(result["metrics"]), {"delta_e_p50", "submerged_20", "lightness_close", "solid_background"})
        self.assertEqual((result["rules_version"], result["score"]), ("v0", None))
        self.assertLessEqual(len(result["reasons"]), 3)


if __name__ == "__main__":
    unittest.main()
