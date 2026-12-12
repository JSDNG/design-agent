"""Test chọn cặp cho bộ test mới trace-v0.5 (training/backtracking/new_trace.py)."""

import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from training.backtracking import new_trace  # noqa: E402


def candidate(design, hex_value, close):
    return {"design_id": design, "color_hex": hex_value, "color_name": hex_value, "product_style": "G5000",
            "local_path": f"data/designs/{design}.png", "close": close}


class GroupTest(unittest.TestCase):
    def test_groups_by_the_share_of_print_close_to_the_shirt(self):
        self.assertEqual(new_trace.group_of(0.8), "nguy")
        self.assertEqual(new_trace.group_of(0.3), "giua")
        self.assertEqual(new_trace.group_of(0.01), "ro")
        self.assertIsNone(new_trace.group_of(0.1))


class SelectTest(unittest.TestCase):
    def test_fills_quotas_with_each_design_once_and_caps_each_hex(self):
        candidates = [candidate(f"d{n}", f"#00000{n % 3}", close) for n in range(30) for close in (0.9, 0.3, 0.01)]
        picked = new_trace.select(candidates, {"nguy": 4, "giua": 3, "ro": 2}, max_per_hex=4)
        self.assertEqual(len(picked), 9)
        self.assertEqual(len({p["design_id"] for p in picked}), 9)
        by_hex = {}
        for p in picked:
            by_hex[p["color_hex"]] = by_hex.get(p["color_hex"], 0) + 1
        self.assertLessEqual(max(by_hex.values()), 4)
        self.assertEqual([p["pair_id"] for p in picked][:2], ["t5-001", "t5-002"])

    def test_pairs_carry_no_measure_or_group(self):
        picked = new_trace.select([candidate("d1", "#000000", 0.9)], {"nguy": 1}, max_per_hex=2)
        self.assertEqual(set(picked[0]) & {"close", "group"}, set())

    def test_same_input_gives_same_pairs(self):
        candidates = [candidate(f"d{n}", f"#00000{n % 5}", 0.9) for n in range(20)]
        self.assertEqual(new_trace.select(candidates, {"nguy": 5}, 3), new_trace.select(candidates[::-1], {"nguy": 5}, 3))


if __name__ == "__main__":
    unittest.main()
