"""Test lệnh tạo bảng mockup chuẩn: đo dáng áo trong từng ảnh, đặt vùng in theo quy tắc của mockup cũ, chia nhóm."""

import csv
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import Settings  # noqa: E402
from tools import mockup_table  # noqa: E402

TABLE = {"G5000": {"BLACK": "#25282a", "SPORT GREY": "#97999b", "WHITE": "#ffffff"}}


def shirt(path, top=100, bottom=900, left=300, right=700, color=(20, 20, 20, 255)):
    """Áo giản lược: thân chữ nhật trên nền trong suốt, kèm tay áo ở phần trên."""
    pixels = np.zeros((1000, 1000, 4), dtype=np.uint8)
    pixels[top:bottom, left:right] = color
    pixels[top:top + 150, left - 120:right + 120] = color  # tay áo, nằm trên hàng đo thân
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(pixels, "RGBA").save(path)
    return path


class GeometryTest(unittest.TestCase):
    def test_body_is_measured_below_the_sleeves(self):
        with tempfile.TemporaryDirectory() as folder:
            path = shirt(Path(folder) / "black-front.png")
            body = mockup_table.measure_shirt(path)
        self.assertEqual((body.top, body.height, body.left, body.width), (100, 799, 300, 399))

    def test_rule_from_old_mockups_gives_a_print_area_of_the_print_file_ratio(self):
        body = mockup_table.Shirt(top=100, height=800, left=300, width=400)
        x, y, width, height = mockup_table.print_area(body)
        self.assertEqual(width, round(mockup_table.RULE["width_of_body"] * 400))
        self.assertAlmostEqual(width / height, 4500 / 5400, places=2)
        self.assertEqual(y, 100 + round(mockup_table.RULE["top_of_height"] * 800))
        self.assertAlmostEqual(x + width / 2, 500, delta=1)


class BuildTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        shirt(self.root / "gildan-5000" / "black-front.png")
        shirt(self.root / "gildan-5000" / "sport-grey-front.png")
        shirt(self.root / "gildan-5000" / "white-front.png", left=250, right=750)  # dáng khác
        (self.root / "gildan-5000" / "black-back.png").write_bytes(b"")  # mặt sau: bỏ qua

    def test_one_row_per_front_image_with_its_own_print_area_and_group(self):
        rows = mockup_table.build(self.root, {"gildan-5000": "G5000"}, TABLE)
        self.assertEqual([(r["color_name"], r["file"]) for r in rows],
                         [("BLACK", "gildan-5000/black-front.png"), ("SPORT GREY", "gildan-5000/sport-grey-front.png"),
                          ("WHITE", "gildan-5000/white-front.png")])
        black, grey, white = rows
        self.assertEqual(black["print_area_group"], grey["print_area_group"])
        self.assertNotEqual(black["print_area_group"], white["print_area_group"])
        self.assertNotEqual(black["print_width"], white["print_width"])
        self.assertEqual(black["side"], "front")
        self.assertEqual(black["print_area_source"], mockup_table.RULE_SOURCE)

    def test_colour_missing_from_the_standard_table_is_an_error(self):
        shirt(self.root / "gildan-5000" / "pepper-front.png")
        with self.assertRaisesRegex(ValueError, "PEPPER"):
            mockup_table.build(self.root, {"gildan-5000": "G5000"}, TABLE)

    def test_written_table_reads_back(self):
        rows = mockup_table.build(self.root, {"gildan-5000": "G5000"}, TABLE)
        out = self.root / "mockups.csv"
        mockup_table.write(rows, out)
        with out.open(encoding="utf-8") as handle:
            back = list(csv.DictReader(handle))
        self.assertEqual([r["color_name"] for r in back], ["BLACK", "SPORT GREY", "WHITE"])
        self.assertEqual(list(back[0]), list(mockup_table.COLUMNS))


if __name__ == "__main__":
    unittest.main()


class CommittedMockupsTest(unittest.TestCase):
    """Bộ ảnh mockup đi cùng repo (thư mục mockups/): mọi ảnh trong configs/mockups.csv phải có, máy chủ chỉ cần git pull."""

    def test_every_row_has_its_image_in_the_repo(self):
        root = Path(__file__).resolve().parents[1]
        with open(root / "configs/mockups.csv", encoding="utf-8", newline="") as handle:
            files = [row["file"] for row in csv.DictReader(handle)]
        self.assertTrue(files)
        missing = [name for name in files if not (root / "mockups" / name).is_file()]
        self.assertEqual(missing, [])

    def test_server_reads_the_committed_mockups_by_default(self):
        """Chạy thẳng (systemd, python -m app.api.main) không đặt AGENT_MOCKUPS_DIR thì đọc mockups/ của repo, như Docker."""
        root = Path(__file__).resolve().parents[1]
        self.assertEqual(Settings.from_env({}).mockup_images, root / "mockups")
        self.assertEqual(Settings.from_env({"AGENT_DATA_DIR": "/tmp/khac"}).mockup_images, root / "mockups")
        self.assertEqual(Settings.from_env({"AGENT_MOCKUPS_DIR": "/srv/anh"}).mockup_images, Path("/srv/anh"))
