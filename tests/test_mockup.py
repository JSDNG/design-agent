"""Test ghép design vào ảnh mockup áo trơn theo vùng in, và đọc bảng mockup chuẩn (configs/mockups.csv)."""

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
    HEADER = "style_code,color_name,file,side,image_width,image_height,print_x,print_y,print_width,print_height,print_area_group,print_area_source\n"

    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.images = self.root / "mockups"
        blank_shirt(self.images / "gildan-5000" / "black-front.png")
        blank_shirt(self.images / "gildan-5000" / "sport-grey-front.png")

    def config(self, *rows):
        rows = rows or ("G5000,BLACK,gildan-5000/black-front.png,front,100,100,30,20,40,48,g-1,quy tắc",
                        "G5000,SPORT GREY,gildan-5000/sport-grey-front.png,front,100,100,31,22,40,48,g-1,nhập tay",
                        "G5000,WHITE,gildan-5000/white-front.png,front,100,100,30,20,40,48,g-1,quy tắc",
                        "G5000,BLACK,gildan-5000/black-back.png,back,100,100,30,20,40,48,g-2,quy tắc")
        path = self.root / "mockups.csv"
        path.write_text(self.HEADER + "\n".join(rows) + "\n", encoding="utf-8")
        return path

    def test_each_image_has_its_own_print_area_and_back_rows_are_ignored(self):
        found = mockups.load(self.TABLE, self.images, self.config())
        self.assertEqual(sorted(found.mockups["G5000"]), ["BLACK", "SPORT GREY"])
        black, grey = found.mockups["G5000"]["BLACK"], found.mockups["G5000"]["SPORT GREY"]
        self.assertEqual(black.path, self.images / "gildan-5000" / "black-front.png")
        self.assertEqual((black.box, grey.box), ((30, 20, 40, 48), (31, 22, 40, 48)))
        self.assertEqual(found.missing, {"G5000": ["WHITE"]})

    def test_missing_folder_means_no_mockup_not_an_error(self):
        found = mockups.load(self.TABLE, self.root / "khong-co", self.config())
        self.assertEqual(found.mockups, {})
        self.assertEqual(found.missing, {"G5000": ["BLACK", "SPORT GREY", "WHITE"]})

    def test_image_of_another_size_is_an_error(self):
        path = self.config("G5000,BLACK,gildan-5000/black-front.png,front,200,200,30,20,40,48,g-1,x")
        with self.assertRaisesRegex(ValueError, "black-front.png"):
            mockups.load(self.TABLE, self.images, path)

    def test_bad_rows_are_errors(self):
        for row, message in (("G5000,BLACK,gildan-5000/black-front.png,front,100,100,80,20,40,48,g,x", "vùng in"),
                             ("C1717,BLACK,c/black-front.png,front,100,100,30,20,40,48,g,x", "C1717"),
                             ("G5000,PEPPER,g/pepper-front.png,front,100,100,30,20,40,48,g,x", "PEPPER")):
            with self.assertRaisesRegex(ValueError, message):
                mockups.load(self.TABLE, self.images, self.config(row))
        twice = ("G5000,BLACK,gildan-5000/black-front.png,front,100,100,30,20,40,48,g,x",) * 2
        with self.assertRaisesRegex(ValueError, "hơn một dòng"):
            mockups.load(self.TABLE, self.images, self.config(*twice))

    def test_shipped_table_has_one_front_row_per_colour(self):
        rows = mockups.read_rows()
        by_style = {}
        for row in rows:
            by_style.setdefault(row["style_code"], []).append(row["color_name"])
        self.assertEqual((len(by_style["G5000"]), len(by_style["C1717"]), len(by_style["G18000"])), (25, 32, 28))
        self.assertTrue(all(row["file"].endswith("-front.png") for row in rows))


class ForStylesTest(unittest.TestCase):
    TABLE = {"G5000": {"ROYAL BLUE": "#224d8f", "BLACK": "#25282a"},
             "G18500": {"ROYAL": "#224d8f", "BLACK": "#25282a", "ORCHID": "#c5b4e3", "NEAR": "#234e90"},
             "C1717": {"BRICK": "#8a1538"}, "G18000": {"CARDINAL RED": "#8a1538"}}
    OWN = {"G5000": {"ROYAL BLUE": mockup.Mockup(Path("royal-blue.png"), (0, 0, 1, 1)),
                     "BLACK": mockup.Mockup(Path("black.png"), (0, 0, 1, 1))},
           "C1717": {"BRICK": mockup.Mockup(Path("brick.png"), (0, 0, 1, 1))}}

    def test_styles_without_images_share_a_mockup_of_the_same_fabric_colour(self):
        chosen = mockups.for_styles(self.OWN, self.TABLE)
        self.assertEqual(chosen["G18500"]["BLACK"].path.name, "black.png")
        self.assertEqual(chosen["G18500"]["ROYAL"].path.name, "royal-blue.png")
        self.assertEqual(chosen["G18000"]["CARDINAL RED"].path.name, "brick.png")
        self.assertNotIn("ORCHID", chosen["G18500"])

    def test_a_colour_more_than_one_delta_e_away_gets_no_mockup(self):
        chosen = mockups.for_styles(self.OWN, self.TABLE, max_delta=0.1)
        self.assertNotIn("NEAR", chosen["G18500"])
        self.assertIn("ROYAL", chosen["G18500"])

    def test_missing_lists_only_styles_with_gaps(self):
        chosen = mockups.for_styles(self.OWN, self.TABLE)
        self.assertEqual(mockups.missing(self.TABLE, chosen), {"G18500": ["ORCHID"]})


if __name__ == "__main__":
    unittest.main()
