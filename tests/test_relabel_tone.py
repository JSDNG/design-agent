"""Test chấm lại ca có thể trái định nghĩa nhãn mới về độ sáng (training/backtracking/relabel_tone.py)."""

import json
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from training.backtracking import relabel_tone  # noqa: E402


def case(case_id, label, le15=0.0, l15=0.0):
    return {"case_id": case_id, "label": label, "design": f"{case_id}sha", "product_style": "Hoodie",
            "color_name": "SAND", "hex": "#cabfad", "per_hex": [{"le15": le15, "l15": l15}]}


class SelectTest(unittest.TestCase):
    def test_picks_hop_with_exposed_tone_on_tone_or_mostly_close_lightness(self):
        cases = [case("a", "hop", le15=0.10), case("b", "hop", l15=0.51), case("c", "hop", le15=0.09, l15=0.5),
                 case("d", "khong_hop", le15=0.9)]
        self.assertEqual([c["case_id"] for c in relabel_tone.select(cases)], ["a", "b"])

    def test_picks_can_nhac_fully_close_in_lightness(self):
        cases = [case("e", "can_nhac", l15=1.0), case("f", "can_nhac", l15=0.98)]
        self.assertEqual([c["case_id"] for c in relabel_tone.select(cases)], ["e"])


class CanNhacReviewTest(unittest.TestCase):
    def test_reviews_can_nhac_not_already_rated_today(self):
        cases = [case("a", "can_nhac"), case("b", "can_nhac") | {"label_before": "hop"}, case("c", "hop")]
        self.assertEqual([c["case_id"] for c in relabel_tone.can_nhac_to_review(cases)], ["a"])


class EarlierNotesTest(unittest.TestCase):
    def test_finds_earlier_verdicts_by_design_and_colour(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            page = Path(tmp) / "page-1"
            page.mkdir()
            (page / "pairs.jsonl").write_text(json.dumps({"pair_id": "l1-001", "design_id": "abcdef0123456789xx",
                                                          "color_name": "Sand"}) + "\n", encoding="utf-8")
            (page / "answers.csv").write_text("pair_id,verdict,note\nl1-001.png,khong_hop,\n", encoding="utf-8")
            (page / "answers-fable.csv").write_text("pair_id,verdict,note\nl1-001.png,can_nhac,Viền chìm\n",
                                                    encoding="utf-8")
            self.assertEqual(relabel_tone.earlier_notes(Path(tmp)),
                             {("abcdef0123456789", "SAND"): ("khong_hop", "can_nhac", "Viền chìm")})


class OverrideTest(unittest.TestCase):
    def test_only_agreed_new_labels_override(self):
        pairs = [{"pair_id": "rl-001", "case_id": "a"}, {"pair_id": "rl-002", "case_id": "b"}]
        overrides, disputed = relabel_tone.agreed(pairs, {"rl-001": "khong_hop", "rl-002": "hop"},
                                                  {"rl-001.png": "khong_hop", "rl-002": "can_nhac"})
        self.assertEqual((overrides, disputed), ({"a": "khong_hop"}, ["rl-002"]))

    def test_apply_replaces_labels_and_keeps_the_old_one(self):
        cases = relabel_tone.apply([case("a", "hop"), case("b", "hop")], {"a": "khong_hop"})
        self.assertEqual([(c["label"], c.get("label_before")) for c in cases], [("khong_hop", "hop"), ("hop", None)])

    def test_round_two_human_verdict_is_final_for_disputed_pairs(self):
        pairs = [{"pair_id": "rl-001", "case_id": "a"}, {"pair_id": "rl-002", "case_id": "b"},
                 {"pair_id": "rl-003", "case_id": "c"}]
        overrides = relabel_tone.final({"a": "khong_hop"}, ["rl-002", "rl-003"], pairs, {"rl-002.png": "hop"})
        self.assertEqual(overrides, {"a": "khong_hop", "b": "hop"})


class RoundTwoTest(unittest.TestCase):
    def test_hint_shows_both_first_round_verdicts_and_fable_reason(self):
        hint = relabel_tone.hint("hop", "can_nhac", "Viền xanh kém nổi")
        self.assertEqual(hint, "Lần 1: bạn chọn Hợp, Fable chọn Cân nhắc. Lý do Fable: Viền xanh kém nổi")
        self.assertTrue(relabel_tone.hint(None, "hop", "x", when="Lần trước").startswith("Lần trước: bạn chọn chưa"))


if __name__ == "__main__":
    unittest.main()
