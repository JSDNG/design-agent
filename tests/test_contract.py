"""Test hợp đồng kết quả (agents/color_classifier/contract.py) và điểm 0–10."""

import math
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agents.color_classifier import contract  # noqa: E402

CASE = {"sample_id": "s1", "design_id": "d1", "design_version": "abc", "product_style": "Hoodie", "color_id": "NAVY"}
METRICS = {"delta_e": 12.5, "submerged_area_percent": 40.0, "has_opaque_background": False}


def completed(**changes):
    return {**CASE, "status": "completed", "label": "khong_hop", "score": 2.0, "reason_codes": ["chim_net_chinh"],
            "reasons": ["Chữ đen chìm trên áo Navy"], "metrics": METRICS, "decision_source": "code", "rule_version": "v0",
            **changes}


class ValidateTest(unittest.TestCase):
    def test_complete_result_passes(self):
        self.assertEqual(contract.validate(completed()), completed())

    def test_hop_keeps_codes_and_reasons_empty(self):
        contract.validate(completed(label="hop", score=9.0, reason_codes=[], reasons=[]))
        with self.assertRaises(ValueError):
            contract.validate(completed(label="hop", score=9.0))

    def test_rejects_broken_fields(self):
        broken = [
            completed(label="ok"), completed(score=11), completed(score=math.nan), completed(score=True),
            completed(reason_codes=["tu_che"]), completed(reasons=["a", "b"]),
            completed(reason_codes=["chim_net_chinh"] * 4, reasons=["a"] * 4), completed(reasons=["xem https://x.test"]),
            completed(decision_source="nguoi"), completed(metrics={**METRICS, "delta_e": -1}),
            completed(metrics={**METRICS, "submerged_area_percent": 120}),
            completed(metrics={**METRICS, "has_opaque_background": "no"}), completed(score=8.0),
            {k: v for k, v in completed().items() if k != "design_version"},
        ]
        for result in broken:
            with self.assertRaises(ValueError, msg=result):
                contract.validate(result)

    def test_waiting_and_error_carry_no_label_or_score(self):
        for status in ("needs_vision", "pending", "error"):
            contract.validate(completed(status=status, label=None, score=None, reason_codes=[], reasons=[],
                                        decision_source=None))
            with self.assertRaises(ValueError):
                contract.validate(completed(status=status))


class ScoreTest(unittest.TestCase):
    def test_code_scores_stay_inside_their_label_band(self):
        for label, low, high in (("hop", 7, 10), ("khong_hop", 0, 3)):
            for share in (0.0, 0.01, 0.02, 0.66, 0.8, 1.0):
                score = contract.code_score(label, share, reject_at=0.66, accept_at=0.02)
                self.assertTrue(low <= score <= high, (label, share, score))

    def test_clearer_cases_score_further_from_the_middle(self):
        self.assertGreater(contract.code_score("hop", 0.0, 0.66, 0.02), contract.code_score("hop", 0.02, 0.66, 0.02))
        self.assertLess(contract.code_score("khong_hop", 1.0, 0.66, 0.02), contract.code_score("khong_hop", 0.66, 0.66, 0.02))

    def test_bands_match_labels(self):
        self.assertTrue(contract.score_matches("can_nhac", 5))
        self.assertFalse(contract.score_matches("hop", 5))


class SellerViewTest(unittest.TestCase):
    def test_only_a_code_reject_is_shown_as_a_warning(self):
        self.assertEqual(contract.seller_view(completed()), "canh_bao")

    def test_everything_else_is_hidden(self):
        hidden = [completed(decision_source="gpt_vision"),
                  completed(label="hop", score=9.0, reason_codes=[], reasons=[]),
                  completed(label="can_nhac", score=5.0, decision_source="gpt_vision"),
                  {**CASE, "status": "needs_vision", "label": None, "decision_source": None},
                  {**CASE, "status": "error", "label": None, "decision_source": None}]
        self.assertEqual({contract.seller_view(r) for r in hidden}, {"khong_hien"})
        self.assertEqual(set(contract.SELLER_VIEWS), {"canh_bao", "khong_hien"})


if __name__ == "__main__":
    unittest.main()
