"""Test chấm lại ca có thể trái định nghĩa nhãn mới về độ sáng (training/backtracking/relabel_tone.py)."""

import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from training.backtracking import relabel_tone  # noqa: E402


def case(case_id, label, le15=0.0, l15=0.0):
    return {"case_id": case_id, "label": label, "design": f"{case_id}sha", "product_style": "Hoodie",
            "color_name": "SAND", "hex": "#cabfad", "per_hex": [{"le15": le15, "l15": l15}]}


class OverrideTest(unittest.TestCase):
    def test_only_agreed_new_labels_override(self):
        pairs = [{"pair_id": "rl-001", "case_id": "a"}, {"pair_id": "rl-002", "case_id": "b"}]
        overrides, disputed = relabel_tone.agreed(pairs, {"rl-001": "khong_hop", "rl-002": "hop"},
                                                  {"rl-001.png": "khong_hop", "rl-002": "can_nhac"})
        self.assertEqual((overrides, disputed), ({"a": "khong_hop"}, ["rl-002"]))

    def test_apply_replaces_labels_and_keeps_the_old_one(self):
        cases = relabel_tone.apply([case("a", "hop"), case("b", "hop")], {"a": "khong_hop"})
        self.assertEqual([(c["label"], c.get("label_before")) for c in cases], [("khong_hop", "hop"), ("hop", None)])

    def test_round_two_human_verdict_is_final_for_disputed_pairs(self):
        pairs = [{"pair_id": "rl-001", "case_id": "a"}, {"pair_id": "rl-002", "case_id": "b"},
                 {"pair_id": "rl-003", "case_id": "c"}]
        overrides = relabel_tone.final({"a": "khong_hop"}, ["rl-002", "rl-003"], pairs, {"rl-002.png": "hop"})
        self.assertEqual(overrides, {"a": "khong_hop", "b": "hop"})


if __name__ == "__main__":
    unittest.main()
