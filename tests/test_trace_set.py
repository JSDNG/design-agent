"""Test bộ trace cố định và phần dữ liệu tìm ngưỡng."""

import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from training.backtracking import trace_set  # noqa: E402


def case(design, color, label):
    return {"design_id": design, "color_name": color, "label": label}


CASES = ([case(f"n{i}", "BLACK", "khong_hop") for i in range(6)] + [case("c1", "BLACK", "can_nhac")]
         + [case(d, "WHITE", "hop") for d in ("zz", "n0", "n1", "c1")])


class SelectTest(unittest.TestCase):
    def test_meets_quota_preferring_designs_already_held_out(self):
        picked = trace_set.select(CASES, {"can_nhac": 1, "khong_hop": 2, "hop": 3})
        self.assertEqual(sorted(c["label"] for c in picked), ["can_nhac"] + ["hop"] * 3 + ["khong_hop"] * 2)
        hop_designs = {c["design_id"] for c in picked if c["label"] == "hop"}
        self.assertNotIn("zz", hop_designs)

    def test_takes_what_exists_when_short(self):
        self.assertEqual(len(trace_set.select(CASES, {"can_nhac": 5})), 1)

    def test_development_pairs_never_share_a_design_with_trace(self):
        trace = [case("n0", "BLACK", "khong_hop")]
        rest = trace_set.without_designs([case("n0", "RED", "hop"), case("n1", "RED", "hop")], trace)
        self.assertEqual([c["design_id"] for c in rest], ["n1"])


class ZoneCutTest(unittest.TestCase):
    def test_picks_widest_zone_that_stays_precise(self):
        values, positive = [0.9, 0.8, 0.7, 0.2, 0.1], [True, True, True, False, True]
        self.assertEqual(trace_set.zone_cut(values, positive, above=True, precision=0.85), 0.7)
        self.assertIsNone(trace_set.zone_cut([0.9], [False], above=True, precision=0.85))


if __name__ == "__main__":
    unittest.main()
