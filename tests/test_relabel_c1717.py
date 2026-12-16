"""Test chấm lại 92 ca Comfort Colors cũ của dữ liệu tìm luật (training/backtracking/relabel_c1717.py)."""

import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from training.backtracking import relabel_c1717  # noqa: E402


def case(case_id, style="Comfort Colors Tee", label="hop", color="CRIMSON"):
    return {"case_id": case_id, "label": label, "design": f"{case_id}-sha", "product_style": style, "color_name": color}


class SelectTest(unittest.TestCase):
    def test_only_comfort_colors_cases_in_fixed_order(self):
        cases = [case("r1"), case("r2", style="Hoodie"), case("r3", label="khong_hop"), case("r4", label="can_nhac")]
        chosen = relabel_c1717.select(cases)
        self.assertEqual(sorted(c["case_id"] for c in chosen), ["r1", "r3", "r4"])
        self.assertEqual(chosen, relabel_c1717.select(cases[::-1]))


class PairsTest(unittest.TestCase):
    def test_page_is_blind_and_old_labels_are_kept_apart(self):
        pairs, before = relabel_c1717.to_pairs(relabel_c1717.select([case("r1", label="khong_hop"), case("r2")]))
        self.assertEqual([p["pair_id"] for p in pairs], ["c17-001", "c17-002"])
        for pair in pairs:
            self.assertEqual(pair["product_style"], "C1717")
            self.assertFalse({"label", "label_before", "hint"} & set(pair))
        self.assertEqual(sorted((b["case_id"], b["label_before"]) for b in before.values()),
                         [("r1", "khong_hop"), ("r2", "hop")])

    def test_merge_maps_answers_back_to_cases_and_lists_changes(self):
        before = {"c17-001": {"case_id": "r1", "label_before": "khong_hop"},
                  "c17-002": {"case_id": "r2", "label_before": "hop"},
                  "c17-003": {"case_id": "r3", "label_before": "hop"}}
        updated, changed = relabel_c1717.merged_overrides(before, {"c17-001": "can_nhac", "c17-002": "hop"})
        self.assertEqual(updated, {"r1": "can_nhac", "r2": "hop"})
        self.assertEqual(changed, [("r1", "khong_hop", "can_nhac")])


class ApplyTest(unittest.TestCase):
    def test_new_label_replaces_old_and_label_before_keeps_the_first_label(self):
        cases = [case("r1", label="hop"), case("r2", label="can_nhac"), {**case("r3"), "label_before": "khong_hop"}]
        applied = relabel_c1717.apply(cases, {"r1": "khong_hop", "r3": "can_nhac"})
        self.assertEqual([(c["label"], c.get("label_before")) for c in applied],
                         [("khong_hop", "hop"), ("can_nhac", None), ("can_nhac", "khong_hop")])


class RecheckTest(unittest.TestCase):
    def test_recheck_picks_pairs_of_the_given_cases_without_labels(self):
        pairs = [{"pair_id": "c17-001", "color_name": "RED"}, {"pair_id": "c17-002", "color_name": "BERRY"},
                 {"pair_id": "c17-003", "color_name": "WHITE"}]
        before = {"c17-001": {"case_id": "r1", "label_before": "hop"}, "c17-002": {"case_id": "r2", "label_before": "hop"},
                  "c17-003": {"case_id": "r3", "label_before": "can_nhac"}}
        chosen = relabel_c1717.recheck_pairs(pairs, before, ["r3", "r1"])
        self.assertEqual([p["pair_id"] for p in chosen], ["c17-001", "c17-003"])
        with self.assertRaises(SystemExit):
            relabel_c1717.recheck_pairs(pairs, before, ["r9"])

    def test_recheck_answers_win_over_the_first_round(self):
        self.assertEqual(relabel_c1717.combined_answers({"c17-001": "khong_hop", "c17-002": "hop"}, {"c17-001": "hop"}),
                         {"c17-001": "hop", "c17-002": "hop"})


if __name__ == "__main__":
    unittest.main()
