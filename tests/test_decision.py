"""Test tool A: áp luật v0 lên số đo."""

import sys
import unittest
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agents.color_classifier import contract, decision  # noqa: E402

RULES = decision.load_rules(decision.RULES_DIR / "rules-v0.json")
WHITE, BLACK, CLEAR = (255, 255, 255, 255), (0, 0, 0, 255), (0, 0, 0, 0)


def canvas(*pixels):
    return np.array([pixels], dtype=np.uint8)


def classify(pixels, *hexes):
    case = decision.identity("s1", "d1", "sha", "Hoodie", "NAVY")
    return decision.classify(canvas(*pixels), case, list(hexes), RULES)


class DecisionTest(unittest.TestCase):
    def test_mostly_same_lightness_is_rejected_with_a_reason(self):
        result = classify([BLACK, BLACK, BLACK, WHITE], "#000000")
        self.assertEqual((result["label"], result["status"], result["decision_source"]), ("khong_hop", "completed", "code"))
        self.assertTrue(0 <= result["score"] <= 3)
        self.assertEqual(result["reason_codes"], ["tuong_phan_thap_vung_lon"])
        self.assertIn("75%", result["reasons"][0])
        self.assertIn("NAVY", result["reasons"][0])

    def test_nothing_close_to_shirt_color_is_accepted(self):
        result = classify([WHITE, CLEAR], "#000000")
        self.assertEqual((result["label"], result["score"], result["reason_codes"], result["reasons"]), ("hop", 10.0, [], []))

    def test_in_between_waits_for_vision_without_a_label(self):
        result = classify([BLACK, WHITE, WHITE, WHITE], "#000000")
        self.assertEqual((result["label"], result["status"], result["decision_source"], result["score"]),
                         (None, "needs_vision", None, None))
        self.assertTrue(result["note"])

    def test_hexes_that_disagree_become_a_hard_case(self):
        self.assertEqual(classify([WHITE], "#000000", "#ffffff")["status"], "needs_vision")

    def test_output_follows_the_data_contract(self):
        for pixels in ([BLACK, CLEAR], [WHITE], [BLACK, WHITE, WHITE, WHITE]):
            result = classify(pixels, "#000000")
            self.assertIs(contract.validate(result), result)
            self.assertEqual((result["sample_id"], result["color_id"], result["rule_version"]), ("s1", "NAVY", "v0"))
            self.assertEqual(result["metrics"]["threshold_version"], "v0")


V2 = decision.load_rules(decision.RULES_DIR / "rules-v2.json")


def classify_v2(rows, *hexes):
    case = decision.identity("s2", "d2", "sha", "Hoodie", "WHITE")
    return decision.classify(np.array(rows, dtype=np.uint8), case, list(hexes), V2)


class DecisionV2Test(unittest.TestCase):
    def test_v2_needs_only_a_fifth_submerged(self):
        self.assertEqual(classify_v2([[BLACK] * 18 + [WHITE] * 2], "#ffffff")["label"], "hop")

    def test_free_standing_shape_in_shirt_colour_is_rejected(self):
        result = classify_v2([[CLEAR] * 5, [CLEAR, WHITE, WHITE, WHITE, CLEAR], [CLEAR] * 5], "#ffffff")
        found = (result["label"], result["reason_codes"], result["rule_version"])
        self.assertEqual(found, ("khong_hop", ["chim_net_chinh"], "v2"))
        self.assertEqual(result["metrics"]["exposed_percent"], 100.0)
        self.assertTrue(0 <= result["score"] <= 3)

    def test_shape_enclosed_by_outline_is_not_rejected(self):
        rows = [[BLACK] * 5, [BLACK, WHITE, WHITE, WHITE, BLACK], [BLACK] * 5]
        self.assertNotEqual(classify_v2(rows, "#ffffff")["label"], "khong_hop")

    def test_up_to_a_fifth_submerged_is_accepted(self):
        result = classify_v2([[WHITE] * 5], "#000000")
        self.assertEqual((result["label"], result["status"]), ("hop", "completed"))
        self.assertTrue(7 <= result["score"] <= 10)

    def test_hexes_that_disagree_go_to_vision(self):
        result = classify_v2([[CLEAR, WHITE, WHITE, WHITE, CLEAR]], "#ffffff", "#000000")
        self.assertEqual(result["status"], "needs_vision")


V3 = decision.load_rules(decision.RULES_DIR / "rules-v3.json")


def classify_v3(rows, *hexes):
    case = decision.identity("s3", "d3", "sha", "Hoodie", "WHITE")
    return decision.classify(np.array(rows, dtype=np.uint8), case, list(hexes), V3)


class DecisionV3Test(unittest.TestCase):
    def test_v3_sends_an_outlined_fill_in_the_shirt_colour_to_vision(self):
        self.assertEqual(classify_v3(OUTLINED_FILL, "#ffffff")["status"], "needs_vision")

    def test_small_part_lost_on_the_shirt_is_no_longer_clear_hop(self):
        result = classify_v3([[BLACK] * 18 + [WHITE] * 2], "#ffffff")
        self.assertEqual(result["status"], "needs_vision")
        self.assertEqual(result["metrics"]["submerged_by_delta"]["10"], 10.0)

    def test_clear_contrast_is_hop_with_score_in_band(self):
        result = classify_v3([[BLACK] * 20], "#ffffff")
        self.assertEqual((result["label"], result["rule_version"]), ("hop", "v3"))
        self.assertEqual(result["score"], 10.0)

    def test_half_exposed_in_shirt_colour_is_rejected(self):
        result = classify_v3([[CLEAR] * 5, [CLEAR, WHITE, WHITE, WHITE, CLEAR], [CLEAR] * 5], "#ffffff")
        self.assertEqual((result["label"], result["reason_codes"]), ("khong_hop", ["chim_net_chinh"]))


V4 = decision.load_rules(decision.RULES_DIR / "rules-v4.json")
DIM = (0x40, 0x40, 0x40, 255)  # ΔE khoảng 17,6 so với áo đen: gần nhưng không trùng
OUTLINED_FILL = [[BLACK] * 5] + [[BLACK, WHITE, WHITE, WHITE, BLACK]] * 3 + [[BLACK] * 5]


def classify_v4(rgba, *hexes):
    case = decision.identity("s4", "d4", "sha", "Hoodie", "BLACK")
    return decision.classify(np.array(rgba, dtype=np.uint8), case, list(hexes), V4)


def small_dim_patch(side):
    rgba = np.zeros((side, side, 4), dtype=np.uint8)
    rgba[:2, :2] = DIM
    return rgba


def hex_measures(s10, s20, s30, e20, e30, exposed=0.0):
    return {"submerged": {"20": s20}, "lightness_close": 0.0, "exposed": exposed,
            "submerged_by_delta": {"10": s10, "20": s20, "30": s30}, "exposed_by_delta": {"20": e20, "30": e30}}


class DecisionV4Test(unittest.TestCase):
    def test_default_rules_are_v4_1(self):
        self.assertEqual(decision.load_rules()["version"], "v4.1")

    def test_v4_1_sends_an_enclosed_fill_that_matches_the_shirt_exactly_to_vision(self):
        case = decision.identity("s41", "d", "sha", "Hoodie", "WHITE")
        rgba = np.array(OUTLINED_FILL, dtype=np.uint8)
        self.assertEqual(decision.classify(rgba, case, ["#ffffff"], decision.rules_for("v4.1"))["status"], "needs_vision")

    def test_fill_in_shirt_colour_enclosed_by_an_outline_is_hop(self):
        result = classify_v4(OUTLINED_FILL, "#ffffff")
        self.assertEqual((result["label"], result["decision_source"]), ("hop", "code"))
        self.assertTrue(7 <= result["score"] <= 10)

    def test_small_design_close_to_the_shirt_colour_is_rejected(self):
        result = classify_v4(small_dim_patch(40), "#000000")
        self.assertEqual((result["label"], result["reason_codes"]), ("khong_hop", ["mau_gan_trung_mau_ao"]))
        self.assertTrue(0 <= result["score"] <= 3)
        self.assertIn("Design nhỏ", result["reasons"][0])

    def test_same_colours_on_a_large_design_go_to_vision(self):
        self.assertEqual(classify_v4(small_dim_patch(2), "#000000")["status"], "needs_vision")

    def test_every_hex_must_pass_the_same_line(self):
        only_main = hex_measures(s10=0.01, s20=0.1, s30=0.2, e20=0.2, e30=0.3)
        only_enclosed = hex_measures(s10=0.2, s20=0.3, s30=0.5, e20=0.0, e30=0.0)
        self.assertEqual(decision.decide([only_main, only_main], 0.5, V4)[0], "hop")
        self.assertEqual(decision.decide([only_enclosed, only_enclosed], 0.5, V4)[0], "hop")
        self.assertIsNone(decision.decide([only_main, only_enclosed], 0.5, V4)[0])


if __name__ == "__main__":
    unittest.main()
