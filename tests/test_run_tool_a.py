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


class PathsTest(unittest.TestCase):
    def test_trace_v0_4_is_current_and_writes_its_own_report(self):
        self.assertEqual(run_tool_a.CURRENT, "trace-v0.4")
        paths = run_tool_a.paths("trace-v0.4")
        self.assertEqual(paths.trace, run_tool_a.ROOT / "data/evaluation/trace_v0.4")
        self.assertEqual((paths.out, paths.runs), (paths.trace / "tool_a", paths.trace / "runs.jsonl"))
        self.assertEqual(paths.report, run_tool_a.ROOT / "docs/reports/p05-tool-a-trace-v0.4.md")

    def test_older_traces_keep_their_report(self):
        for version in ("trace-v0.2", "trace-v0.3"):
            self.assertEqual(run_tool_a.paths(version).report, run_tool_a.ROOT / "docs/reports/p05-tool-a-trace.md")

    def test_module_names_point_at_the_current_trace_for_tool_b_and_judge_pack(self):
        self.assertEqual((run_tool_a.TRACE, run_tool_a.OUT, run_tool_a.RUNS, run_tool_a.REPORT),
                         tuple(run_tool_a.paths(run_tool_a.CURRENT)))

    def test_unknown_trace_is_refused(self):
        with self.assertRaises(KeyError):
            run_tool_a.paths("trace-v9")


if __name__ == "__main__":
    unittest.main()
