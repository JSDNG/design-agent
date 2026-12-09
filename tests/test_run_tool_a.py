"""Test đối chiếu kết quả tool A với nhãn."""

import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from evaluation.evaluators import run_tool_a  # noqa: E402


class SummarizeTest(unittest.TestCase):
    def test_counts_human_labels_per_tool_decision(self):
        results = [{"sample_id": "a", "label": "hop"}, {"sample_id": "b", "label": None}]
        table = run_tool_a.summarize(results, {"a": "khong_hop", "b": "can_nhac"})
        self.assertEqual((table["hop"]["khong_hop"], table[None]["can_nhac"]), (1, 1))


if __name__ == "__main__":
    unittest.main()
