"""Test bộ ca kiểm chứng cho hex chưa có nhãn (training/backtracking/verify_set.py)."""

import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from training.backtracking import verify_set  # noqa: E402

TABLE = {
    "G5000": {"BLACK": "#25282a", "SAFETY GREEN": "#c6d219", "JET": "#26292b"},
    "G5000B": {"SAFETY GREEN": "#c6d219", "TURF GREEN": "#007a3e"},
}


def candidate(design, color, value, ratio):
    return {"design_id": design, "local_path": f"{design}.png", "product_style": "G5000", "color_name": color,
            "color_hex": value, "metrics": {"submerged": {"20": ratio}}}


class NovelHexTest(unittest.TestCase):
    def test_hex_far_from_every_labelled_hex_is_novel(self):
        novel = verify_set.novel_hexes(TABLE, {"#25282a"}, min_delta=10)
        self.assertEqual([(n["hex"], n["style_code"], n["color_name"]) for n in novel],
                         [("#c6d219", "G5000", "SAFETY GREEN"), ("#007a3e", "G5000B", "TURF GREEN")])

    def test_hex_close_to_a_labelled_hex_is_skipped(self):
        names = [n["color_name"] for n in verify_set.novel_hexes(TABLE, {"#25282a"}, min_delta=10)]
        self.assertNotIn("JET", names)

    def test_each_hex_is_listed_once(self):
        hexes = [n["hex"] for n in verify_set.novel_hexes(TABLE, set(), min_delta=10)]
        self.assertEqual(len(hexes), len(set(hexes)))


class PickTest(unittest.TestCase):
    def test_one_high_and_one_mid_design_per_hex_without_reusing_designs(self):
        found = [candidate("d1", "SAFETY GREEN", "#c6d219", 0.7), candidate("d2", "SAFETY GREEN", "#c6d219", 0.3),
                 candidate("d1", "TURF GREEN", "#007a3e", 0.8), candidate("d3", "TURF GREEN", "#007a3e", 0.6),
                 candidate("d4", "TURF GREEN", "#007a3e", 0.25)]
        picked = verify_set.pick(found, ("high", "mid"))
        self.assertEqual(len(picked), 4)
        self.assertEqual(len({p["design_id"] for p in picked}), 4)
        self.assertEqual({p["pair_id"] for p in picked}, {"kc-001", "kc-002", "kc-003", "kc-004"})
        self.assertNotIn("metrics", picked[0])

    def test_missing_bin_is_skipped(self):
        picked = verify_set.pick([candidate("d1", "SAFETY GREEN", "#c6d219", 0.7)], ("high", "mid"))
        self.assertEqual(len(picked), 1)


class MergeTest(unittest.TestCase):
    PAIRS = [{"pair_id": "kc-001", "design_id": "d1", "local_path": "d1.png", "product_style": "G5000",
              "color_name": "SAFETY GREEN", "color_hex": "#c6d219"},
             {"pair_id": "kc-002", "design_id": "d2", "local_path": "d2.png", "product_style": "G5000B",
              "color_name": "TURF GREEN", "color_hex": "#007a3e"}]

    def test_only_pairs_both_raters_agree_on_become_cases(self):
        cases, labels, disputed = verify_set.merge(self.PAIRS, {"kc-001": "khong_hop", "kc-002": "hop"},
                                                   {"kc-001.png": "khong_hop", "kc-002.png": "can_nhac"}, "v0.2")
        self.assertEqual(cases, [{"case_id": "trace-kc-v0.2-001", "design_id": "d1", "local_path": "d1.png",
                                  "product_style": "G5000", "color_name": "SAFETY GREEN", "color_hex": "#c6d219"}])
        self.assertEqual(labels, [{"case_id": "trace-kc-v0.2-001", "label": "khong_hop",
                                   "label_source": "kiem_chung_v0.2"}])
        self.assertEqual(disputed, ["kc-002"])

    def test_unrated_pair_is_an_error(self):
        with self.assertRaises(ValueError):
            verify_set.merge(self.PAIRS, {"kc-001": "hop"}, {"kc-001": "hop", "kc-002": "hop"}, "v0.2")


class RoundTwoTest(unittest.TestCase):
    def test_round_two_page_stores_answers_apart_from_round_one(self):
        from training.backtracking import rating_pairs

        first = rating_pairs.render_page(MergeTest.PAIRS, "kiem_chung_v0.2")
        second = rating_pairs.render_page(MergeTest.PAIRS, "kiem_chung_v0.2_vong_2")
        self.assertIn('"rating-pairs-kiem_chung_v0.2_vong_2"', second)
        self.assertNotIn('"rating-pairs-kiem_chung_v0.2_vong_2"', first)

    def test_second_round_answers_replace_the_first_for_those_pairs(self):
        first = {"kc-001": "khong_hop", "kc-002": "hop"}
        self.assertEqual(verify_set.latest(first, {"kc-001.png": "can_nhac"}), {"kc-001": "can_nhac", "kc-002": "hop"})

    def test_disputed_pairs_keep_both_labels_and_the_note(self):
        rows = verify_set.disputes(MergeTest.PAIRS, {"kc-001": "khong_hop", "kc-002": "hop"},
                                   {"kc-001": "khong_hop", "kc-002": "can_nhac"}, {"kc-002": "chữ xanh chìm"})
        self.assertEqual(rows, [{**MergeTest.PAIRS[1], "human": "hop", "fable": "can_nhac", "note": "chữ xanh chìm"}])


if __name__ == "__main__":
    unittest.main()
