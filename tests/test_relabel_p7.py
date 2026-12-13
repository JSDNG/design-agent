"""Test chấm lại ca Fable nêu khi soạn p7 (training/backtracking/relabel_p7.py)."""

import unittest

from training.backtracking import relabel_p7

DOC = """# p7
`r1` ở đây không tính.
## Ca cho người chấm lại

| `r09145` RED | I'M SANTA trắng | Đúng ví dụ Hợp |
**Nhãn Không hợp:** `r21008` (ảnh chụp), `c-76f41303049997bb-NAVY` và `trace-v0-050`.
## Việc cho Opus
`r999` không tính.
"""


class ListedTest(unittest.TestCase):
    def test_reads_only_the_relabel_section_in_order(self):
        found = relabel_p7.listed_cases(DOC)
        self.assertEqual(list(found), ["r09145", "r21008", "c-76f41303049997bb-NAVY", "trace-v0-050"])
        self.assertIn("I'M SANTA trắng", found["r09145"])
        self.assertNotIn("`", found["r21008"])

    def test_adds_p7_heavy_errors_and_drops_unknown_cases(self):
        labels = {"a": "khong_hop", "b": "hop", "h": "khong_hop"}
        p7 = {"a": {"label": "can_nhac"}, "b": {"label": "hop"}, "h": {"label": "hop"}}
        self.assertEqual(relabel_p7.to_review({"b": "", "zz": "", "a": ""}, labels, p7), ["b", "a", "h"])

    def test_hint_shows_current_label_p7_answer_and_fable_note(self):
        text = relabel_p7.hint("a", {"a": "khong_hop"}, {"a": "mũ đỏ viền trắng"},
                               {"a": {"label": "hop", "score": 8, "reasons": []}})
        self.assertEqual(text, "Nhãn hiện tại: Không hợp. p7: Hợp 8. Fable: mũ đỏ viền trắng")


class MergeTest(unittest.TestCase):
    def test_human_answer_is_final_and_unanswered_pairs_are_skipped(self):
        pairs = [{"pair_id": "p7-001", "case_id": "a", "label_before": "khong_hop"},
                 {"pair_id": "p7-002", "case_id": "b", "label_before": "hop"},
                 {"pair_id": "p7-003", "case_id": "c", "label_before": "hop"}]
        updated, changed = relabel_p7.merged_overrides(pairs, {"p7-001": "hop", "p7-002": "hop"})
        self.assertEqual(updated, {"a": "hop", "b": "hop"})
        self.assertEqual(changed, [("a", "khong_hop", "hop")])

    def test_apply_keeps_the_original_label_before(self):
        cases = [{"case_id": "a", "label": "can_nhac", "label_before": "hop"}, {"case_id": "b", "label": "hop"},
                 {"case_id": "c", "label": "hop"}]
        out = relabel_p7.apply(cases, {"a": "khong_hop", "b": "can_nhac"})
        self.assertEqual([(c["label"], c.get("label_before")) for c in out],
                         [("khong_hop", "hop"), ("can_nhac", "hop"), ("hop", None)])


if __name__ == "__main__":
    unittest.main()
