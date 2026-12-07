"""Test chọn mẫu và đọc HEX của training/datasets/build_hop_samples.py."""

import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "training/datasets"))

import build_hop_samples as hop  # noqa: E402


def case(url, group, color, orders=3):
    return hop.Candidate(url, group, color, orders)


class SelectTest(unittest.TestCase):
    def test_groups_are_balanced_before_one_group_takes_more(self):
        pool = [case(f"a{i}", "A", f"C{i}") for i in range(10)] + [case("b0", "B", "RED"), case("b1", "B", "RED")]
        picked = hop.select(pool, 4)
        self.assertEqual(sorted(c.group for c in picked), ["A", "A", "B", "B"])

    def test_colors_are_spread_inside_a_group(self):
        pool = [case("1", "A", "BLACK"), case("2", "A", "BLACK"), case("3", "A", "WHITE")]
        self.assertEqual(sorted(c.color for c in hop.select(pool, 2)), ["BLACK", "WHITE"])

    def test_one_case_per_design(self):
        pool = [case("same", "A", "BLACK"), case("same", "A", "WHITE")]
        self.assertEqual(len(hop.select(pool, 5)), 1)


class HexTest(unittest.TestCase):
    CELL = "#111111 [FP-93: C1717,B3001] | #222222 [FP-93/FP-94: 5000,G5000]"

    def test_prefers_hex_of_the_garment_style(self):
        refs = hop.parse_hex_cell(self.CELL)
        self.assertEqual(hop.hexes_for_group(refs, "Gildan 5000 tee"), (["#222222"], True))

    def test_unknown_style_keeps_all_hexes_and_says_so(self):
        refs = hop.parse_hex_cell(self.CELL)
        self.assertEqual(hop.hexes_for_group(refs, "Baby tee"), (["#111111", "#222222"], False))


class UrlTest(unittest.TestCase):
    def test_only_known_https_hosts(self):
        self.assertTrue(hop.allowed_url("https://zipimgs.com/supover/designs/a.png"))
        self.assertFalse(hop.allowed_url("http://zipimgs.com/a.png"))
        self.assertFalse(hop.allowed_url("https://example.com/a.png"))


if __name__ == "__main__":
    unittest.main()
