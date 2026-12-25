"""Test tạo bản nháp listing: chọn mã áo, chặn mã ngừng bán, chọn màu, cấu hình khớp file mẫu. Không gọi mạng, không gọi AI."""

import copy
import json
import unittest

from app.core import colors, listings
from tools import listing_products


def product(style, **changes):
    return {**json.loads(listings.PRODUCTS.read_text(encoding="utf-8"))["styles"][style], **changes}


def scored(name, score, label="hop", source="code", status="completed"):
    return {"name": name, "result": {"status": status, "label": label, "score": score, "decision_source": source}}


class PickStyleTest(unittest.TestCase):
    def setUp(self):
        self.catalog = listings.Catalog.load(colors.load())

    def test_product_type_and_comfort_colors_decide_the_style(self):
        for product_type, title, style in (
                ("tshirt", "Mama Bear Shirt", "G5000"), ("sweatshirt", "Mama Crewneck", "G18000"), ("hoodie", "Mama Hoodie", "G18500"),
                ("tshirt", "Mama Comfort Color Shirt", "C1717"), ("tshirt", "COMFORT COLORS® Mama Tee", "C1717"),
                ("tshirt", "Comfort Colours Tee", "C1717"), ("tshirt", "Comfort-Colors Tee", "C1717"),
                ("tshirt", "Comfort Colorful Tee", "G5000"), ("tshirt", "Colors of Comfort Tee", "G5000")):
            self.assertEqual(self.catalog.pick(product_type, title).style_code, style, title)

    def test_paused_comfort_colors_hoodie_is_refused_not_replaced(self):
        """TẠM NGƯNG BÁN C1567: chỉ sửa test này khi mở bán lại (docs/integration/api-tao-listing.md mục 6)."""
        with self.assertRaisesRegex(listings.StylePaused, "C1567.*ngừng bán"):
            self.catalog.pick("hoodie", "Mama Comfort Colors Hoodie")

    def test_unapproved_comfort_colors_sweatshirt_is_refused(self):
        with self.assertRaisesRegex(listings.StylePaused, "C1566.*chưa duyệt"):
            self.catalog.pick("sweatshirt", "Mama Comfort Colors Sweatshirt")


class CatalogTest(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(listings.PRODUCTS.read_text(encoding="utf-8"))

    def test_config_matches_the_template_file(self):
        parsed = listing_products.parse(listing_products.TEMPLATES.read_text(encoding="utf-8"))
        hint = "chạy .venv/bin/python -m tools.listing_products"
        self.assertEqual(self.data["package"], parsed["package"], hint)
        self.assertEqual({style: {k: item[k] for k in ("description", "sizes")} for style, item in self.data["styles"].items()},
                         parsed["styles"], hint)

    def test_descriptions_are_plain_text_without_internal_notes(self):
        for style, item in self.data["styles"].items():
            text = "\n".join(item["description"])
            self.assertTrue(text.endswith("We are happy to help."), style)
            self.assertIn("✦ PRODUCT DETAILS\n\n- ", text)
            for mark in ("**", "--", "> ", "Nội bộ", "USD", "NGƯNG", "Gildan", "Comfort Colors"):
                self.assertNotIn(mark, text, style)

    def test_sizes_run_from_s_to_5xl_except_c1717_stops_at_4xl(self):
        sizes = ["S", "M", "L", "XL", "2XL", "3XL", "4XL", "5XL"]
        for style, item in self.data["styles"].items():
            self.assertEqual([size["size"] for size in item["sizes"]], sizes[:-1] if style == "C1717" else sizes, style)

    def test_size_chart_urls_are_direct_https_links_and_not_shared(self):
        urls = [item["size_chart_url"] for item in self.data["styles"].values() if item["size_chart_url"] is not None]
        self.assertEqual(len(urls), len(set(urls)), "hai mã áo dùng chung một ảnh bảng size")
        for url in urls:
            self.assertTrue(url.startswith("https://"), url)
            self.assertNotIn("drive.google.com", url, "link xem của Drive không phải file ảnh")

    def test_wrong_config_stops_the_server(self):
        def broken(change):
            data = copy.deepcopy(self.data)
            change(data["styles"])
            return data
        table = colors.load()
        for message, change in (
                ("chưa có màu", lambda s: s["C1567"].update(active=True, paused_reason=None)),
                ("cùng loại áo", lambda s: s["C1717"].update(comfort_colors=False)),
                ("paused_reason", lambda s: s["C1567"].update(paused_reason=None))):
            with self.assertRaisesRegex(ValueError, message):
                listings.Catalog.build(broken(change), table)


class PickColorsTest(unittest.TestCase):
    def test_only_hop_highest_first_ties_by_popularity_then_table_order(self):
        measured = [scored("A", 10.0), scored("B", 7.5), scored("C", 10.0), scored("D", 5, "can_nhac"), scored("E", 0.0, "khong_hop"),
                    scored("F", 9, source="gpt_vision"), scored("G", 10.0), scored("H", None, None, None, "error")]
        self.assertEqual([c["name"] for c in listings.pick_colors(measured, ["G", "C"])], ["G", "C", "A", "F", "B"])

    def test_at_most_ten(self):
        self.assertEqual(len(listings.pick_colors([scored(str(n), 9.0) for n in range(12)], [])), 10)


if __name__ == "__main__":
    unittest.main()
