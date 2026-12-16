"""Test so sánh phương án sửa luật sau ca 024 (training/backtracking/rule_v4_2_options.py)."""

import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.color_analysis import garment_hex  # noqa: E402
from training.backtracking import rule_v2, rule_v4_2_options as options  # noqa: E402

# Số đo ca 024 trên hex chuẩn #5e7461 (tool A, trace-v0.3).
CASE_024 = {"s10": 0.0271, "s20": 0.2822, "s30": 0.8523, "e10": 0.0, "e12": 0.0, "e20": 0.0035, "e30": 0.0142,
            "printed": 0.0996}
CLEAN = {"s10": 0.0, "s20": 0.01, "s30": 0.05, "e10": 0.0, "e12": 0.0, "e20": 0.0, "e30": 0.0, "printed": 0.2}


class ShiftTest(unittest.TestCase):
    def test_shift_changes_lightness_by_the_margin(self):
        for margin in (3, 5):
            for sign in (-1, 1):
                moved = options.shifted("#5e7461", sign * margin)
                self.assertAlmostEqual(garment_hex.lightness(moved) - garment_hex.lightness("#5e7461"),
                                       sign * margin, delta=0.6)

    def test_shift_clips_inside_the_rgb_range(self):
        self.assertRegex(options.shifted("#ffffff", 5), r"^#[0-9a-f]{6}$")

    def test_hexes_with_margin_keep_the_standard_hex_first(self):
        self.assertEqual(options.with_margin("#5e7461", 0), ["#5e7461"])
        found = options.with_margin("#5e7461", 5)
        self.assertEqual((found[0], len(found)), ("#5e7461", 3))


class HistoryCasesTest(unittest.TestCase):
    """Ca Comfort Colors (nhãn theo định nghĩa cũ) chỉ vào dữ liệu tìm luật v4.2 khi đã chấm lại (relabel_c1717)."""

    def _kept(self, relabeled):
        import json
        import tempfile
        from unittest import mock

        rows = [{"case_id": "r1", "label": "hop", "design": "a", "product_style": "Hoodie", "color_name": "BLACK"},
                {"case_id": "r2", "label": "khong_hop", "design": "b", "product_style": "Comfort Colors Tee",
                 "color_name": "BLACK"},
                {"case_id": "r3", "label": "hop", "design": "c", "product_style": "C1717", "color_name": "PEPPER"}]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "cases.jsonl"
            path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
            with mock.patch.object(options, "CASES", path):
                return [c["design"] for c in options.history_cases(relabeled=relabeled)]

    def test_comfort_colors_cases_are_held_out_until_rated_again(self):
        self.assertEqual(self._kept(relabeled=set()), ["a"])

    def test_comfort_colors_cases_rated_again_come_back(self):
        self.assertEqual(self._kept(relabeled={"r2"}), ["a", "b"])

    def test_real_rule_finding_data_is_311_cases_plus_comfort_colors_rated_again(self):
        from training.backtracking import relabel_c1717, rule_v4_2

        found = len(options.history_cases()) + len(rule_v4_2.moved_cases())
        self.assertEqual(found, 311 + len(relabel_c1717.load_overrides()))


class VariantTest(unittest.TestCase):
    def test_current_rule_accepts_case_024(self):
        self.assertEqual(options.VARIANTS["v4.1"].zone([CASE_024]), rule_v2.ACCEPT)

    def test_s30_cap_on_line_2b_sends_case_024_to_gpt(self):
        self.assertEqual(options.VARIANTS["A1 2b s30≤0.8"].zone([CASE_024]), rule_v2.ASK)

    def test_lower_s20_on_line_2b_sends_case_024_to_gpt(self):
        self.assertEqual(options.VARIANTS["A2 2b s20≤0.25"].zone([CASE_024]), rule_v2.ASK)

    def test_clean_case_stays_accepted_in_every_variant(self):
        for name, variant in options.VARIANTS.items():
            self.assertEqual(variant.zone([CLEAN]), rule_v2.ACCEPT, name)

    def test_margin_variants_measure_more_hexes(self):
        self.assertEqual(len(options.VARIANTS["B L*±5"].hexes("#5e7461")), 3)
        self.assertEqual(options.VARIANTS["v4.1"].hexes("#5e7461"), ["#5e7461"])


class LightnessTest(unittest.TestCase):
    def test_lightness_keys_cover_close_and_exposed_shares(self):
        self.assertEqual(sorted(options.LIGHTNESS_AT), ["l10", "l15", "l20", "l5"])
        self.assertEqual(sorted(options.LIGHTNESS_EXPOSED_AT), ["le10", "le15", "le20"])

    def test_summary_gives_quantiles_per_label(self):
        rows = [{"label": "hop", "m": {"l10": v}} for v in (0.0, 0.1, 0.2, 0.3)] + \
               [{"label": "khong_hop", "m": {"l10": v}} for v in (0.5, 0.6)]
        found = options.quantiles(rows, "l10")
        self.assertEqual(found["hop"]["n"], 4)
        self.assertEqual(found["khong_hop"]["p50"], 0.55)


if __name__ == "__main__":
    unittest.main()
