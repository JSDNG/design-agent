"""Test gộp bài chấm của người và Fable thành danh sách ca Không hợp."""

import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "training/datasets")]

from training.datasets import build_reject_list as rejects  # noqa: E402


def pair(pair_id, sha="s1", color="BLACK"):
    return {"pair_id": pair_id, "local_path": f"data/designs/{sha}.png", "color_name": color, "product_style": "Hoodie"}


def raw(url, color, qty, back="NULL"):
    return {"design_front": url, "design_back": back, "color_norm": color, "qty_ff": str(qty), "supplier_color_names": "NULL",
            "shirt_type": "Hoodie"}


class AgreedTest(unittest.TestCase):
    def test_needs_both_raters_and_every_repeat_to_reject(self):
        pairs = [pair("a"), pair("b", "s2"), pair("c", "s3"), pair("d", "s3")]
        mine = {"a": "khong_hop", "b": "khong_hop", "c": "khong_hop", "d": "hop"}
        fable = {"a": "khong_hop", "b": "can_nhac", "c": "khong_hop", "d": "khong_hop"}
        self.assertEqual([p["pair_id"] for p in rejects.agreed(pairs, mine, fable)], ["a"])

    def test_same_design_and_colour_on_two_pages_gives_one_pair(self):
        pairs = [pair("a"), pair("b"), pair("c", "s2")]
        mine = {"a": "can_nhac", "b": "can_nhac", "c": "can_nhac"}
        fable = {"a": "can_nhac", "b": "can_nhac", "c": "hop"}
        self.assertEqual([p["pair_id"] for p in rejects.agreed(pairs, mine, fable, "can_nhac")], ["a"])

    def test_answer_ids_may_carry_the_image_suffix(self):
        text = "pair_id,verdict,note\nl1-001.png,khong_hop,x\n"
        self.assertEqual(rejects.parse(text), {"l1-001": "khong_hop"})


class NotesTest(unittest.TestCase):
    def test_keeps_whole_note_even_when_commas_are_not_quoted(self):
        text = "pair_id,verdict,note\nl1-001.png,khong_hop,Chữ đen chìm, mất viền\nl1-002,hop,\n"
        self.assertEqual(rejects.parse_notes(text), {"l1-001": "Chữ đen chìm, mất viền", "l1-002": ""})


class BuildTest(unittest.TestCase):
    def build(self, rows, sleeves=(), label="khong_hop"):
        rated = [{**pair("a"), "reason": "Chữ chìm"}]
        return rejects.build(rated, {"s1": "u1"}, rows, str.upper, {("Hoodie", "BLACK")},
                             lambda style, color: {"BLACK": ["#000000"]}.get(color, []),
                             lambda style, color: {"BLACK": "dark"}.get(color, ""), set(sleeves), label)

    def test_consider_list_has_its_own_id_and_reason_column(self):
        (row,) = self.build([], label="can_nhac")
        self.assertEqual(list(row), rejects.LISTS["can_nhac"].columns)
        found = (row["case_id"], row["label"], row["consider_reason"])
        self.assertEqual(found, ("c-s1-BLACK", "can_nhac", "Chữ chìm"))

    def test_row_has_the_case_list_columns_without_mockup(self):
        (row,) = self.build([raw("u1", "sand", 9, back="u1b")])
        self.assertEqual(list(row), rejects.LISTS["khong_hop"].columns)
        self.assertNotIn("sample_mockup", row)
        self.assertEqual(row["reject_reason"], "Chữ chìm")
        found = (row["label"], row["order_count"], row["design_back"], row["print_method"])
        self.assertEqual(found, ("khong_hop", 0, "u1b", "DTG"))

    def test_pair_sold_three_times_is_not_a_reject(self):
        self.assertEqual(self.build([raw("u1", "black", 2), raw("u1", "black", 1)]), [])


if __name__ == "__main__":
    unittest.main()
