"""Test luật v4.2 (training/backtracking/rule_v4_2.py): dòng rõ Hợp thêm ΔE < 30 ở 2b và mảng gần cùng độ sáng lộ."""

import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from training.backtracking import rule_v2, rule_v4_2  # noqa: E402

# Số đo ca trace-v0-024 trên hex chuẩn (luat-v4-2.md).
CASE_024 = {"s10": 0.0271, "s20": 0.2822, "s30": 0.8523, "e10": 0.0, "e12": 0.0, "e20": 0.0035, "e30": 0.0142,
            "printed": 0.0996, "le15": 0.0029}
CLEAN = {"s10": 0.0, "s20": 0.01, "s30": 0.05, "e10": 0.0, "e12": 0.0, "e20": 0.0, "e30": 0.0, "printed": 0.2,
         "le15": 0.0}


def case(label, design, **measures):
    return {"label": label, "design": design, "product_style": "Hoodie", "per_hex": [CLEAN | measures]}


class ZoneTest(unittest.TestCase):
    def test_case_024_goes_to_gpt(self):
        self.assertEqual(rule_v4_2.zone([CASE_024]), rule_v2.ASK)

    def test_clean_print_is_accepted(self):
        self.assertEqual(rule_v4_2.zone([CLEAN]), rule_v2.ACCEPT)

    def test_exposed_tone_on_tone_area_blocks_both_accept_lines(self):
        self.assertEqual(rule_v4_2.zone([CLEAN | {"le15": 0.05}]), rule_v2.ASK)
        self.assertEqual(rule_v4_2.zone([CLEAN | {"le15": 0.04}]), rule_v2.ACCEPT)

    def test_reject_lines_are_unchanged(self):
        self.assertEqual(rule_v4_2.zone([CLEAN | {"e12": 0.6}]), rule_v2.REJECT)
        self.assertEqual(rule_v4_2.zone([CLEAN | {"printed": 0.02, "e30": 0.95}]), rule_v2.REJECT)


class PickTest(unittest.TestCase):
    def test_lightness_limit_skips_limits_with_a_guard_just_above(self):
        # 1%, 2%, 3% đều có ca chặn nằm giữa mốc và 2 lần mốc; 4% qua; 10% qua nhưng không nhận thêm ca Hợp nào.
        guards = [case("khong_hop", f"b{n}", le15=value) for n, value in enumerate((0.015, 0.025, 0.033, 0.09))]
        good = [case("hop", "g1", le15=0.035)]
        branches = (dict(rule_v4_2.ACCEPT_SUBMERGED), dict(rule_v4_2.ACCEPT_ENCLOSED))
        self.assertEqual(rule_v4_2.pick_lightness(guards + good, branches, rule_v4_2.REJECT_EXPOSED,
                                                  rule_v4_2.REJECT_SMALL), 0.04)

    def test_lightness_falls_back_to_the_tightest_limit(self):
        guards = [case("khong_hop", f"b{n}", le15=value) for n, value in enumerate((0.015, 0.03, 0.05, 0.07, 0.15,
                                                                                    0.3))]
        branches = (dict(rule_v4_2.ACCEPT_SUBMERGED), dict(rule_v4_2.ACCEPT_ENCLOSED))
        self.assertEqual(rule_v4_2.pick_lightness(guards, branches, rule_v4_2.REJECT_EXPOSED,
                                                  rule_v4_2.REJECT_SMALL), rule_v4_2.LIGHTNESS_GRID[0])

    def test_unlimited_s30_drops_the_key(self):
        self.assertNotIn("s30", rule_v4_2.enclosed_branch({"e20": 0.01, "e30": 0.02, "s20": 0.4, "s30": None}))


class DataTest(unittest.TestCase):
    def test_cases_moved_from_the_test_set_are_listed(self):
        self.assertEqual(rule_v4_2.MOVED, ("trace-v0-024", "trace-v0-050"))


if __name__ == "__main__":
    unittest.main()
