"""Test phân tích câu trả lời chấm tay."""

import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from training.backtracking import analyze_ratings as analyze  # noqa: E402


class ParseTest(unittest.TestCase):
    def test_reads_verdicts_and_skips_unrated(self):
        text = 'pair_id,verdict,note\np001,hop,""\np002,,""\n'
        self.assertEqual(analyze.parse_answers(text), {"p001": "hop"})

    def test_unknown_verdict_is_rejected(self):
        with self.assertRaises(ValueError):
            analyze.parse_answers('pair_id,verdict,note\np001,ok,""\n')


class RepeatTest(unittest.TestCase):
    def test_later_label_wins_and_repeats_are_compared(self):
        first = [({"local_path": "a", "color_hex": "#000000"}, "hop"), ({"local_path": "b", "color_hex": "#000000"}, "hop")]
        second = [({"local_path": "a", "color_hex": "#000000"}, "khong_hop")]
        merged, repeats = analyze.combine_batches([first, second])
        self.assertEqual([verdict for _, verdict in merged], ["khong_hop", "hop"])
        self.assertEqual(repeats, [("hop", "khong_hop")])


class CutTest(unittest.TestCase):
    def test_finds_cut_and_direction(self):
        cut = analyze.best_cut([0.1, 0.2, 0.8, 0.9], [False, False, True, True])
        self.assertEqual((cut.accuracy, cut.sign, round(cut.value, 2)), (1.0, 1, 0.5))
        self.assertEqual(analyze.best_cut([9, 8, 2, 1], [False, False, True, True]).sign, -1)

    def test_leave_one_out_is_not_fooled_by_a_lucky_fit(self):
        values, positive = [1, 2, 3, 4], [False, True, False, True]
        self.assertLess(analyze.leave_one_out(values, positive), analyze.best_cut(values, positive).accuracy)


if __name__ == "__main__":
    unittest.main()
