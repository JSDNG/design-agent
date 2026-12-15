"""Test trang ảnh mẫu nhãn đã chốt (training/backtracking/reference_examples.py)."""

import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from training.backtracking import reference_examples  # noqa: E402


def example(pair_id, label, reason="lý do"):
    return {"pair_id": pair_id, "label": label, "color_name": "WHITE", "product_style": "G5000", "reason": reason}


class FinalExamplesTest(unittest.TestCase):
    def test_agreed_keeps_label_and_reason_corrected_takes_new_label_without_old_reason(self):
        pairs = [example("a", "hop"), example("b", "can_nhac"), example("c", "hop", "Đã bán 9 đơn ở màu này"),
                 example("d", "hop")]
        answers = {"a": "dong_y", "b": "khong_hop", "c": "dong_y"}
        found = reference_examples.final_examples(pairs, answers)
        self.assertEqual([(e["id"], e["label"], e["reason"]) for e in found],
                         [("a", "hop", "lý do"), ("c", "hop", ""), ("b", "khong_hop", "")])

    def test_definition_comes_from_the_rating_page(self):
        text = reference_examples.definition()
        self.assertTrue(text.startswith("<p>") and text.endswith("</p>"))
        self.assertIn("Không hợp", text)


if __name__ == "__main__":
    unittest.main()
