"""Test luật tách Hợp / Không hợp bằng một mốc ΔE trung vị."""

import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from training.backtracking import split_rule  # noqa: E402


def case(value, label, design="d", path="p", color="#000000"):
    return {"design_id": design, "local_path": path, "color_hex": color, "label": label, "metrics": {"delta_e": {"p50": value}}}


class SplitRuleTest(unittest.TestCase):
    def test_cut_balances_the_rare_label(self):
        cases = [case(v, "hop") for v in (30, 40, 50, 60, 70, 80, 90, 15)] + [case(10, "khong_hop"), case(20, "khong_hop")]
        self.assertEqual(split_rule.find_cut(cases), 25)

    def test_score_counts_each_label(self):
        result = split_rule.score([case(10, "khong_hop"), case(30, "khong_hop"), case(40, "hop"), case(5, "can_nhac")], 22)
        self.assertEqual((result["khong_hop"], result["hop"], result["can_nhac"]), ((1, 2), (1, 1), (1, 0)))

    def test_development_set_skips_held_designs_unsure_labels_and_repeats(self):
        trace = [case(1, "hop", design="held")]
        pool = [case(1, "hop", design="held"), case(1, "can_nhac"), case(1, "hop"), case(1, "hop")]
        self.assertEqual(len(split_rule.development(pool, trace)), 1)


if __name__ == "__main__":
    unittest.main()
