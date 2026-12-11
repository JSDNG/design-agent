"""Test luật v4 ba vùng: hai nhánh rõ Hợp, hai nhánh rõ Không hợp, tự chọn mốc có lề an toàn và kiểm chéo."""

import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from training.backtracking import rule_v2, rule_v4  # noqa: E402


def measure(**values):
    return {"s10": 0.0, "s20": 0.0, "s30": 0.0, "e10": 0.0, "e12": 0.0, "e20": 0.0, "e30": 0.0, "printed": 0.3} | values


def case(label, design="d", **values):
    return {"label": label, "design": design, "per_hex": [measure(**values)]}


CLEAR_GOOD = {"s20": 0.05, "s30": 0.1}
# Phần phụ trùng màu áo nhưng nằm trong khung màu khác: chìm nhiều theo diện tích, không có mảng nào lộ ra áo.
ENCLOSED = {"s10": 0.3, "s20": 0.35, "s30": 0.6}
LOST = {"s10": 0.9, "s20": 0.9, "s30": 0.9, "e10": 0.9, "e12": 0.9, "e20": 0.9, "e30": 0.9}
# Design nhỏ, gần toàn bộ phần in lệch vừa so với áo (ΔE 12–30) và đứng trơ trên nền áo.
SMALL_FAINT = {"s20": 1.0, "s30": 1.0, "e20": 1.0, "e30": 1.0, "printed": 0.02}


class AcceptTest(unittest.TestCase):
    def test_v3_branch_still_accepts(self):
        self.assertEqual(rule_v4.zone([measure(s10=0.05, s20=0.2, s30=0.4, e20=0.2, e30=0.4)]), rule_v2.ACCEPT)

    def test_enclosed_submerged_parts_are_accepted_by_the_second_branch(self):
        self.assertEqual(rule_v4.zone([measure(**ENCLOSED)]), rule_v2.ACCEPT)
        self.assertEqual(rule_v4.zone([measure(s20=0.4, s30=1.0, e20=0.01, e30=0.05)]), rule_v2.ACCEPT)

    def test_each_limit_of_the_second_branch_can_block_on_its_own(self):
        self.assertEqual(rule_v4.zone([measure(**ENCLOSED | {"e20": 0.011})]), rule_v2.ASK)
        self.assertEqual(rule_v4.zone([measure(**ENCLOSED | {"e30": 0.051})]), rule_v2.ASK)
        self.assertEqual(rule_v4.zone([measure(**ENCLOSED | {"s20": 0.41})]), rule_v2.ASK)

    def test_one_branch_must_hold_for_every_hex_code(self):
        first_only = measure(s10=0.05, s20=0.2, s30=0.4, e20=0.2, e30=0.4)
        self.assertEqual(rule_v4.zone([first_only, measure(**ENCLOSED)]), rule_v2.ASK)
        self.assertEqual(rule_v4.zone([measure(**ENCLOSED), measure(**ENCLOSED)]), rule_v2.ACCEPT)


class RejectTest(unittest.TestCase):
    def test_v3_branch_still_rejects(self):
        self.assertEqual(rule_v4.zone([measure(**LOST)]), rule_v2.REJECT)
        self.assertEqual(rule_v4.reject_reason([measure(**LOST)]), "chim_net_chinh")

    def test_small_design_close_to_the_shirt_everywhere_is_rejected(self):
        self.assertEqual(rule_v4.zone([measure(**SMALL_FAINT)]), rule_v2.REJECT)
        self.assertEqual(rule_v4.reject_reason([measure(**SMALL_FAINT)]), "mau_gan_trung_mau_ao")
        edge = measure(**SMALL_FAINT | {"printed": 0.03, "e30": 0.9})
        self.assertEqual(rule_v4.zone([edge]), rule_v2.REJECT)

    def test_large_tone_on_tone_design_goes_to_gpt(self):
        self.assertEqual(rule_v4.zone([measure(**SMALL_FAINT | {"printed": 0.031})]), rule_v2.ASK)
        self.assertEqual(rule_v4.zone([measure(**SMALL_FAINT | {"e30": 0.89})]), rule_v2.ASK)
        self.assertIsNone(rule_v4.reject_reason([measure(**SMALL_FAINT | {"printed": 0.2})]))

    def test_hex_codes_that_disagree_go_to_gpt(self):
        self.assertEqual(rule_v4.zone([measure(**SMALL_FAINT), measure(**SMALL_FAINT | {"e30": 0.5})]), rule_v2.ASK)
        self.assertEqual(rule_v4.zone([measure(**LOST), measure(**CLEAR_GOOD)]), rule_v2.ASK)


class PickTest(unittest.TestCase):
    def test_second_branch_keeps_the_margin_and_takes_no_borderline_case(self):
        cases = [case("hop", **CLEAR_GOOD), case("hop", **ENCLOSED), case("hop", s20=0.45, s30=0.6),
                 case("can_nhac", s20=0.45, s30=0.5), case("khong_hop", s10=0.17, s20=0.9, s30=0.9)]
        branch = rule_v4.pick_enclosed(cases)
        self.assertEqual(branch["s20"], 0.4)
        self.assertGreaterEqual(rule_v4.branch_distance(cases[-1]["per_hex"], branch), rule_v4.ACCEPT_MARGIN)
        self.assertGreater(rule_v4.branch_distance(cases[3]["per_hex"], branch), 1)

    def test_second_branch_fails_loudly_when_no_cut_is_safe(self):
        with self.assertRaises(ValueError):
            rule_v4.pick_enclosed([case("hop", **ENCLOSED), case("khong_hop", **CLEAR_GOOD)])

    def test_small_reject_stays_clear_of_small_sold_designs(self):
        cases = [case("hop", printed=0.02, e30=0.1), case("hop", printed=0.04, e30=0.7),
                 case("khong_hop", **SMALL_FAINT | {"printed": 0.025}),
                 case("khong_hop", **SMALL_FAINT | {"printed": 0.045})]
        self.assertEqual(rule_v4.pick_small(cases), {"printed": 0.03, "e30": 0.9})

    def test_cross_validation_scores_each_case_once_per_split(self):
        cases = [case("hop", design=f"g{n}", **CLEAR_GOOD) for n in range(30)]
        cases += [case("hop", design=f"e{n}", **ENCLOSED) for n in range(30)]
        cases += [case("khong_hop", design=f"b{n}", **LOST) for n in range(15)]
        cases += [case("khong_hop", design=f"s{n}", **SMALL_FAINT) for n in range(15)]
        totals, _ = rule_v4.cross_validate(cases, seeds=2)
        self.assertEqual(sum(totals.values()), 2 * len(cases))
        self.assertEqual(totals["khong_hop", rule_v2.ACCEPT], 0)
        self.assertEqual(totals["hop", rule_v2.REJECT], 0)
        self.assertEqual(totals["hop", rule_v2.ACCEPT], 2 * 60)
        self.assertEqual(totals["khong_hop", rule_v2.REJECT], 2 * 30)


if __name__ == "__main__":
    unittest.main()
