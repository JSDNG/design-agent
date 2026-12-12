"""Test đóng gói đầu vào cho phiên chấm mù."""

import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from evaluation.evaluators import judge_pack  # noqa: E402


def record(run_id, sample_id, ms, rule="v3", dataset="trace-v0.2"):
    return {"run_id": run_id, "dataset_version": dataset, "rule_version": rule, "sample_id": sample_id, "latency_ms": ms}


def result(sample_id, label="hop", source="code"):
    return {"sample_id": sample_id, "design_id": "d", "design_version": "sha-full", "product_style": "Hoodie",
            "color_id": "BLACK", "status": "completed", "label": label, "score": 9.0, "reason_codes": [], "reasons": [],
            "decision_source": source, "rule_version": "v3",
            "metrics": {"delta_e": 40.0, "submerged_area_percent": 1.0, "per_hex": [{"secret": 1}]}}


class LatencyTest(unittest.TestCase):
    def test_adds_latest_tool_a_and_tool_b_time_for_the_same_rule_and_dataset(self):
        runs = [record("20261209T010000Z-tool_a-v3", "s1", 100), record("20261209T020000Z-tool_a-v3", "s1", 300),
                record("20261209T030000Z-tool_b-v3", "s1", 5000), record("20261209T040000Z-tool_a-v2", "s1", 9, rule="v2"),
                record("20261209T050000Z-tool_a-v3", "s1", 7, dataset="trace-v0.1")]
        self.assertEqual(judge_pack.latencies(runs, "v3", "trace-v0.2"), {"s1": 5300})

    def test_only_tool_b_runs_of_the_chosen_prompt_count(self):
        runs = [record("20261209T010000Z-tool_a-v3", "s1", 100), record("20261209T020000Z-tool_b-v3-p1", "s1", 5000),
                record("20261209T030000Z-tool_b-v3-p2", "s1", 7000), record("20261209T040000Z-tool_b-v3-p3", "s1", 1)]
        self.assertEqual(judge_pack.latencies(runs, "v3", "trace-v0.2", prompt="p1"), {"s1": 5100})
        self.assertEqual(judge_pack.latencies(runs, "v3", "trace-v0.2", prompt="p2"), {"s1": 7100})


class ItemTest(unittest.TestCase):
    def test_shows_answer_and_agent_output_without_file_links_or_raw_measures(self):
        case = {"case_id": "s1", "local_path": "data/designs/x.png", "product_style": "Hoodie", "color_name": "BLACK"}
        found = judge_pack.item(case, {"label": "khong_hop", "label_source": "hand_rated"}, result("s1"), 1234.5)
        self.assertEqual(found["image"], "images/s1.png")
        self.assertEqual(found["answer"], {"label": "khong_hop", "source": "hand_rated"})
        self.assertEqual(found["agent"]["label"], "hop")
        self.assertEqual(found["agent"]["latency_ms"], 1234.5)
        text = repr(found)
        for hidden in ("local_path", "data/designs", "per_hex", "design_version", "sha-full"):
            self.assertNotIn(hidden, text)

    def test_case_without_agent_answer_is_marked_unfinished(self):
        unfinished = {**result("s2"), "status": "needs_vision", "label": None, "score": None, "decision_source": None}
        case = {"case_id": "s2", "local_path": "p", "product_style": "Hoodie", "color_name": "BLACK"}
        found = judge_pack.item(case, {"label": "hop", "label_source": "fulfilled_orders_ge_3"}, unfinished, None)
        self.assertEqual((found["agent"]["status"], found["agent"]["label"]), ("needs_vision", None))


class GuideTest(unittest.TestCase):
    def test_guide_says_which_fields_the_seller_sees(self):
        guide = judge_pack.GUIDE.format(round_name="V", cases=1)
        self.assertIn("Seller chỉ thấy", guide)
        for field in ("label", "score", "reasons", "reason_codes", "metrics"):
            self.assertIn(f"`{field}`", guide)


    def test_guide_uses_the_approved_label_definition(self):
        guide = " ".join(judge_pack.GUIDE.format(round_name="V", cases=1).split())
        for rule in ("chi tiết phụ", "gần cùng độ sáng", "phối màu theo áo", "không áp dụng cho chữ chính", "lẫn vào áo tối", "lấy màu áo làm phần tối",
                     "cham_lai_trace_v0.3"):
            self.assertIn(rule, guide)
        self.assertNotIn("chỉ xét chữ và hình chính", guide)


class SummaryTest(unittest.TestCase):
    def test_counts_vision_share_and_unfinished_cases(self):
        items = [{"agent": {"status": "completed", "decision_source": "code", "latency_ms": 100}},
                 {"agent": {"status": "completed", "decision_source": "gpt_vision", "latency_ms": 9000}},
                 {"agent": {"status": "error", "decision_source": None, "latency_ms": 50}}]
        found = judge_pack.summary(items)
        self.assertEqual((found["cases"], found["sent_to_gpt"], found["unfinished"]), (3, 2, 1))
        self.assertEqual(found["latency_ms_p50"], 100)


if __name__ == "__main__":
    unittest.main()
