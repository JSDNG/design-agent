"""Test ghép design vào ảnh mockup áo trơn theo vùng in, và đọc bảng mockup chuẩn (configs/mockups.json)."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agents.color_classifier import mockup  # noqa: E402
from app.core import mockups  # noqa: E402

RED = (255, 0, 0, 255)
SHIRT = (20, 20, 20, 255)


def save(pixels, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.array(pixels, dtype=np.uint8), "RGBA").save(path)
    return path


def blank_shirt(path, size=(100, 100)):
    """Áo trơn màu tối giữa nền trong suốt, như ảnh mockup chuẩn."""
    pixels = np.zeros((size[1], size[0], 4), dtype=np.uint8)
    pixels[5:95, 10:90] = SHIRT
    return save(pixels, path)


class ComposeTest(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp())

    def design(self, width, height, box=None):
        pixels = np.zeros((height, width, 4), dtype=np.uint8)
        top, left, bottom, right = box or (0, 0, height, width)
        pixels[top:bottom, left:right] = RED
        return save(pixels, self.folder / "design.png")

    def test_design_fills_the_print_area_on_the_shirt(self):
        shirt = mockup.Mockup(blank_shirt(self.folder / "shirt.png"), (30, 20, 40, 48))
        out = mockup.compose(self.design(50, 60), shirt, self.folder / "out" / "a.png")
        image = np.array(Image.open(out).convert("RGB"))
        self.assertEqual(image.shape, (100, 100, 3))
        self.assertEqual(tuple(image[44, 50]), (255, 0, 0), "giữa vùng in là design")
        self.assertEqual(tuple(image[10, 50]), SHIRT[:3], "ngoài vùng in là áo")
        self.assertEqual(tuple(image[44, 25]), SHIRT[:3])

    def test_transparent_background_of_the_mockup_becomes_white(self):
        shirt = mockup.Mockup(blank_shirt(self.folder / "shirt.png"), (30, 20, 40, 48))
        image = np.array(Image.open(mockup.compose(self.design(50, 60), shirt, self.folder / "a.png")).convert("RGB"))
        self.assertEqual(tuple(image[1, 1]), (255, 255, 255))

    def test_small_artwork_keeps_its_place_on_the_print_canvas(self):
        # Logo túi áo ở góc trên phải của file in thì nằm góc trên phải vùng in, không bị kéo ra giữa.
        shirt = mockup.Mockup(blank_shirt(self.folder / "shirt.png"), (30, 20, 40, 48))
        design = self.design(50, 60, box=(0, 40, 10, 50))
        image = np.array(Image.open(mockup.compose(design, shirt, self.folder / "a.png")).convert("RGB"))
        self.assertEqual(tuple(image[22, 67]), (255, 0, 0))
        self.assertEqual(tuple(image[44, 50]), SHIRT[:3])

    def test_design_of_another_ratio_is_fitted_without_stretching(self):
        # File in vuông trong vùng in đứng: rộng vừa vùng in, đặt sát mép trên, giữa theo chiều ngang.
        shirt = mockup.Mockup(blank_shirt(self.folder / "shirt.png"), (30, 20, 40, 48))
        image = np.array(Image.open(mockup.compose(self.design(60, 60), shirt, self.folder / "a.png")).convert("RGB"))
        self.assertEqual(tuple(image[21, 50]), (255, 0, 0))
        self.assertEqual(tuple(image[62, 50]), SHIRT[:3], "phần dưới vùng in để trống")


class LoadTest(unittest.TestCase):
    TABLE = {"G5000": {"BLACK": "#25282a", "SPORT GREY": "#97999b", "WHITE": "#ffffff"}}

    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.images = self.root / "mockups"
        blank_shirt(self.images / "gildan-5000" / "black" / "black-front.png")
        blank_shirt(self.images / "gildan-5000" / "sport-grey" / "sport-grey-front.png")

    def config(self, **entry):
        base = {"folder": "gildan-5000", "file": "{slug}/{slug}-front.png", "side": "front",
                "image_size": [100, 100], "print_area": [30, 20, 40, 48]}
        path = self.root / "mockups.json"
        path.write_text(json.dumps({"source": "thử", "styles": {"G5000": {**base, **entry}}}), encoding="utf-8")
        return path

    def test_colours_with_an_image_get_a_mockup_with_the_shared_print_area(self):
        found = mockups.load(self.TABLE, self.images, self.config())
        self.assertEqual(sorted(found.mockups["G5000"]), ["BLACK", "SPORT GREY"])
        grey = found.mockups["G5000"]["SPORT GREY"]
        self.assertEqual(grey.path, self.images / "gildan-5000" / "sport-grey" / "sport-grey-front.png")
        self.assertEqual(grey.box, (30, 20, 40, 48))
        self.assertEqual(found.missing, {"G5000": ["WHITE"]})

    def test_missing_folder_means_no_mockup_not_an_error(self):
        found = mockups.load(self.TABLE, self.root / "khong-co", self.config())
        self.assertEqual(found.mockups, {})
        self.assertEqual(found.missing, {"G5000": ["BLACK", "SPORT GREY", "WHITE"]})

    def test_image_of_another_size_is_an_error(self):
        with self.assertRaisesRegex(ValueError, "black-front.png"):
            mockups.load(self.TABLE, self.images, self.config(image_size=[200, 200]))

    def test_print_area_outside_the_image_or_unknown_style_is_an_error(self):
        with self.assertRaisesRegex(ValueError, "vùng in"):
            mockups.load(self.TABLE, self.images, self.config(print_area=[80, 20, 40, 48]))
        with self.assertRaisesRegex(ValueError, "C1717"):
            mockups.load(self.TABLE, self.images, self._other_style())

    def _other_style(self):
        path = self.root / "other.json"
        path.write_text(json.dumps({"styles": {"C1717": {"folder": "x", "file": "{slug}.png", "side": "front",
                                                          "image_size": [1, 1], "print_area": [0, 0, 1, 1]}}}),
                        encoding="utf-8")
        return path

    def test_shipped_config_covers_gildan_5000_front(self):
        entry = mockups.read_config()["G5000"]
        self.assertEqual((entry["folder"], entry["side"]), ("gildan-5000", "front"))


if __name__ == "__main__":
    unittest.main()
