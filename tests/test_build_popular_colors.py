"""Test phân nhóm kiểu áo và tổng hợp của training/datasets/build_popular_colors.py."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "training/datasets"))

import build_popular_colors as builder  # noqa: E402


class StyleGroupTest(unittest.TestCase):
    def assert_group(self, name, expected):
        self.assertEqual(builder.style_group("NULL", name), expected, name)

    def test_rabbit_skins_brand_is_apparel(self):
        self.assert_group(
            "Toddler Fine Jersey Tee - 3321 Rabbit Skins - Toddler Fine Jersey Tee - 3321",
            "Toddler/Infant tee")

    def test_non_apparel_is_excluded(self):
        for name in ("Credit Card Skin", "Washed Hat", "Greeting Card",
                     "Infant Rib Bodysuit - 4400 Rabbit Skins - Infant Baby Rib Bodysuit - 4400"):
            self.assert_group(name, None)

    def test_hooded_sweatshirt_is_hoodie(self):
        self.assert_group("Gildan 18500 (US) - Heavy Blend Hooded Sweatshirt (DTF)",
                          "Gildan 18500 / Hoodie")

    def test_neighbouring_groups_keep_their_group(self):
        self.assert_group("Gildan 18000 Unisex Heavy Blend Crewneck Sweatshirt",
                          "Gildan 18000 / Sweatshirt")
        self.assert_group("Gildan SF500 - Unisex Midweight Softstyle Fleece Hoodie",
                          "Gildan SF fleece")
        self.assert_group("YOUTH HOODIE G18500B", "Gildan 18500B / Youth hoodie")


class SummarizeTest(unittest.TestCase):
    def test_unrecognised_style_is_not_counted_as_apparel(self):
        totals = {"Gildan 5000 tee": {"BLACK": 400}, builder.OTHER: {"WHITE": 9},
                  "Long sleeve": {"BLACK": 5}}
        summary = builder.summarize(totals)
        self.assertEqual(summary.apparel, 405)
        self.assertEqual(summary.unrecognised, 9)
        self.assertEqual(summary.small_groups, {"Long sleeve": 5})
        self.assertEqual(list(summary.listed), ["Gildan 5000 tee"])


class HexCellTest(unittest.TestCase):
    def test_standard_hex_shows_value_and_style_codes(self):
        self.assertEqual(builder.hex_cells({"BLACK": ["#25282a"]}, "BLACK", ["G5000B", "G18500B"]),
                         ("#25282a", "G5000B, G18500B"))

    def test_colour_missing_from_the_standard_says_so(self):
        self.assertEqual(builder.hex_cells({}, "PEPPER", []), ("chưa có", "—"))

if __name__ == "__main__":
    unittest.main()
