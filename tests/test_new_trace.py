"""Test chọn cặp cho bộ test mới trace-v0.5 (training/backtracking/new_trace.py)."""

import json
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from training.backtracking import new_trace  # noqa: E402


def candidate(design, hex_value, close):
    return {"design_id": design, "color_hex": hex_value, "color_name": hex_value, "product_style": "G5000",
            "local_path": f"data/designs/{design}.png", "close": close}


class GroupTest(unittest.TestCase):
    def test_groups_by_the_share_of_print_close_to_the_shirt(self):
        self.assertEqual(new_trace.group_of(0.8), "nguy")
        self.assertEqual(new_trace.group_of(0.3), "giua")
        self.assertEqual(new_trace.group_of(0.01), "ro")
        self.assertIsNone(new_trace.group_of(0.1))


class SelectTest(unittest.TestCase):
    def test_fills_quotas_with_each_design_once_and_caps_each_hex(self):
        candidates = [candidate(f"d{n}", f"#00000{n % 3}", close) for n in range(30) for close in (0.9, 0.3, 0.01)]
        picked = new_trace.select(candidates, {"nguy": 4, "giua": 3, "ro": 2}, max_per_hex=4)
        self.assertEqual(len(picked), 9)
        self.assertEqual(len({p["design_id"] for p in picked}), 9)
        by_hex = {}
        for p in picked:
            by_hex[p["color_hex"]] = by_hex.get(p["color_hex"], 0) + 1
        self.assertLessEqual(max(by_hex.values()), 4)
        self.assertEqual([p["pair_id"] for p in picked][:2], ["t5-001", "t5-002"])

    def test_pairs_carry_no_measure_or_group(self):
        picked = new_trace.select([candidate("d1", "#000000", 0.9)], {"nguy": 1}, max_per_hex=2)
        self.assertEqual(set(picked[0]) & {"close", "group"}, set())

    def test_same_input_gives_same_pairs(self):
        candidates = [candidate(f"d{n}", f"#00000{n % 5}", 0.9) for n in range(20)]
        self.assertEqual(new_trace.select(candidates, {"nguy": 5}, 3), new_trace.select(candidates[::-1], {"nguy": 5}, 3))


def pair(pair_id, design, hex_value="#000000", style="G5000", color="BLACK", close=None):
    found = {"pair_id": pair_id, "design_id": design, "color_hex": hex_value, "color_name": color,
             "product_style": style, "local_path": f"data/designs/{design}.png"}
    return found | ({"close": close} if close is not None else {})


class MockupSetTest(unittest.TestCase):
    def test_keeps_only_pairs_with_a_standard_mockup(self):
        pairs = [pair("t5-001", "a"), pair("t5-002", "b", style="G18000"), pair("t5-003", "c", color="ORCHID")]
        kept = new_trace.keep_on_mockup(pairs, {"BLACK": ("x.png", (0, 0, 1, 1))})
        self.assertEqual([p["pair_id"] for p in kept], ["t5-001"])

    def test_top_up_counts_existing_pairs_and_continues_ids(self):
        existing = [pair("t5-004", "a", close=0.9), pair("t5-009", "b", close=0.9)]
        candidates = ([candidate("a", "#000001", 0.9)] + [candidate(f"n{n}", f"#00000{n}", 0.9) for n in range(5)]
                      + [candidate(f"g{n}", "#00000g", 0.3) for n in range(3)])
        added = new_trace.top_up(existing, candidates, {"nguy": 3, "giua": 2}, max_per_hex=2)
        self.assertEqual(len(added), 3)
        self.assertNotIn("a", {p["design_id"] for p in added})
        self.assertEqual(sorted(p["pair_id"] for p in added), ["t5-010", "t5-011", "t5-012"])
        self.assertEqual(sum(p["color_hex"] == "#00000g" for p in added), 2)
        self.assertEqual(set(added[0]) & {"close", "group"}, set())

    def test_top_up_respects_hex_cap_from_existing_pairs(self):
        existing = [pair("t5-001", "a", "#000000", close=0.9), pair("t5-002", "b", "#000000", close=0.9)]
        added = new_trace.top_up(existing, [candidate("c", "#000000", 0.9)], {"nguy": 5}, max_per_hex=2)
        self.assertEqual(added, [])


class AgreementTest(unittest.TestCase):
    def test_kappa_perfect_chance_and_empty(self):
        same = {"a": "hop", "b": "khong_hop", "c": "can_nhac"}
        self.assertAlmostEqual(new_trace.cohen_kappa(same, same), 1.0)
        first = {"a": "hop", "b": "hop", "c": "khong_hop", "d": "khong_hop"}
        second = {"a": "hop", "b": "khong_hop", "c": "hop", "d": "khong_hop"}
        self.assertAlmostEqual(new_trace.cohen_kappa(first, second), 0.0)
        self.assertIsNone(new_trace.cohen_kappa({"a": "hop"}, {"b": "hop"}))
        self.assertIsNone(new_trace.cohen_kappa({"a": "hop"}, {"a": "hop"}))

    def test_report_lists_disagreements_and_missing(self):
        pairs = [pair("t5-001", "a"), pair("t5-002", "b"), pair("t5-003", "c")]
        lines = new_trace.agreement_report(pairs, {"t5-001": "hop", "t5-002": "hop"},
                                           {"t5-001": "hop", "t5-002": "khong_hop", "t5-003": "hop"})
        self.assertTrue(lines[0].startswith("Cả hai cùng chấm 2/3 cặp; cùng nhãn 1; kappa"))
        self.assertIn("  lệch t5-002: Hợp / Không hợp", lines)
        self.assertEqual(lines[-1], "Chưa đủ hai người chấm: t5-003")


if __name__ == "__main__":
    unittest.main()


class BestsellerTest(unittest.TestCase):
    """Bản dựng lại theo review 12/12 bước 2: chỉ màu bán chạy (90% đơn theo loại áo) có mockup chuẩn."""

    SCOPE = {("Sweatshirt", "BLACK"), ("Sweatshirt", "SAND"), ("Hoodie", "BLACK"), ("T-Shirt", "DAISY"),
             ("Loại áo lạ", "PEPPER"), ("Youth", "NAVY")}
    STANDARD = {"G18000": {"BLACK": "#25282a", "SAND": "#dccdb5"}, "G18500": {"BLACK": "#25282a"},
                "G5000": {"BLACK": "#25282a", "SAND": "#dccdb5", "DAISY": "#fed141", "NAVY": "#263147"},
                "G5000B": {"NAVY": "#999999"}}
    MOCKUPS = {"BLACK": "b.png", "SAND": "s.png", "NAVY": "n.png"}

    def test_only_gildan_bestsellers_with_a_same_hex_mockup_are_kept(self):
        palette, skipped = new_trace.bestseller_palette(self.SCOPE, self.STANDARD, self.MOCKUPS)
        self.assertEqual(sorted(palette), [("#25282a", "G18000", "BLACK"), ("#dccdb5", "G18000", "SAND")])  # BLACK: Sweatshirt trước Hoodie
        self.assertEqual(skipped, {("T-Shirt", "DAISY"): "chưa có mockup chuẩn",
                                   ("Loại áo lạ", "PEPPER"): "loại áo chưa có bảng màu chuẩn",
                                   ("Youth", "NAVY"): "hex khác mockup G5000"})

    def test_designs_already_in_the_unrated_trace_can_be_reused(self):
        import json
        import tempfile

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "mockup").mkdir()
            (root / "pairs.jsonl").write_text(json.dumps(pair("t5-001", "aa")) + "\n", encoding="utf-8")
            (root / "mockup/pairs.jsonl").write_text(json.dumps(pair("t5-101", "bb")) + "\n", encoding="utf-8")
            self.assertEqual(new_trace.trace_designs(root), {"aa", "bb"})


class DisagreementPageTest(unittest.TestCase):
    def test_opposite_labels_come_first_then_one_step_and_agreed_pairs_are_left_out(self):
        pairs = [pair("t5-001", "a"), pair("t5-002", "b"), pair("t5-003", "c"), pair("t5-004", "d")]
        first = {"t5-001": ("hop", ""), "t5-002": ("hop", ""), "t5-003": ("can_nhac", ""), "t5-004": ("hop", "x")}
        second = {"t5-001": ("hop", ""), "t5-002": ("can_nhac", "n"), "t5-003": ("khong_hop", ""),
                  "t5-004": ("khong_hop", "chữ chìm")}
        rows = new_trace.disagreements(pairs, first, second)
        self.assertEqual([r["id"] for r in rows], ["t5-004", "t5-002", "t5-003"])
        self.assertEqual(rows[0]["kind"], "nguoc")
        self.assertEqual((rows[0]["first"], rows[0]["second_note"]), ("hop", "chữ chìm"))


class KappaByGroupTest(unittest.TestCase):
    def test_each_group_reports_its_own_agreement(self):
        first = {"a": "hop", "b": "khong_hop", "c": "hop", "d": "hop"}
        second = {"a": "hop", "b": "hop", "c": "hop", "d": "hop"}
        groups = {"a": "nguy", "b": "nguy", "c": "ro", "d": "ro"}
        lines = new_trace.kappa_by_group(first, second, groups)
        self.assertEqual(lines[0], "  nguy: 2 cặp, cùng nhãn 1 (50%), kappa 0.00")
        self.assertEqual(lines[2], "  ro: 2 cặp, cùng nhãn 2 (100%), kappa chưa tính được")

    def test_agree_prints_one_line_per_group_of_the_set_being_measured(self):
        import contextlib
        import io
        import tempfile
        from unittest import mock

        groups = {"rat_nguy": (0.8, 1.01), "ro": (0.0, 0.05)}
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "pairs.jsonl").write_text(
                "".join(json.dumps(pair(k, k)) + "\n" for k in ("cc-001", "cc-002")), encoding="utf-8")
            for rater in new_trace.RATERS:
                (folder / f"{rater}.csv").write_text("pair_id,verdict,note\ncc-001,hop,\ncc-002,khong_hop,\n",
                                                     encoding="utf-8")
            out = io.StringIO()
            with mock.patch.object(new_trace, "pair_groups", return_value={"cc-001": "ro", "cc-002": "rat_nguy"}), \
                    contextlib.redirect_stdout(out):
                new_trace.agree(folder, groups)
        self.assertIn("  rat_nguy: 1 cặp", out.getvalue())
        self.assertIn("  ro: 1 cặp", out.getvalue())


class DesignerPageTest(unittest.TestCase):
    def test_designer_page_has_its_own_store_and_no_one_elses_answers(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "pairs.jsonl").write_text(json.dumps(pair("t5-001", "a")) + "\n", encoding="utf-8")
            (folder / "nguoi-2.csv").write_text("pair_id,verdict,note\nt5-001,hop,ghi-chu-cua-fable-xyz\n", encoding="utf-8")
            new_trace.designer_page(folder)
            page = (folder / "index-designer.html").read_text(encoding="utf-8")
        self.assertIn("rating-pairs-trace_v0_5_ban_chay_designer", page)
        self.assertIn("rating_pairs_trace_v0_5_ban_chay_designer.csv", page)
        self.assertNotIn("ghi-chu-cua-fable-xyz", page)
