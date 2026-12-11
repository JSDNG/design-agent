"""Test nhật ký chạy: mỗi lần chạy nối thêm, không ghi đè."""

import json
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from evaluation.evaluators import trace_log  # noqa: E402

RESULT = {"sample_id": "trace-v0-001", "rule_version": "v0", "status": "completed", "label": "hop"}


class TraceLogTest(unittest.TestCase):
    def test_record_follows_trace_record_contract(self):
        record = trace_log.record("run-1", "trace-v0.1", RESULT, 12.345, model_version="gpt-x")
        self.assertEqual(set(record), {"run_id", "dataset_version", "rule_version", "model_version", "sample_id", "result",
                                       "latency_ms", "usage", "error"})
        self.assertEqual((record["sample_id"], record["rule_version"], record["latency_ms"]), ("trace-v0-001", "v0", 12.3))

    def test_error_status_is_copied_to_error_field(self):
        record = trace_log.record("r", "d", {**RESULT, "status": "error", "note": "hết hạn mức"}, 1)
        self.assertEqual(record["error"], "hết hạn mức")

    def test_runs_are_appended_never_overwritten(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "runs.jsonl"
            trace_log.append(path, [trace_log.record("a", "d", RESULT, 1)])
            trace_log.append(path, [trace_log.record("b", "d", RESULT, 1)])
            runs = [json.loads(line)["run_id"] for line in path.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(runs, ["a", "b"])
            self.assertEqual([r["run_id"] for r in trace_log.read(path, "b")], ["b"])

    def test_run_id_carries_time_and_tool(self):
        moment = datetime(2026, 12, 9, 10, 30, 5, tzinfo=timezone.utc)
        self.assertEqual(trace_log.new_run_id("tool_a", "v0", now=moment), "20261209T103005Z-tool_a-v0")


if __name__ == "__main__":
    unittest.main()
