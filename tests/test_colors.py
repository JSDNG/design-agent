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

    def test_shipped_catalog_has_every_standard_style(self):
        table = colors.load()
        self.assertEqual(len(table), 13)
        self.assertEqual(sum(len(c) for c in table.values()), 196)
        self.assertEqual(colors.references(table, "G5000")["BLACK"], ["#25282a"])
        self.assertEqual(len(table["C1717"]), 32)
        self.assertIn("PEPPER", table["C1717"])

    def test_reference_doc_matches_the_shipped_table(self):
        """references/bang-mau-hex.md ghi đúng kiểu áo, màu và hex agent nhận."""
        root = Path(__file__).resolve().parents[1]
        documented, style = {}, None
        for line in (root / "agents/color_classifier/references/bang-mau-hex.md").read_text(encoding="utf-8").splitlines():
            if line.startswith("## "):
                style = line.split()[1]
            elif line.startswith("| ") and "`#" in line:
                name, value = (cell.strip() for cell in line.strip("|").split("|"))
                documented.setdefault(style, {})[name] = value.strip("`")
        self.assertEqual(documented, colors.load())


class PopularTest(unittest.TestCase):
    """Màu bán chạy theo kiểu áo (configs/colors/popular.json), dùng cho bước chọn sơ bộ màu."""

    TABLE = {"G5000": {"BLACK": "#25282a", "SAND": "#cabfad", "WHITE": "#ffffff"}}

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)

    def write(self, styles):
        path = Path(self.folder.name) / "popular.json"
        path.write_text(json.dumps({"source": "thử", "styles": styles}), encoding="utf-8")
        return path

    def test_colours_keep_the_order_of_orders(self):
        path = self.write({"G5000": [{"color": "SAND", "orders": 9}, {"color": "BLACK", "orders": 5}]})
        self.assertEqual(colors.load_popular(self.TABLE, path), {"G5000": ["SAND", "BLACK"]})

    def test_colour_missing_from_the_standard_table_is_an_error(self):
        path = self.write({"G5000": [{"color": "PEPPER", "orders": 9}]})
        with self.assertRaisesRegex(ValueError, "PEPPER"):
            colors.load_popular(self.TABLE, path)

    def test_unknown_style_or_repeated_colour_is_an_error(self):
        with self.assertRaisesRegex(ValueError, "C1717"):
            colors.load_popular(self.TABLE, self.write({"C1717": [{"color": "BLACK", "orders": 1}]}))
        repeated = self.write({"G5000": [{"color": "BLACK", "orders": 2}, {"color": "BLACK", "orders": 1}]})
        with self.assertRaisesRegex(ValueError, "BLACK"):
            colors.load_popular(self.TABLE, repeated)

    def test_orders_out_of_order_is_an_error(self):
        path = self.write({"G5000": [{"color": "BLACK", "orders": 1}, {"color": "SAND", "orders": 9}]})
        with self.assertRaisesRegex(ValueError, "số đơn"):
            colors.load_popular(self.TABLE, path)

    def test_shipped_popular_table_matches_the_standard_table(self):
        popular = colors.load_popular(colors.load())
        self.assertEqual(popular["G18000"][:3], ["DARK CHOCOLATE", "SAND", "BLACK"])
        self.assertEqual(popular["G5000"][:2], ["BLACK", "WHITE"])


if __name__ == "__main__":
    unittest.main()
