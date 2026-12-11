"""Test luật v4.1: dòng 2b có thêm giới hạn cho phần in trùng hẳn màu áo (ΔE < 10), mốc tự chọn có lề an toàn."""

import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from training.backtracking import rule_v2, rule_v4, rule_v4_1  # noqa: E402


def measure(**values):
    return {"s10": 0.0, "s20": 0.0, "s30": 0.0, "e10": 0.0, "e12": 0.0, "e20": 0.0, "e30": 0.0, "printed": 0.3} | values


def case(label, design="d", **values):
    return {"label": label, "design": design, "per_hex": [measure(**values)]}


CLEAR_GOOD = {"s20": 0.05, "s30": 0.1}
# Phần gần màu áo được màu khác bao quanh, lệch vừa (ΔE 10–20): vẫn là rõ Hợp.
ENCLOSED = {"s10": 0.1, "s20": 0.35, "s30": 0.6}
# Cũng được bao quanh nhưng một phần ba phần in trùng hẳn màu áo: v4 nhận, v4.1 gửi GPT.
ENCLOSED_SAME_COLOUR = {"s10": 0.33, "s20": 0.35, "s30": 0.6}
LOST = {"s10": 0.9, "s20": 0.9, "s30": 0.9, "e10": 0.9, "e12": 0.9, "e20": 0.9, "e30": 0.9}
SMALL_FAINT = {"s20": 1.0, "s30": 1.0, "e20": 1.0, "e30": 1.0, "printed": 0.02}


class ZoneTest(unittest.TestCase):
    def test_enclosed_parts_far_enough_from_the_shirt_are_still_accepted(self):
        self.assertEqual(rule_v4_1.zone([measure(**ENCLOSED)]), rule_v2.ACCEPT)
        self.assertEqual(rule_v4_1.zone([measure(**ENCLOSED | {"s10": rule_v4_1.ACCEPT_ENCLOSED["s10"]})]), rule_v2.ACCEPT)

    def test_too_much_print_in_the_shirt_colour_goes_to_gpt_even_when_enclosed(self):
        self.assertEqual(rule_v4.zone([measure(**ENCLOSED_SAME_COLOUR)]), rule_v2.ACCEPT)
        self.assertEqual(rule_v4_1.zone([measure(**ENCLOSED_SAME_COLOUR)]), rule_v2.ASK)
        self.assertEqual(rule_v4_1.zone([measure(**ENCLOSED | {"s10": 0.151})]), rule_v2.ASK)

    def test_every_hex_code_must_stay_under_the_new_limit(self):
        self.assertEqual(rule_v4_1.zone([measure(**ENCLOSED), measure(**ENCLOSED_SAME_COLOUR)]), rule_v2.ASK)

    def test_other_rows_are_the_same_as_v4(self):
        self.assertEqual(rule_v4_1.zone([measure(s10=0.05, s20=0.2, s30=0.4, e20=0.2, e30=0.4)]), rule_v2.ACCEPT)
        self.assertEqual(rule_v4_1.zone([measure(**LOST)]), rule_v2.REJECT)
        self.assertEqual(rule_v4_1.zone([measure(**SMALL_FAINT)]), rule_v2.REJECT)
        self.assertEqual(rule_v4_1.zone([measure(**ENCLOSED | {"s20": 0.41})]), rule_v2.ASK)


class PickTest(unittest.TestCase):
    BRANCH = {"e20": 0.01, "e30": 0.05, "s20": 0.4}

    def test_limit_keeps_the_margin_below_enclosed_cases_that_are_not_sold(self):
        cases = [case("hop", **ENCLOSED | {"s10": 0.12}), case("hop", **ENCLOSED | {"s10": 0.18}),
                 case("can_nhac", s10=0.37, s20=0.55, s30=0.6), case("khong_hop", **LOST)]
        self.assertEqual(rule_v4_1.pick_same_colour(cases, self.BRANCH), 0.15)

    def test_cases_with_exposed_blobs_do_not_decide_the_limit(self):
        cases = [case("hop", **ENCLOSED), case("hop", **ENCLOSED | {"s10": 0.28}),
                 case("khong_hop", s10=0.25, s20=0.9, s30=0.9, e20=0.5, e30=0.5)]
        self.assertEqual(rule_v4_1.pick_same_colour(cases, self.BRANCH), max(rule_v4_1.SAME_COLOUR_GRID))

    def test_ties_keep_the_stricter_limit(self):
        cases = [case("hop", **CLEAR_GOOD), case("khong_hop", **LOST)]
        self.assertEqual(rule_v4_1.pick_same_colour(cases, self.BRANCH), min(rule_v4_1.SAME_COLOUR_GRID))

    def test_fails_loudly_when_no_limit_is_safe(self):
        cases = [case("hop", **ENCLOSED)] + [case("can_nhac", s10=limit * 1.5, s20=0.6)
                                              for limit in rule_v4_1.SAME_COLOUR_GRID]
        with self.assertRaises(ValueError):
            rule_v4_1.pick_same_colour(cases, self.BRANCH)

    def test_cross_validation_scores_each_case_once_per_split(self):
        cases = [case("hop", design=f"g{n}", **CLEAR_GOOD) for n in range(30)]
        cases += [case("hop", design=f"e{n}", **ENCLOSED) for n in range(30)]
        cases += [case("can_nhac", design=f"c{n}", s10=0.37, s20=0.55, s30=0.6) for n in range(15)]
        cases += [case("khong_hop", design=f"b{n}", **LOST) for n in range(15)]
        cases += [case("khong_hop", design=f"s{n}", **SMALL_FAINT) for n in range(15)]
        totals, _ = rule_v4_1.cross_validate(cases, seeds=2)
        self.assertEqual(sum(totals.values()), 2 * len(cases))
        self.assertEqual(totals["hop", rule_v2.ACCEPT], 2 * 60)
        self.assertEqual(totals["can_nhac", rule_v2.ASK], 2 * 15)
        self.assertEqual(totals["khong_hop", rule_v2.REJECT], 2 * 30)


if __name__ == "__main__":
    unittest.main()
