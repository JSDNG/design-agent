"""Test đọc file gốc (training/datasets/base_source.py)."""

import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "training/datasets"))

import base_source as base  # noqa: E402


def row(**changes):
    values = {"shirt_type": "Hoodie", "color_norm": "forest", "design_front": "front",
              "design_back": "NULL", "qty_ff": "2"}
    return values | changes


class FrontOnlyOrdersTest(unittest.TestCase):
    def test_merges_color_spellings_and_skips_back_prints(self):
        rows = [row(), row(color_norm="forest green", qty_ff="1"),
                row(design_back="back", qty_ff="9"), row(design_front="NULL", qty_ff="9")]
        orders = base.front_only_orders(rows, lambda name: "FOREST GREEN")
        self.assertEqual(orders, {("front", "Hoodie", "FOREST GREEN"): 3})


if __name__ == "__main__":
    unittest.main()
