"""Test bộ mockup trơn của agent (agents/color_classifier/mockup.py): GPT chỉ xem design trên mockup, không ảnh phẳng."""

import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agents.color_classifier import mockup  # noqa: E402

HEADER = "style_code,color_name,file,side,image_width,image_height,print_x,print_y,print_width,print_height\n"


def shirt(path, rgb):
    """Ảnh áo trơn 100 × 100, nền trong suốt quanh thân áo."""
    pixels = np.zeros((100, 100, 4), dtype=np.uint8)
    pixels[10:90, 20:80] = (*rgb, 255)
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(pixels, "RGBA").save(path)


def table(folder):
    images = Path(folder) / "mockups"
    shirt(images / "g/royal-blue-front.png", (34, 77, 143))
    shirt(images / "g/black-front.png", (0, 0, 0))
    csv = Path(folder) / "mockups.csv"
    csv.write_text(HEADER + "G5000,ROYAL BLUE,g/royal-blue-front.png,front,100,100,30,20,40,50\n"
                   "G5000,BLACK,g/black-front.png,front,100,100,30,20,40,50\n"
                   "G5000,BLACK,g/black-back.png,back,100,100,30,20,40,50\n"
                   "G18500,NAVY,h/navy-front.png,front,100,100,30,20,40,50\n", encoding="utf-8")
    return mockup.load_set({"ROYAL BLUE": ["#224d8f"], "BLACK": ["#000000"]}, csv, images)


class MockupSetTest(unittest.TestCase):
    def test_only_front_mockups_of_the_set_style_are_loaded(self):
        with tempfile.TemporaryDirectory() as folder:
            found = table(folder)
        self.assertEqual(set(found.mockups), {"ROYAL BLUE", "BLACK"})
        self.assertEqual(found.mockups["BLACK"].box, (30, 20, 40, 50))

    def test_same_colour_name_uses_its_own_mockup(self):
        with tempfile.TemporaryDirectory() as folder:
            found = table(folder)
        self.assertEqual(found.find("BLACK", "#000000").path.name, "black-front.png")

    def test_other_name_with_the_same_fabric_colour_shares_the_mockup(self):
        with tempfile.TemporaryDirectory() as folder:
            found = table(folder)
        self.assertEqual(found.find("ROYAL", "#224d8f").path.name, "royal-blue-front.png")

    def test_colour_without_a_close_mockup_gets_none_never_a_flat_image(self):
        with tempfile.TemporaryDirectory() as folder:
            found = table(folder)
        self.assertIsNone(found.find("HEATHER DEEP ROYAL", "#1d4f91"))  # ΔE 1,1 so với ROYAL BLUE
        self.assertIsNone(found.find("SAFETY GREEN", "#c6d219"))

    def test_same_name_with_a_different_hex_is_not_trusted(self):
        with tempfile.TemporaryDirectory() as folder:
            found = table(folder)
        self.assertIsNone(found.find("BLACK", "#3a3a3a"))


class ComposeTest(unittest.TestCase):
    def test_design_is_placed_inside_the_print_area_on_a_white_background(self):
        with tempfile.TemporaryDirectory() as folder:
            found = table(folder)
            pixels = np.zeros((50, 40, 4), dtype=np.uint8)
            pixels[:, :] = (255, 255, 255, 255)
            design = Path(folder) / "design.png"
            Image.fromarray(pixels, "RGBA").save(design)
            out = mockup.compose(design, found.mockups["BLACK"], Path(folder) / "out" / "black.png")
            image = Image.open(out).convert("RGB")
            self.assertEqual(image.getpixel((0, 0)), (255, 255, 255))     # ngoài áo: nền trắng
            self.assertEqual(image.getpixel((25, 15)), (0, 0, 0))        # thân áo ngoài vùng in
            self.assertEqual(image.getpixel((50, 45)), (255, 255, 255))  # design trong vùng in


if __name__ == "__main__":
    unittest.main()
