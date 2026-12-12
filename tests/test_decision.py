"""Test tool A: áp luật v4.2 (configs/rules-v4.2.json) lên số đo."""

import sys
import unittest
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agents.color_classifier import contract, decision  # noqa: E402

WHITE, BLACK, CLEAR = (255, 255, 255, 255), (0, 0, 0, 255), (0, 0, 0, 0)

V42 = decision.load_rules(decision.RULES_DIR / "rules-v4.2.json")
BEIGE = (0xc3, 0xb3, 0x83, 255)  # trên hồng nhạt #e4c6d4: khác màu (ΔE ≈ 29) nhưng gần cùng độ sáng


def v42_measures(s10=0.0, s20=0.01, s30=0.05, q20=0.0, q30=0.0, l10=0.0, le15=0.0, e12=0.0, e30=0.0):
    """Số đo một hex theo khoá tool A đo cho luật v4.2."""
    return {"submerged": {"20": s20}, "lightness_close": 0.0, "exposed": e12,
            "submerged_by_delta": {"10": s10, "20": s20, "30": s30}, "exposed_by_delta": {"30": e30},
            "touching_by_delta": {"20": q20, "30": q30}, "lightness_submerged_by_delta": {"10": l10},
            "lightness_exposed_by_delta": {"15": le15}}


def decide_v42(printed=0.2, **measures):
    label, line = decision.decide([v42_measures(**measures)], printed, V42)
    return label, line.name if line else None


class DecisionV42Test(unittest.TestCase):
    """Các dòng của luat-v4-2.md; bốn ca kiểm lấy số đo trong tài liệu."""

    def test_clean_print_is_hop_by_line_2a(self):
        self.assertEqual(decide_v42(), ("hop", "accept"))

    def test_line_2a_limits(self):
        self.assertEqual(decide_v42(s30=0.25, le15=0.02), ("hop", "accept"))
        self.assertEqual(decide_v42(s30=0.26, s20=0.21), ("hop", "accept_enclosed"))
        self.assertEqual(decide_v42(le15=0.03)[1], "accept_enclosed")

    def test_line_2b_limits(self):
        inside = {"s10": 0.15, "s20": 0.5, "s30": 0.6, "q20": 0.02, "q30": 0.1, "l10": 0.2, "le15": 0.1}
        self.assertEqual(decide_v42(**inside), ("hop", "accept_enclosed"))
        for name in ("q20", "q30", "l10", "le15", "s30"):
            self.assertEqual(decide_v42(**inside | {name: inside[name] + 0.01}), (None, None), name)

    def test_line_1c_rejects_from_half_the_print_in_exposed_tone_on_tone_areas(self):
        self.assertEqual(decide_v42(le15=0.5), ("khong_hop", "reject_lightness"))
        self.assertNotEqual(decide_v42(le15=0.49)[0], "khong_hop")

    def test_check_cases_of_the_rule_document(self):
        case_024 = {"s10": 0.0271, "s20": 0.2822, "s30": 0.8523, "q20": 0.043, "q30": 0.157, "l10": 0.1979,
                    "le15": 0.0029, "e30": 0.0142}
        navy = {"s10": 0.001, "s20": 0.438, "s30": 0.469, "q20": 0.4057, "q30": 0.4317, "l10": 0.016, "le15": 0.001,
                "e12": 0.001}
        r20959 = {"s10": 0.221, "s20": 0.334, "s30": 0.368, "q20": 0.0007, "q30": 0.0014, "l10": 0.495,
                  "le15": 0.001, "e30": 0.001}
        r05268 = {"s10": 0.001, "s20": 0.003, "s30": 0.528, "q30": 0.528, "l10": 0.527, "le15": 0.5271, "e12": 0.001,
                  "e30": 0.528}
        self.assertEqual(decide_v42(printed=0.0996, **case_024), (None, None))
        self.assertEqual(decide_v42(printed=0.478, **navy), (None, None))
        self.assertEqual(decide_v42(printed=0.373, **r20959), (None, None))
        self.assertEqual(decide_v42(printed=0.297, **r05268), ("khong_hop", "reject_lightness"))

    def test_tone_on_tone_design_is_rejected_with_the_lightness_reason(self):
        rgba = np.zeros((5, 5, 4), dtype=np.uint8)
        rgba[1:4, 1:4] = BEIGE
        case = decision.identity("s42", "d", "sha", "Youth", "LIGHT PINK")
        result = decision.classify(rgba, case, ["#e4c6d4"], V42)
        self.assertEqual((result["label"], result["reason_codes"], result["rule_version"]),
                         ("khong_hop", ["tuong_phan_thap_vung_lon"], "v4.2"))
        self.assertTrue(0 <= result["score"] <= 3)
        self.assertIn("LIGHT PINK", result["reasons"][0])
        self.assertEqual(result["metrics"]["lightness_exposed_by_delta"]["15"], 100.0)

    def test_measures_every_number_the_lines_need(self):
        case = decision.identity("s42", "d", "sha", "Hoodie", "BLACK")
        result = decision.classify(np.array([[WHITE] * 4], dtype=np.uint8), case, ["#000000"], V42)
        self.assertEqual((result["label"], result["score"]), ("hop", 10.0))
        for name in ("submerged_by_delta", "touching_by_delta", "lightness_submerged_by_delta",
                     "lightness_exposed_by_delta"):
            self.assertIn(name, result["metrics"])
        self.assertEqual(set(result["metrics"]["submerged_by_delta"]), {"10", "20", "30"})

    def test_always_measures_the_lightness_share_gpt_reads(self):
        """Lời dặn GPT đọc phần in có |ΔL*| < 15, kể cả khi luật không dùng mốc này."""
        case = decision.identity("s42", "d", "sha", "Hoodie", "BLACK")
        result = decision.classify(np.array([[WHITE] * 4], dtype=np.uint8), case, ["#000000"], V42)
        self.assertEqual(result["metrics"]["lightness_submerged_by_delta"][decision.PROMPT_LIGHTNESS_DELTA], 0.0)
        self.assertEqual(decision.PROMPT_LIGHTNESS_DELTA, "15")

    def test_hexes_that_disagree_go_to_vision(self):
        """Một dòng chỉ đúng khi đúng với mọi mã hex của màu áo."""
        clean, tone_on_tone = v42_measures(), v42_measures(le15=0.6)
        self.assertEqual(decision.decide([clean, clean], 0.2, V42)[0], "hop")
        self.assertIsNone(decision.decide([clean, tone_on_tone], 0.2, V42)[0])

    def test_output_follows_the_data_contract(self):
        case = decision.identity("s1", "d1", "sha", "G5000", "BLACK")
        for pixels in ([WHITE, CLEAR], [BLACK, CLEAR], [BLACK, WHITE, WHITE, WHITE]):
            result = decision.classify(np.array([pixels], dtype=np.uint8), case, ["#000000"], V42)
            self.assertIs(contract.validate(result), result)
            self.assertEqual((result["sample_id"], result["color_id"], result["rule_version"]), ("s1", "BLACK", "v4.2"))


if __name__ == "__main__":
    unittest.main()
