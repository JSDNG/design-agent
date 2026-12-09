"""Test chọn cặp chấm lại và so câu trả lời."""

import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "training/datasets")]

from training.backtracking import relabel  # noqa: E402


def case(number, label, design=None, source="hand_rated"):
    return {"design_id": design or f"d{number}", "local_path": f"p{number}", "color_hex": "#000000", "color_name": "BLACK",
            "product_style": "Hoodie", "label": label, "label_source": source}


class PlanTest(unittest.TestCase):
    def setUp(self):
        self.trace = ([case(n, "khong_hop", "t") for n in range(3)] + [case(n, "can_nhac", "t") for n in range(3, 5)]
                      + [case(n, "hop", "t", "sold") for n in range(5, 45)])
        pool = [case(100, "hop"), case(101, "khong_hop"), case(102, "hop", "t"), case(103, "hop", source="sold")]
        self.first, self.second = relabel.plan(self.trace, pool)

    def test_first_page_has_all_unsure_and_bad_cases_plus_some_sold(self):
        self.assertEqual(len(self.first), 3 + 2 + relabel.SOLD)

    def test_second_page_has_development_pairs_plus_repeats(self):
        repeats = [p for p in self.second if "repeat_of" in p]
        self.assertEqual((len(repeats), len(self.second) - len(repeats)), (relabel.REPEATS, 2))
        first_ids = {p["pair_id"]: p["local_path"] for p in self.first}
        self.assertTrue(all(first_ids[p["repeat_of"]] == p["local_path"] for p in repeats))

    def test_ids_do_not_reveal_old_label_order(self):
        labels = [p["label"] for p in self.first]
        self.assertNotEqual(labels, sorted(labels))


class MorePagesTest(unittest.TestCase):
    def test_new_designs_skip_used_links_and_keep_sold_colors(self):
        def row(url, color, style="Hoodie", scope="yes"):
            return {"design_front": url, "color_name": color, "product_style": style, "in_best_seller": scope}
        found = relabel.new_designs([row("u1", "BLACK"), row("u1", "RED"), row("old", "BLACK"), row("", "BLACK"),
                                     row("u2", "SAND", scope="no")], used={"old"}, limit=10)
        self.assertEqual(found, [{"url": "u1", "product_style": "Hoodie", "sold": ["BLACK", "RED"]}])

    def test_split_gives_equal_pages_with_numbered_ids(self):
        pages = relabel.split([case(n, "hop") for n in range(6)], count=2, start=3)
        self.assertEqual([len(p) for p in pages], [3, 3])
        self.assertEqual((pages[0][0]["pair_id"], pages[1][0]["pair_id"]), ("l3-001", "l4-001"))


class NextPageTest(unittest.TestCase):
    def test_numbers_new_pages_after_the_highest_existing_one(self):
        self.assertEqual(relabel.next_page(["page-1", "page-4", "page-2"]), 5)
        self.assertEqual(relabel.next_page([]), 1)


class CompareTest(unittest.TestCase):
    def test_counts_self_consistency_and_agreement_with_old_labels(self):
        pairs = [{"pair_id": "a", "label": "hop"}, {"pair_id": "b", "label": "khong_hop"},
                 {"pair_id": "c", "label": "hop", "repeat_of": "a"}]
        result = relabel.compare(pairs, {"a": "hop", "b": "can_nhac", "c": "khong_hop"})
        self.assertEqual((result["repeats"], result["old"]), ((0, 1), (1, 2)))

    def test_pairs_without_old_label_are_not_compared(self):
        self.assertEqual(relabel.compare([{"pair_id": "a"}], {"a": "hop"})["old"], (0, 0))


def rated(pair_id, label, source="hand_rated"):
    return {"pair_id": pair_id, "local_path": f"data/designs/{pair_id}.png", "color_hex": "#000000",
            "label": label, "label_source": source}


class DisputedTest(unittest.TestCase):
    def setUp(self):
        self.first = [rated("l1-001", "khong_hop"), rated("l1-002", "khong_hop"), rated("l1-003", "can_nhac"),
                      rated("l1-004", "hop", "fulfilled_orders_ge_3"), rated("l1-005", "can_nhac")]
        self.mine = {"l1-001": "khong_hop", "l1-002": "khong_hop", "l1-003": "hop", "l1-004": "khong_hop"}
        self.fable = {"l1-001.png": "khong_hop", "l1-002.png": "can_nhac", "l1-003.png": "can_nhac", "l1-004.png": "hop"}

    def test_keeps_hand_rated_pairs_unless_old_label_and_both_raters_agree(self):
        picked = relabel.disputed(self.first, self.mine, self.fable)
        self.assertEqual([p["source_pair"] for p in picked], ["l1-002", "l1-003", "l1-005"])

    def test_sold_pairs_are_never_rerated(self):
        picked = relabel.disputed(self.first, self.mine, self.fable)
        self.assertNotIn("l1-004", [p["source_pair"] for p in picked])

    def test_remembers_source_pair_and_hides_old_answers(self):
        picked = relabel.disputed(self.first, self.mine, self.fable)[0]
        self.assertEqual(picked["source_pair"], "l1-002")
        self.assertNotIn("pair_id", picked)


class RerateTest(unittest.TestCase):
    def setUp(self):
        self.labels = [{"case_id": "c1", "label": "khong_hop", "label_source": "hand_rated"},
                       {"case_id": "c2", "label": "can_nhac", "label_source": "hand_rated"},
                       {"case_id": "c3", "label": "hop", "label_source": "fulfilled_orders_ge_3"}]
        self.pairs = [{"case_id": "c1", "pair_id": "l9-001"}, {"case_id": "c2", "pair_id": "l9-002"}]

    def test_replaces_only_rerated_cases_and_records_source(self):
        found = relabel.rerate(self.labels, self.pairs, {"l9-001": "hop", "l9-002.png": "can_nhac"}, "rerated_page_9")
        self.assertEqual(found, [{"case_id": "c1", "label": "hop", "label_source": "rerated_page_9"},
                                 {"case_id": "c2", "label": "can_nhac", "label_source": "rerated_page_9"},
                                 self.labels[2]])

    def test_refuses_when_a_pair_is_not_rated(self):
        with self.assertRaises(ValueError):
            relabel.rerate(self.labels, self.pairs, {"l9-001": "hop"}, "rerated_page_9")


if __name__ == "__main__":
    unittest.main()
