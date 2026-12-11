"""Test đọc bảng hex tạm dùng (training/datasets/hex_table.py)."""

import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "training/datasets"))

import hex_table  # noqa: E402

TABLE = ("| Màu | Hex (xưởng nguồn) | Tone |\n|---|---|---|\n"
         "| NAVY | #0c2340 (FP-93), #1a2237 (FP-94) | dark |\n| DARK GREEN | null | dark |\n")


class ParseReferencesTest(unittest.TestCase):
    def test_reads_names_and_hexes_and_keeps_colors_without_hex(self):
        self.assertEqual(hex_table.parse_references(TABLE),
                         {"NAVY": ["#0c2340", "#1a2237"], "DARK GREEN": []})

    def test_real_table_is_readable(self):
        if not hex_table.PATH.exists():
            self.skipTest("docs/data không được commit")
        self.assertGreater(len(hex_table.load()), 200)


if __name__ == "__main__":
    unittest.main()
