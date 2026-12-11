"""Test điền tone màu áo và kiểu in."""

import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "training/datasets")]

from training.datasets import derive_attributes  # noqa: E402


class ApplyTest(unittest.TestCase):
    def test_color_tone_and_sleeve_print_method(self):
        samples = [{"design_id": "a", "product_style": "Hoodie", "color_name": "BLACK", "design_tone_source": "old"},
                   {"design_id": "b", "product_style": "Hoodie", "color_name": "SAND", "print_method": None}]
        tones = {("Hoodie", "BLACK"): "dark", ("Hoodie", "SAND"): "light"}
        first, second = derive_attributes.apply(samples, lambda style, color: tones[style, color], {"a"})
        self.assertEqual((first["color_tone"], first["print_method"], first["design_tone"]), ("dark", "DTF", None))
        self.assertNotIn("design_tone_source", first)
        self.assertEqual((second["color_tone"], second["print_method"], second["team"]), ("light", "DTG", "dragon"))


if __name__ == "__main__":
    unittest.main()
