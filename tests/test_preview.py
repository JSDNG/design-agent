"""Luật mặc định là luật đang chạy; ảnh ghép gửi GPT đặt design giữa nền màu áo."""

import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from agents.color_classifier import decision, preview  # noqa: E402

class DefaultRulesTest(unittest.TestCase):
    def test_default_rules_are_v4_2(self):
        self.assertEqual(decision.load_rules()["version"], "v4.2")


class PreviewTest(unittest.TestCase):
    def test_design_is_centred_on_a_square_of_the_shirt_colour(self):
        with tempfile.TemporaryDirectory() as folder:
            pixels = np.zeros((50, 100, 4), dtype=np.uint8)
            pixels[10:40, 10:90] = (255, 255, 255, 255)
            design = Path(folder) / "design.png"
            Image.fromarray(pixels, "RGBA").save(design)
            out = preview.compose(design, "#000000", Path(folder) / "out" / "black.png")
            image = Image.open(out)
            self.assertEqual(image.size, (preview.IMAGE_SIDE, preview.IMAGE_SIDE))
            self.assertEqual(image.getpixel((0, 0)), (0, 0, 0))
            self.assertEqual(image.getpixel((preview.IMAGE_SIDE // 2, preview.IMAGE_SIDE // 2)), (255, 255, 255))


if __name__ == "__main__":
    unittest.main()
