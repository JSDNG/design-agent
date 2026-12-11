"""Test luật v3 ba vùng: phân vùng, tự chọn mốc có lề an toàn và kiểm chéo theo design."""

import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from training.backtracking import rule_v2, rule_v3  # noqa: E402


def measure(s10=0.0, s20=0.0, s30=0.0, e10=0.0, e12=0.0):
    return {"s10": s10, "s20": s20, "s30": s30, "e10": e10, "e12": e12}


def case(label, design="d", **values):
    return {"label": label, "design": design, "per_hex": [measure(**values)]}


CLEAR_GOOD = {"s10": 0.0, "s20": 0.05, "s30": 0.1}
CLEAR_BAD = {"s10": 0.9, "s20": 0.9, "s30": 0.9, "e10": 0.9, "e12": 0.9}


class ZoneTest(unittest.TestCase):
    def test_three_zones(self):
        self.assertEqual(rule_v3.zone([measure(**CLEAR_GOOD)]), rule_v2.ACCEPT)
        self.assertEqual(rule_v3.zone([measure(**CLEAR_BAD)]), rule_v2.REJECT)
        self.assertEqual(rule_v3.zone([measure(s20=0.5, s30=0.6)]), rule_v2.ASK)

    def test_each_accept_limit_can_block_on_its_own(self):
        self.assertEqual(rule_v3.zone([measure(s10=0.06, s20=0.06, s30=0.06)]), rule_v2.ASK)
        self.assertEqual(rule_v3.zone([measure(s20=0.21, s30=0.21)]), rule_v2.ASK)
        self.assertEqual(rule_v3.zone([measure(s30=0.41)]), rule_v2.ASK)

    def test_boundaries_are_inclusive(self):
        self.assertEqual(rule_v3.zone([measure(s10=0.05, s20=0.2, s30=0.4)]), rule_v2.ACCEPT)
        self.assertEqual(rule_v3.zone([measure(s10=1, s20=1, s30=1, e12=rule_v3.REJECT_EXPOSED)]), rule_v2.REJECT)

    def test_hex_codes_that_disagree_go_to_gpt(self):
        self.assertEqual(rule_v3.zone([measure(**CLEAR_GOOD), measure(s20=0.6, s30=0.6)]), rule_v2.ASK)
        self.assertEqual(rule_v3.zone([measure(**CLEAR_BAD), measure(s10=0.9, s20=0.9, s30=0.9, e12=0.1)]), rule_v2.ASK)


class PickTest(unittest.TestCase):
    def test_accept_keeps_the_margin_from_the_nearest_reject(self):
        cases = [case("hop", **CLEAR_GOOD), case("hop", s10=0.04, s20=0.18, s30=0.35),
                 case("khong_hop", s10=0.17, s20=0.2, s30=0.57)]
        accept = rule_v3.pick_accept(cases)
        self.assertGreaterEqual(rule_v3.accept_distance(cases[2]["per_hex"], accept), rule_v3.ACCEPT_MARGIN)
        self.assertEqual(accept["s10"], 0.05)

    def test_accept_fails_loudly_when_no_cut_is_safe(self):
        with self.assertRaises(ValueError):
            rule_v3.pick_accept([case("hop", **CLEAR_GOOD), case("khong_hop", **CLEAR_GOOD)])

    def test_reject_prefers_the_cut_that_catches_more_and_stays_clear_of_sold_pairs(self):
        cases = [case("hop", e10=0.03, e12=0.25), case("khong_hop", e10=0.1, e12=0.6),
                 case("khong_hop", e10=0.9, e12=0.9)]
        self.assertEqual(rule_v3.pick_reject(cases), ("e12", 0.5))

    def test_cross_validation_scores_each_case_once_per_split(self):
        cases = [case("hop", design=f"g{n}", **CLEAR_GOOD) for n in range(30)]
        cases += [case("khong_hop", design=f"b{n}", **CLEAR_BAD) for n in range(15)]
        totals, _ = rule_v3.cross_validate(cases, seeds=2)
        self.assertEqual(sum(totals.values()), 2 * len(cases))
        self.assertEqual(totals["khong_hop", rule_v2.ACCEPT], 0)
        self.assertEqual(totals["hop", rule_v2.REJECT], 0)


if __name__ == "__main__":
    unittest.main()
