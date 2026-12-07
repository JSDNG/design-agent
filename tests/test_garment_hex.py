"""Test chọn hex đại diện."""

import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.color_analysis import garment_hex  # noqa: E402


class RepresentativeTest(unittest.TestCase):
    def test_ignores_the_outlying_hex(self):
        self.assertEqual(garment_hex.representative(["#101010", "#121212", "#ff0000"]), "#121212")


if __name__ == "__main__":
    unittest.main()
