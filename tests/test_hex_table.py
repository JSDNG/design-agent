"""Test tra hex và tone theo loại áo từ bảng màu chuẩn (training/datasets/hex_table.py)."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "training/datasets")]

import hex_table  # noqa: E402
import standard_colors  # noqa: E402

RECORDS = [
    {"style_code": "G5000", "product_type": "TSHIRT", "color_code": "BLACK_GD", "color_name": "BLACK", "hex": "#25282a"},
    {"style_code": "G5000", "product_type": "TSHIRT", "color_code": "WHITE_GD", "color_name": "WHITE", "hex": "#ffffff"},
    {"style_code": "G5000B", "product_type": "YOUTH TSHIRT", "color_code": "WHITE_GD", "color_name": "WHITE",
     "hex": "#ffffff"},
    {"style_code": "G18500B", "product_type": "YOUTH HOODIE", "color_code": "WHITE_GD", "color_name": "WHITE",
     "hex": "#25282a"},
]


class HexTableTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name) / "gildan.csv"
        standard_colors.write_snapshot(RECORDS, path)
        self.sources = (standard_colors.Source("Gildan", path),)

    def test_reads_only_the_product_style_codes(self):
        self.assertEqual(hex_table.load("T-Shirt", self.sources), {"BLACK": ["#25282a"], "WHITE": ["#ffffff"]})

    def test_product_without_standard_table_has_no_colour(self):
        self.assertEqual(hex_table.load("Comfort Colors Tee", self.sources), {})

    def test_tones_are_computed_from_hex(self):
        self.assertEqual(hex_table.load_tones("T-Shirt", self.sources), {"BLACK": "dark", "WHITE": "light"})

    def test_style_codes_with_disagreeing_tones_give_all(self):
        self.assertEqual(hex_table.load_tones("Youth", self.sources), {"WHITE": "all"})

    def test_style_code_reads_that_code_only(self):
        self.assertEqual(hex_table.load("G18500B", self.sources), {"WHITE": ["#25282a"]})

    def test_scope_is_every_style_code_and_colour_of_the_standard(self):
        self.assertEqual(hex_table.scope(self.sources),
                         {("G5000", "BLACK"), ("G5000", "WHITE"), ("G5000B", "WHITE"), ("G18500B", "WHITE")})

    def test_real_scope_covers_the_whole_standard_table(self):
        self.assertEqual(len(hex_table.scope()), len(standard_colors.read_rows()))
        self.assertIn(("G5000L", "BLACK"), hex_table.scope())

    def test_real_table_has_every_style_in_the_mapping(self):
        for style in standard_colors.PRODUCT_STYLES:
            self.assertTrue(hex_table.load(style), style)
        self.assertEqual(hex_table.hexes("Loại áo lạ", "BLACK"), [])
        self.assertEqual(hex_table.hexes("Comfort Colors Tee", "BLACK"), hex_table.hexes("C1717", "BLACK"))
        self.assertEqual(len(standard_colors.load()["C1717"]), 56)
        self.assertEqual(hex_table.tone("T-Shirt", "PEPPER"), "")


if __name__ == "__main__":
    unittest.main()
