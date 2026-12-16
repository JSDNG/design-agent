"""Test bảng màu chuẩn mỗi hãng một file (training/datasets/standard_colors.py) và tra hex theo kiểu áo."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "training/datasets"))

import standard_colors  # noqa: E402

KNOWN = ["BLACK", "CARDINAL RED", "SAFETY ORANGE", "TEXAS ORANGE", "SPORT GREY", "PEPPER"]
ALIASES = {"SORANGE": "SAFETY ORANGE", "TORANGE": "TEXAS ORANGE"}
GILDAN = standard_colors.Source("Gildan", Path("gildan.csv"))
COMFORT = standard_colors.Source("Comfort Colors", Path("comfort.csv"))


def saved(folder, records, name):
    path = Path(folder) / name
    standard_colors.write_snapshot(records, path)
    return path
RAW_COMFORT = [
    ["Style Code", "Product Type", "Color Code", "Hex", "Color 1", "S"],
    ["C1717", "TSHIRT", "PEPPER_CC", "#4F4C4A", "", "1"],
]
RAW = [
    ["", "", "FlashPOD\nVariant ID", "", ""],
    ["Style Code", "Product Type", "Color Code", "Hex", "Color 1", "S"],
    ["G5000", "TSHIRT", "BLACK_GD", "#25282A", "", "1"],
    ["G5000", "TSHIRT", "CARDINALRED_GD", "#C41E3A", "", "2"],
    ["G2400", "LONGSLEEVE", "CARDINAL RED_GD", "#8A1538", "", "3"],
    ["G2400", "LONGSLEEVE", "S ORANGE_GD", "#E5801C", "", "4"],
    ["G5000B", "YOUTH TSHIRT", "TORANGE_GD", "#B65A30", "", "5"],
    ["", "", "", "", "", ""],
]


class ColorNameTest(unittest.TestCase):
    def test_code_without_spaces_matches_known_name(self):
        self.assertEqual(standard_colors.color_name("SPORTGREY_GD", KNOWN), "SPORT GREY")

    def test_code_with_spaces_matches_known_name(self):
        self.assertEqual(standard_colors.color_name("CARDINAL RED_GD", KNOWN), "CARDINAL RED")

    def test_abbreviated_codes_use_the_alias_list(self):
        self.assertEqual(standard_colors.color_name("S ORANGE_GD", KNOWN, ALIASES), "SAFETY ORANGE")
        self.assertEqual(standard_colors.color_name("TORANGE_GD", KNOWN, ALIASES), "TEXAS ORANGE")

    def test_aliases_belong_to_their_source_only(self):
        with self.assertRaises(ValueError):
            standard_colors.color_name("SORANGE_CC", KNOWN)

    def test_unknown_code_is_an_error_not_a_guess(self):
        with self.assertRaises(ValueError):
            standard_colors.color_name("MYSTERY_GD", KNOWN)


class ParseRawTest(unittest.TestCase):
    def test_reads_rows_after_the_header_and_skips_blank_rows(self):
        records = standard_colors.parse_raw(RAW, ALIASES, KNOWN)
        self.assertEqual(records[0], {"style_code": "G5000", "product_type": "TSHIRT", "color_code": "BLACK_GD",
                                      "color_name": "BLACK", "hex": "#25282a"})
        self.assertEqual(len(records), 5)

    def test_bad_hex_is_an_error(self):
        rows = RAW[:2] + [["G5000", "TSHIRT", "BLACK_GD", "25282A", "", "1"]]
        with self.assertRaises(ValueError):
            standard_colors.parse_raw(rows, ALIASES, KNOWN)

    def test_same_style_and_colour_with_two_hexes_is_an_error(self):
        rows = RAW[:3] + [["G5000", "TSHIRT", "BLACK_GD", "#000000", "", "9"]]
        with self.assertRaises(ValueError):
            standard_colors.parse_raw(rows, ALIASES, KNOWN)


class SourcesTest(unittest.TestCase):
    """Mỗi hãng một file bảng chuẩn riêng; code gộp lại khi đọc."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name
        self.gildan = GILDAN._replace(snapshot=saved(self.folder, standard_colors.parse_raw(RAW, ALIASES, KNOWN),
                                                     "g.csv"))

    def comfort(self, rows):
        return COMFORT._replace(snapshot=saved(self.folder, standard_colors.parse_raw(rows, (), KNOWN), "c.csv"))

    def test_brand_file_has_no_brand_column(self):
        self.assertNotIn("brand", standard_colors.COLUMNS)

    def test_rows_of_all_brands_are_merged_with_their_brand(self):
        rows = standard_colors.read_rows([self.gildan, self.comfort(RAW_COMFORT)])
        self.assertEqual({r["brand"] for r in rows}, {"Gildan", "Comfort Colors"})
        self.assertEqual(len(rows), 6)

    def test_style_code_in_two_brand_files_is_an_error(self):
        clash = [RAW_COMFORT[0], ["G5000", "TSHIRT", "PEPPER_CC", "#4f4c4a"]]
        with self.assertRaises(ValueError):
            standard_colors.read_rows([self.gildan, self.comfort(clash)])

    def test_same_colour_name_in_two_brands_keeps_both_hexes_apart(self):
        comfort = self.comfort([RAW_COMFORT[0], ["C1717", "TSHIRT", "BLACK_CC", "#2d2926", "", "1"]])
        table = standard_colors.load([self.gildan, comfort])
        self.assertEqual((table["G5000"]["BLACK"], table["C1717"]["BLACK"]), ("#25282a", "#2d2926"))

    def test_brands_marked_as_error_are_not_used(self):
        status = {"Gildan": {"snapshot": "g.csv", "status": "moi"}, "X": {"snapshot": "x.csv", "status": "loi"}}
        self.assertEqual(standard_colors.sources(status, self.folder),
                         (standard_colors.Source("Gildan", Path(self.folder) / "g.csv", "moi"),))


class LookupTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        source = GILDAN._replace(snapshot=saved(folder.name, standard_colors.parse_raw(RAW, ALIASES, KNOWN), "g.csv"))
        self.table = standard_colors.load([source])

    def test_snapshot_round_trip(self):
        self.assertEqual(self.table["G5000"], {"BLACK": "#25282a", "CARDINAL RED": "#c41e3a"})

    def test_product_style_uses_its_own_style_code(self):
        self.assertEqual(standard_colors.for_product(self.table, "T-Shirt")["CARDINAL RED"], ["#c41e3a"])
        self.assertEqual(standard_colors.for_product(self.table, "Long Sleeve")["CARDINAL RED"], ["#8a1538"])

    def test_youth_merges_the_youth_style_codes(self):
        self.assertEqual(standard_colors.for_product(self.table, "Youth"), {"TEXAS ORANGE": ["#b65a30"]})

    def test_style_code_is_accepted_as_is(self):
        self.assertEqual(standard_colors.for_product(self.table, "G2400"),
                         {"CARDINAL RED": ["#8a1538"], "SAFETY ORANGE": ["#e5801c"]})

    def test_product_name_maps_to_one_code_only_when_unambiguous(self):
        self.assertEqual(standard_colors.code_for("Hoodie"), "G18500")
        self.assertEqual(standard_colors.code_for("G5000L"), "G5000L")
        self.assertIsNone(standard_colors.code_for("Youth"))
        self.assertEqual(standard_colors.code_for("Comfort Colors Tee"), "C1717")
        self.assertIsNone(standard_colors.code_for("Loại áo lạ"))

    def test_product_without_standard_table_gets_nothing(self):
        self.assertEqual(standard_colors.for_product(self.table, "Loại áo lạ"), {})


class ToneTest(unittest.TestCase):
    def test_tone_follows_lightness(self):
        self.assertEqual(standard_colors.tone_of("WHITE", "#ffffff"), "light")
        self.assertEqual(standard_colors.tone_of("BLACK", "#25282a"), "dark")
        self.assertEqual(standard_colors.tone_of("GRAVEL", "#888b8d"), "all")

    def test_manual_choice_wins_over_lightness(self):
        self.assertEqual(standard_colors.tone_of("SPORT GREY", "#97999b"), "light")

    def test_snapshot_has_no_tone_column(self):
        self.assertNotIn("tone", standard_colors.COLUMNS)

if __name__ == "__main__":
    unittest.main()
