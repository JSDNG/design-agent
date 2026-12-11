"""Test quét thư mục bảng màu chuẩn (training/datasets/scan_standard_colors.py): thả file FlashPOD vào là dựng."""

import csv
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "training/datasets"))

import scan_standard_colors as scan  # noqa: E402
import standard_colors  # noqa: E402

KNOWN = ["BLACK", "WHITE", "PEPPER", "SAFETY ORANGE"]
HEADER = [["", "", "FlashPOD\nVariant ID", ""], ["Style Code", "Product Type", "Color Code", "Hex", "Color 1", "S"]]
GILDAN = HEADER + [["G5000", "TSHIRT", "BLACK_GD", "#25282A", "", "1"], ["G5000", "TSHIRT", "WHITE_GD", "#FFFFFF", "", "2"]]
COMFORT = HEADER + [["C1717", "TSHIRT", "PEPPER_CC", "#4F4C4A", "", "1"], ["C1717", "TSHIRT", "BLACK_CC", "#2D2926", "", "2"]]
GILDAN_NAME = "FlashPOD_Variant ID - Variant ID - Gildan.csv"
COMFORT_NAME = "FlashPOD_Variant ID - Variant ID - Comfort Color.csv"


def put(folder, name, rows):
    with (Path(folder) / name).open("w", encoding="utf-8", newline="") as handle:
        csv.writer(handle).writerows(rows)


class BrandNameTest(unittest.TestCase):
    def test_brand_is_the_part_after_the_last_dash(self):
        self.assertEqual(scan.brand_of(GILDAN_NAME), "Gildan")
        self.assertEqual(scan.brand_of(COMFORT_NAME), "Comfort Color")

    def test_file_without_dash_uses_its_name(self):
        self.assertEqual(scan.brand_of("Bella Canvas.csv"), "Bella Canvas")

    def test_snapshot_name_is_a_slug(self):
        self.assertEqual(scan.slug("Comfort Color"), "comfort-color")


class ScanTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.raw = Path(folder.name) / "goc"
        self.out = Path(folder.name) / "chuan"
        self.raw.mkdir()
        put(self.raw, GILDAN_NAME, GILDAN)

    def run_scan(self, status=None, today="2026-12-11"):
        return scan.scan(self.raw, self.out, status or {}, KNOWN, today)

    def test_new_file_gets_a_snapshot_and_status_new(self):
        status = self.run_scan()
        self.assertEqual(status["Gildan"]["status"], "moi")
        self.assertEqual(status["Gildan"]["snapshot"], "gildan.csv")
        self.assertEqual(status["Gildan"]["style_codes"], ["G5000"])
        rows = standard_colors.read_rows(standard_colors.sources(status, self.out))
        self.assertEqual([(r["brand"], r["color_name"]) for r in rows], [("Gildan", "BLACK"), ("Gildan", "WHITE")])

    def test_every_file_in_the_folder_is_picked_up(self):
        put(self.raw, COMFORT_NAME, COMFORT)
        status = self.run_scan()
        self.assertEqual(sorted(status), ["Comfort Color", "Gildan"])
        self.assertTrue((self.out / "comfort-color.csv").exists())

    def test_trained_brand_with_unchanged_file_keeps_its_status(self):
        status = scan.set_status(self.run_scan(), "Gildan", "da_training", "v0.2.0", "2026-12-20")
        again = self.run_scan(status, today="2026-12-30")
        self.assertEqual((again["Gildan"]["status"], again["Gildan"]["status_date"]), ("da_training", "2026-12-20"))

    def test_changed_file_goes_back_to_new(self):
        status = scan.set_status(self.run_scan(), "Gildan", "da_training", "v0.2.0", "2026-12-20")
        put(self.raw, GILDAN_NAME, GILDAN[:-1] + [["G5000", "TSHIRT", "WHITE_GD", "#FAFAFA", "", "2"]])
        self.assertEqual(self.run_scan(status)["Gildan"]["status"], "moi")

    def test_unknown_colour_code_marks_the_brand_as_error_and_keeps_others(self):
        put(self.raw, COMFORT_NAME, COMFORT + [["C1717", "TSHIRT", "MYSTERY_CC", "#123456", "", "3"]])
        status = self.run_scan()
        self.assertEqual(status["Comfort Color"]["status"], "loi")
        self.assertIn("MYSTERY_CC", status["Comfort Color"]["error"])
        self.assertEqual(status["Gildan"]["status"], "moi")
        self.assertEqual([s.brand for s in standard_colors.sources(status, self.out)], ["Gildan"])

    def test_aliases_written_in_the_status_fix_an_error(self):
        put(self.raw, COMFORT_NAME, COMFORT + [["C1717", "TSHIRT", "SORANGE_CC", "#e5801c", "", "3"]])
        status = self.run_scan()
        status["Comfort Color"]["aliases"] = {"SORANGE": "SAFETY ORANGE"}
        self.assertEqual(self.run_scan(status)["Comfort Color"]["status"], "moi")

    def test_brand_without_raw_file_on_this_machine_is_kept(self):
        status = self.run_scan()
        (self.raw / GILDAN_NAME).unlink()
        self.assertEqual(self.run_scan(status)["Gildan"], status["Gildan"])

    def test_style_code_in_two_brands_is_an_error(self):
        put(self.raw, COMFORT_NAME, HEADER + [["G5000", "TSHIRT", "PEPPER_CC", "#4F4C4A", "", "1"]])
        with self.assertRaises(ValueError):
            self.run_scan()

    def test_unknown_status_is_refused(self):
        with self.assertRaises(ValueError):
            scan.set_status(self.run_scan(), "Gildan", "xong", "", "2026-12-20")

    def test_untrained_lists_brands_not_trained(self):
        status = scan.set_status(self.run_scan(), "Gildan", "dang_training", "", "2026-12-20")
        self.assertEqual(standard_colors.untrained(status), ["Gildan"])


class RealFolderTest(unittest.TestCase):
    def test_every_brand_in_the_status_has_its_snapshot(self):
        sources = standard_colors.sources()
        self.assertTrue(sources)
        for source in sources:
            self.assertTrue(source.snapshot.exists(), source.snapshot)


if __name__ == "__main__":
    unittest.main()
