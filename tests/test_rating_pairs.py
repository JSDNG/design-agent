"""Test chọn cặp design × màu để người chấm."""

import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from training.backtracking import rating_pairs as rating  # noqa: E402


def candidate(design, color, ratio, style="Hoodie"):
    return {"design_id": design, "product_style": style, "color_name": color, "color_hex": "#000000",
            "metrics": {"submerged": {"20": ratio}}}


class BinTest(unittest.TestCase):
    def test_bins_by_submerged_ratio_and_skips_the_gap(self):
        self.assertEqual([rating.bin_of(candidate("a", "X", r)) for r in (0.9, 0.3, 0.01, 0.1)],
                         ["high", "mid", "low", None])


class SelectTest(unittest.TestCase):
    POOL = [candidate(f"d{i}", f"C{j}", ratio) for i in range(12) for j, ratio in enumerate((0.9, 0.3, 0.0))]

    def test_meets_quota_and_uses_each_design_once(self):
        picked = rating.select(self.POOL, {"high": 4, "mid": 3, "low": 2})
        self.assertEqual(len(picked), 9)
        self.assertEqual(len({p["design_id"] for p in picked}), 9)
        self.assertEqual(sorted(rating.bin_of(p) for p in picked), ["high"] * 4 + ["low"] * 2 + ["mid"] * 3)

    def test_is_deterministic_regardless_of_input_order(self):
        quota = {"high": 4, "mid": 3, "low": 2}
        self.assertEqual(rating.select(self.POOL, quota), rating.select(self.POOL[::-1], quota))

    def test_prefers_less_used_colors(self):
        pool = [candidate(f"d{i}", color, 0.9) for i in range(6) for color in ("BLACK", "WHITE")]
        colors = [p["color_name"] for p in rating.select(pool, {"high": 4})]
        self.assertEqual(colors.count("BLACK"), 2)


class BatchTest(unittest.TestCase):
    def test_new_batch_never_repeats_an_already_rated_pair_as_new(self):
        pool = [candidate("d1", "BLACK", 0.9), candidate("d1", "WHITE", 0.9)]
        self.assertEqual(rating.exclude(pool, [candidate("d1", "BLACK", 0.9)]), [pool[1]])

    def test_repeats_take_requested_pairs_then_balance_verdicts(self):
        previous = [{**candidate(f"d{i}", "BLACK", 0.9), "pair_id": f"p{i}"} for i in range(8)]
        answers = {f"p{i}": "hop" if i < 4 else "khong_hop" for i in range(8)}
        picked = [p["pair_id"] for p in rating.pick_repeats(previous, answers, ["p0"], 5)]
        self.assertEqual(picked[0], "p0")
        self.assertEqual(len(set(picked)), 5)
        self.assertEqual(sorted(answers[i] for i in picked[1:]), ["hop", "hop", "khong_hop", "khong_hop"])


class PageTest(unittest.TestCase):
    def test_page_hides_metrics_and_bins(self):
        pair = {**candidate("secretdesign", "BLACK", 0.9), "pair_id": "p001"}
        page = rating.render_page([pair], 1)
        self.assertIn('"p001"', page)
        for hidden in ("secretdesign", "submerged", "0.9"):
            self.assertNotIn(hidden, page.split("const data = ")[1].split("\n")[0])


if __name__ == "__main__":
    unittest.main()
