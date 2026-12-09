"""Test tool đo design trên màu áo (Bước A)."""

import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import measure_design  # noqa: E402
from tools.contrast_analysis import metrics  # noqa: E402
from tools.image_analysis import load_design  # noqa: E402

BLACK, WHITE = (0, 0, 0, 255), (255, 255, 255, 255)
CLEAR = (255, 0, 0, 0)


def canvas(*pixels):
    return np.array([pixels], dtype=np.uint8)


class ShirtTest(unittest.TestCase):
    def test_same_color_as_shirt_is_fully_submerged(self):
        result = metrics.on_shirt(canvas(BLACK, BLACK), "#000000")
        self.assertEqual(set(result["submerged"].values()), {1.0})

    def test_ratio_counts_only_printed_pixels(self):
        result = metrics.on_shirt(canvas(BLACK, WHITE, CLEAR, CLEAR), "#000000")
        self.assertAlmostEqual(result["submerged"]["10"], 0.5)

    def test_semi_transparent_pixel_is_blended_over_shirt(self):
        faint = (255, 255, 255, 20)
        self.assertEqual(metrics.on_shirt(canvas(faint), "#000000")["submerged"]["10"], 1.0)

    def test_close_lightness_catches_hue_only_difference(self):
        # Xanh lá và đỏ khác màu rõ nhưng gần như cùng độ sáng.
        result = metrics.on_shirt(canvas((0, 128, 0, 255)), "#d01010")
        self.assertEqual(result["submerged"]["20"], 0.0)
        self.assertEqual(result["lightness_close"], 1.0)

    def test_empty_design_is_rejected(self):
        with self.assertRaises(ValueError):
            metrics.on_shirt(canvas(CLEAR), "#000000")


class DesignTest(unittest.TestCase):
    def test_solid_rectangle_fills_its_bounding_box(self):
        self.assertEqual(metrics.describe(canvas(BLACK, BLACK, CLEAR))["opaque_bbox_ratio"], 1.0)
        self.assertAlmostEqual(metrics.describe(canvas(BLACK, CLEAR, BLACK))["opaque_bbox_ratio"], 2 / 3, places=3)

    def test_palette_is_sorted_by_share(self):
        palette = metrics.describe(canvas(WHITE, BLACK, BLACK, BLACK))["palette"]
        self.assertEqual(palette, [{"hex": "#000000", "share": 0.75}, {"hex": "#ffffff", "share": 0.25}])


class LoadTest(unittest.TestCase):
    def test_converts_to_rgba_and_limits_size(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "a.png"
            Image.new("P", (3000, 1500)).save(path)
            self.assertEqual(load_design.load_rgba(path).shape, (512, 1024, 4))


class ManualRunTest(unittest.TestCase):
    SCOPE = {("Hoodie", "BLACK")}
    HEXES = {"BLACK": ["#000000", "#212322"]}

    def run_with(self, style, color):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "a.png"
            Image.new("RGBA", (4, 4), WHITE).save(path)
            return measure_design.run(path, style, [color], self.SCOPE, self.HEXES)

    def test_measures_every_hex_and_applies_rules(self):
        result = self.run_with("Hoodie", "black")
        self.assertEqual([h["hex"] for h in result["colors"][0]["result"]["metrics"]["per_hex"]], ["#000000", "#212322"])
        self.assertEqual(result["colors"][0]["result"]["label"], "hop")

    def test_color_outside_best_seller_scope_is_rejected(self):
        with self.assertRaises(ValueError):
            self.run_with("Youth", "BLACK")


if __name__ == "__main__":
    unittest.main()
