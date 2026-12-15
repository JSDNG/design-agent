"""Test trang chấm cặp design × màu dùng chung (training/backtracking/rating_pairs.py)."""

import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from training.backtracking import rating_pairs as rating  # noqa: E402


class PageTest(unittest.TestCase):
    def test_page_shows_only_pair_style_and_colour_not_metrics(self):
        pair = {"pair_id": "p001", "design_id": "secretdesign", "product_style": "Hoodie", "color_name": "BLACK",
                "local_path": "data/designs/secretdesign.png", "metrics": {"submerged": {"20": 0.9}}}
        page = rating.render_page([pair], 1)
        self.assertIn('"p001"', page)
        for hidden in ("secretdesign", "submerged", "0.9"):
            self.assertNotIn(hidden, page.split("const data = ")[1].split("\n")[0])

    def test_each_batch_has_its_own_store_and_file_name(self):
        page = rating.render_page([], "ranh_gioi")
        self.assertIn('"rating-pairs-ranh_gioi"', page)
        self.assertIn("rating_pairs_ranh_gioi.csv", page)


if __name__ == "__main__":
    unittest.main()
