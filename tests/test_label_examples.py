import json
import tempfile
import unittest
from pathlib import Path

from training.backtracking import label_examples as ex


def candidate(case_id, label="hop", design=None, color="BLACK", delta=1.0, confirmed=False, orders=0, reason=""):
    return ex.Candidate(case_id=case_id, design=design or case_id, label=label, product_style="T-Shirt",
                        color_name=color, hex="#000000", mockup_delta=delta, confirmed=confirmed, orders=orders,
                        reason=reason)


class SelectTest(unittest.TestCase):
    def test_prefers_confirmed_then_close_color_then_orders(self):
        picked = ex.select([candidate("a", orders=50), candidate("b", delta=9, orders=90),
                            candidate("c", orders=3, confirmed=True), candidate("d", orders=80)],
                           per_label=3, max_per_color=9)
        self.assertEqual([c.case_id for c in picked["hop"]], ["c", "d", "a"])

    def test_one_case_per_design_across_labels(self):
        picked = ex.select([candidate("a", design="x", confirmed=True),
                            candidate("b", label="khong_hop", design="x")], per_label=5)
        self.assertEqual([c.case_id for c in picked["hop"]], ["a"])
        self.assertEqual(picked["khong_hop"], [])

    def test_caps_each_color_and_label(self):
        found = [candidate(f"b{i}", color="BLACK") for i in range(5)] + [candidate(f"w{i}", color="WHITE") for i in range(5)]
        picked = ex.select(found, per_label=3, max_per_color=2)
        self.assertEqual([c.color_name for c in picked["hop"]], ["BLACK", "BLACK", "WHITE"])

    def test_rejects_bad_limits(self):
        with self.assertRaises(ValueError):
            ex.select([], per_label=0)


class ReasonTest(unittest.TestCase):
    def write_round(self, folder, pairs, human, fable=None):
        folder.mkdir(parents=True)
        (folder / "pairs.jsonl").write_text("".join(json.dumps(p) + "\n" for p in pairs), encoding="utf-8")
        (folder / "answers.csv").write_text("pair_id,verdict,note\n" + human, encoding="utf-8")
        if fable is not None:
            (folder / "answers-fable.csv").write_text("pair_id,verdict,note\n" + fable, encoding="utf-8")

    def test_later_round_wins_and_human_note_beats_fable(self):
        with tempfile.TemporaryDirectory() as tmp:
            first, second = Path(tmp, "1"), Path(tmp, "2")
            self.write_round(first, [{"pair_id": "p1", "case_id": "r1"}, {"pair_id": "p2", "case_id": "r2"}],
                             'p1.png,hop,""\np2,khong_hop,""\n', "p1.png,hop,Chữ rõ\np2,can_nhac,Viền mờ\n")
            self.write_round(second, [{"pair_id": "q1", "case_id": "r1"}], 'q1,khong_hop,"mũ chìm"\n')
            notes, human = ex.reasons_from_rounds([first, second])
        self.assertEqual(human, {"r1": "khong_hop", "r2": "khong_hop"})
        self.assertEqual(notes, {"r1": ("khong_hop", "Người chấm: mũ chìm")})

    def test_describe_falls_back_to_case_list_then_orders(self):
        hop, reject = {"case_id": "r1", "label": "hop"}, {"case_id": "k1", "label": "khong_hop"}
        notes = {"r1": ("khong_hop", "cũ")}
        self.assertEqual(ex.describe(hop, notes, {}, {}, {"r1": 12}), "Đã bán 12 đơn ở màu này")
        self.assertEqual(ex.describe(reject, {}, {}, {"k1": ("khong_hop", "Nền trắng lộ")}, {}), "Nền trắng lộ")
        self.assertEqual(ex.describe(reject, {}, {}, {"k1": ("can_nhac", "Viền mờ")}, {}), "")


class SummaryTest(unittest.TestCase):
    def test_counts_agreement_and_lists_changes_and_missing(self):
        pairs = [{"pair_id": "hop-01", "label": "hop", "color_name": "BLACK"},
                 {"pair_id": "hop-02", "label": "hop", "color_name": "SAND"},
                 {"pair_id": "khong_hop-01", "label": "khong_hop", "color_name": "RED"}]
        answers = ex.parse_answers('pair_id,verdict,note\nhop-01,dong_y,""\nhop-02,khong_hop,"chữ be chìm"\n')
        self.assertEqual(ex.summarize(pairs, answers), [
            "Hợp: đồng ý 1/2", "Cân nhắc: đồng ý 0/0", "Không hợp: đồng ý 0/0",
            "  hop-02 (SAND): Hợp → Không hợp. chữ be chìm", "Chưa duyệt: khong_hop-01"])


class MockupRowsTest(unittest.TestCase):
    def test_reads_front_rows_of_one_style(self):
        from training.datasets import standard_mockups
        rows = standard_mockups.rows()
        self.assertEqual(len(rows), 63)
        self.assertEqual(rows["BLACK"], ("gildan-5000/black-front.png", (326, 187, 366, 439)))


if __name__ == "__main__":
    unittest.main()
