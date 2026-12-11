"""Test luật v4.2 (training/backtracking/rule_v4_2.py, training/rules/luat-v4-2.md bản đã duyệt 11/12/2026)."""

import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from training.backtracking import rule_v2, rule_v4_2  # noqa: E402

CLEAN = {"s10": 0.0, "s20": 0.01, "s30": 0.05, "e10": 0.0, "e12": 0.0, "e20": 0.0, "e30": 0.0, "q20": 0.0,
         "q30": 0.0, "l10": 0.0, "le15": 0.0, "printed": 0.2}
# Bốn ca kiểm của luat-v4-2.md (số đo trên hex chuẩn).
CASE_024 = CLEAN | {"s10": 0.0271, "s20": 0.2822, "s30": 0.8523, "e20": 0.0035, "e30": 0.0142, "q20": 0.043,
                    "q30": 0.157, "l10": 0.1979, "le15": 0.0029, "printed": 0.0996}
CASE_NAVY = CLEAN | {"s10": 0.001, "s20": 0.438, "s30": 0.469, "e12": 0.001, "q20": 0.4057, "q30": 0.4317,
                     "l10": 0.016, "le15": 0.001, "printed": 0.478}
CASE_R20959 = CLEAN | {"s10": 0.221, "s20": 0.334, "s30": 0.368, "e20": 0.001, "e30": 0.001, "q20": 0.0007,
                       "q30": 0.0014, "l10": 0.495, "le15": 0.001, "printed": 0.373}
CASE_R05268 = CLEAN | {"s10": 0.001, "s20": 0.003, "s30": 0.528, "e12": 0.001, "e30": 0.528, "q30": 0.528,
                       "l10": 0.527, "le15": 0.5271, "printed": 0.297}


def case(label, design, **measures):
    return {"label": label, "design": design, "product_style": "Hoodie", "per_hex": [CLEAN | measures]}


class ZoneTest(unittest.TestCase):
    def test_check_cases_of_the_rule_document(self):
        self.assertEqual(rule_v4_2.zone([CASE_024]), rule_v2.ASK)
        self.assertEqual(rule_v4_2.zone([CASE_NAVY]), rule_v2.ASK)
        self.assertEqual(rule_v4_2.zone([CASE_R20959]), rule_v2.ASK)
        self.assertEqual(rule_v4_2.zone([CASE_R05268]), rule_v2.REJECT)
        self.assertEqual(rule_v4_2.reject_reason([CASE_R05268]), "tuong_phan_thap_vung_lon")

    def test_clean_print_is_accepted(self):
        self.assertEqual(rule_v4_2.zone([CLEAN]), rule_v2.ACCEPT)

    def test_reject_lines_1a_1b_are_unchanged(self):
        self.assertEqual(rule_v4_2.reject_reason([CLEAN | {"e12": 0.6}]), "chim_net_chinh")
        self.assertEqual(rule_v4_2.reject_reason([CLEAN | {"printed": 0.02, "e30": 0.95}]), "mau_gan_trung_mau_ao")

    def test_line_1c_rejects_from_half_the_print_in_exposed_tone_on_tone_areas(self):
        self.assertEqual(rule_v4_2.zone([CLEAN | {"le15": 0.5}]), rule_v2.REJECT)
        self.assertEqual(rule_v4_2.zone([CLEAN | {"le15": 0.49}]), rule_v2.ASK)
        self.assertEqual(rule_v4_2.zone([CLEAN | {"le15": 0.6}], lightness_cut=None), rule_v2.ASK)

    def test_line_2a_limits(self):
        line = rule_v4_2.ACCEPT_SUBMERGED
        self.assertLessEqual(rule_v4_2.branch_distance([CLEAN | {"s30": 0.25, "le15": 0.02}], line), 1)
        self.assertGreater(rule_v4_2.branch_distance([CLEAN | {"s30": 0.26}], line), 1)
        self.assertGreater(rule_v4_2.branch_distance([CLEAN | {"le15": 0.021}], line), 1)

    def test_line_2b_uses_touching_areas_and_lightness(self):
        line = rule_v4_2.ACCEPT_ENCLOSED
        inside = CLEAN | {"s10": 0.15, "s20": 0.5, "s30": 0.6, "q20": 0.02, "q30": 0.1, "l10": 0.2, "le15": 0.1}
        self.assertLessEqual(rule_v4_2.branch_distance([inside], line), 1)
        for name in ("q20", "q30", "l10", "s30"):
            self.assertGreater(rule_v4_2.branch_distance([inside | {name: inside[name] + 0.01}], line), 1, name)
        self.assertNotIn("e20", line)

    def test_every_hex_must_hold(self):
        self.assertEqual(rule_v4_2.zone([CLEAN, CLEAN | {"q20": 0.5, "s30": 0.5}]), rule_v2.ASK)


class PickBranchTest(unittest.TestCase):
    GRID = {"s20": (0.1, 0.2, 0.4), "l10": (0.1, 0.2, None)}

    def test_margin_counts_over_the_whole_set_of_limits(self):
        # Ca Không hợp chỉ vượt 2 lần ở l10: s20 = 0,4 vẫn dùng được nếu l10 = 0,1.
        cases = [case("khong_hop", "b", s20=0.3, l10=0.2), case("hop", "g1", s20=0.35), case("hop", "g2", s20=0.15)]
        branch, accepted = rule_v4_2.pick_branch(cases, self.GRID)
        self.assertEqual(branch, {"s20": 0.4, "l10": 0.1})
        self.assertEqual(accepted.tolist(), [True, True])

    def test_no_can_nhac_case_may_enter(self):
        cases = [case("can_nhac", "c", s20=0.15), case("hop", "g", s20=0.15)]
        branch, _ = rule_v4_2.pick_branch(cases, self.GRID)
        self.assertEqual(branch["s20"], 0.1)

    def test_tie_keeps_the_earlier_set_of_the_grid(self):
        branch, _ = rule_v4_2.pick_branch([case("hop", "g", s20=0.05)], self.GRID)
        self.assertEqual(branch, {"s20": 0.1, "l10": 0.1})

    def test_unlimited_drops_the_key(self):
        cases = [case("hop", "g", s20=0.05, l10=0.9)]
        self.assertEqual(rule_v4_2.pick_branch(cases, self.GRID)[0], {"s20": 0.1})

    def test_score_counts_cases_already_accepted_by_the_first_line(self):
        cases = [case("hop", "g", s20=0.3), case("khong_hop", "b", s20=0.9)]
        grid = {"s20": (0.2, 0.4)}
        self.assertEqual(rule_v4_2.pick_branch(cases, grid)[0], {"s20": 0.4})
        # Ca Hợp đã vào rõ Hợp qua dòng 2a: nới 2b không nhận thêm ca nào, hoà → giữ mốc chặt hơn.
        self.assertEqual(rule_v4_2.pick_branch(cases, grid, prior=[True])[0], {"s20": 0.2})

    def test_nothing_passes(self):
        cases = [case("khong_hop", "b", s20=0.15, l10=0.15), case("hop", "g", s20=0.05)]
        self.assertEqual(rule_v4_2.pick_branch(cases, {"s20": (0.1, 0.2)}), (None, None))


class PickLightnessRejectTest(unittest.TestCase):
    def test_lowest_cut_with_safety_margin_over_the_highest_hop(self):
        cases = [case("hop", "g", le15=0.3), case("khong_hop", "b1", le15=0.65), case("khong_hop", "b2", le15=1.0)]
        self.assertEqual(rule_v4_2.pick_lightness_reject(cases), 0.6)

    def test_tie_takes_the_higher_cut(self):
        cases = [case("hop", "g", le15=0.1), case("khong_hop", "b", le15=1.0)]
        self.assertEqual(rule_v4_2.pick_lightness_reject(cases), 0.9)

    def test_no_line_when_a_hop_case_is_too_high(self):
        cases = [case("hop", "g", le15=0.46), case("khong_hop", "b", le15=1.0)]
        self.assertIsNone(rule_v4_2.pick_lightness_reject(cases))


class DataTest(unittest.TestCase):
    def test_cases_moved_from_the_test_set_are_listed(self):
        self.assertEqual(rule_v4_2.MOVED, ("trace-v0-024", "trace-v0-050"))

    def test_enclosed_grid_size(self):
        size = 1
        for values in rule_v4_2.ENCLOSED_GRID.values():
            size *= len(values)
        self.assertEqual(size, 20412)


if __name__ == "__main__":
    unittest.main()
