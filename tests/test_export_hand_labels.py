"""Test xuất ca Không hợp chấm tay thành dữ liệu."""

import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from training.datasets import export_hand_labels as export  # noqa: E402

PAIR = {"design_id": "abc", "local_path": "data/designs/abc.png", "product_style": "Hoodie",
        "color_name": "BLACK", "color_hex": "#000000"}


class ExportTest(unittest.TestCase):
    def test_keeps_only_rejected_pairs_and_marks_them_hand_rated(self):
        rows = export.to_samples([(PAIR, "khong_hop"), (PAIR, "hop"), (PAIR, "can_nhac")])
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0]["label"], rows[0]["label_source"]), ("khong_hop", "hand_rated"))
        self.assertEqual(rows[0]["files"][0]["local_path"], PAIR["local_path"])


if __name__ == "__main__":
    unittest.main()
