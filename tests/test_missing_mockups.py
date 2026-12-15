"""Test danh sách màu chưa có mockup trơn (tools/missing_mockups.py)."""

import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agents.color_classifier import mockup  # noqa: E402
from tools import missing_mockups  # noqa: E402

MOCKUPS = mockup.MockupSet({"ROYAL BLUE": mockup.Mockup(Path("r.png"), (0, 0, 1, 1)),
                            "BLACK": mockup.Mockup(Path("b.png"), (0, 0, 1, 1))},
                           {"ROYAL BLUE": "#224d8f", "BLACK": "#000000"})
REFERENCES = {"G5000": {"ROYAL BLUE": ["#224d8f"], "BLACK": ["#000000"]},
              "G18500": {"ROYAL": ["#224d8f"], "ORCHID": ["#c5b4e3"], "BLACK": ["#000000"]},
              "G5000B": {"SAFETY GREEN": ["#c6d219"], "BLACK": ["#1a1a1a"]}}
SCOPE = {(style, name) for style, colours in REFERENCES.items() for name in colours}


class MissingTest(unittest.TestCase):
    def test_lists_colours_without_own_or_shared_mockup_with_styles_and_nearest(self):
        rows = missing_mockups.missing(SCOPE, REFERENCES.get, MOCKUPS, {("G18500", "ORCHID")})
        self.assertEqual([(r["name"], r["styles"], r["bestseller"]) for r in rows],
                         [("BLACK", ["G5000B"], False), ("ORCHID", ["G18500"], True), ("SAFETY GREEN", ["G5000B"], False)])
        self.assertIn(rows[1]["nearest"], MOCKUPS.hexes)

    def test_page_puts_bestsellers_first(self):
        rows = missing_mockups.missing(SCOPE, REFERENCES.get, MOCKUPS, {("G5000B", "SAFETY GREEN")})
        text = missing_mockups.render(rows)
        self.assertIn("Tổng: 3 màu; thuộc nhóm bán chạy: 1.", text)
        self.assertLess(text.index("| SAFETY GREEN"), text.index("| ORCHID"))


if __name__ == "__main__":
    unittest.main()
