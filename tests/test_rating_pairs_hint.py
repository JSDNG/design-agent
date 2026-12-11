"""Trang chấm hiện gợi ý (hint) của cặp khi có."""

import json
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from training.backtracking import rating_pairs  # noqa: E402

PAIR = {"pair_id": "rl-001", "product_style": "Hoodie", "color_name": "SAND"}


def shown(page):
    return json.loads(page.split("const data = ", 1)[1].split(";\n", 1)[0])


class HintTest(unittest.TestCase):
    def test_hint_is_passed_to_the_page(self):
        self.assertEqual(shown(rating_pairs.render_page([PAIR | {"hint": "Lý do"}], "x"))[0]["hint"], "Lý do")

    def test_no_hint_key_without_hint(self):
        self.assertNotIn("hint", shown(rating_pairs.render_page([PAIR], "x"))[0])


if __name__ == "__main__":
    unittest.main()
