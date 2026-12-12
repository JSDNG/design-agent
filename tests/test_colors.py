"""Test bảng màu chuẩn của server: đọc catalog, tra hex theo mã kiểu áo."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core import colors  # noqa: E402

HEADER = "style_code,product_type,color_code,color_name,hex\n"


def catalog(folder, files):
    folder = Path(folder)
    entries = {}
    for brand, rows in files.items():
        name = f"{brand.lower()}.csv"
        (folder / name).write_text(HEADER + "".join(rows), encoding="utf-8")
        entries[brand] = {"file": name}
    (folder / "catalog.json").write_text(json.dumps(entries), encoding="utf-8")
    return folder


class ColorsTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)

    def test_reads_every_brand_into_style_colour_hex(self):
        folder = catalog(self.folder.name, {
            "Gildan": ["G5000,TSHIRT,BLACK_GD,BLACK,#25282a\n", "G5000,TSHIRT,SAND_GD,SAND,#cabfad\n"],
            "Comfort": ["C1717,TSHIRT,BLACK_CC,BLACK,#2d2926\n"]})
        table = colors.load(folder)
        self.assertEqual(table, {"G5000": {"BLACK": "#25282a", "SAND": "#cabfad"}, "C1717": {"BLACK": "#2d2926"}})
        self.assertEqual(colors.references(table, "G5000"), {"BLACK": ["#25282a"], "SAND": ["#cabfad"]})
        self.assertEqual(colors.references(table, "KHONG-CO"), {})
        self.assertEqual(colors.scope(table), {("G5000", "BLACK"), ("G5000", "SAND"), ("C1717", "BLACK")})

    def test_a_style_code_in_two_brands_is_an_error(self):
        folder = catalog(self.folder.name, {"A": ["G5000,T,X,BLACK,#000000\n"], "B": ["G5000,T,Y,WHITE,#ffffff\n"]})
        with self.assertRaises(ValueError):
            colors.load(folder)

    def test_bad_hex_is_an_error(self):
        folder = catalog(self.folder.name, {"A": ["G5000,T,X,BLACK,black\n"]})
        with self.assertRaises(ValueError):
            colors.load(folder)

    def test_shipped_catalog_has_the_gildan_table(self):
        table = colors.load()
        self.assertEqual(len(table), 9)
        self.assertEqual(sum(len(c) for c in table.values()), 276)
        self.assertEqual(colors.references(table, "G5000")["BLACK"], ["#25282a"])


if __name__ == "__main__":
    unittest.main()
