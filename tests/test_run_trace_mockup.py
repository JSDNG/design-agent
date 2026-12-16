"""Test lệnh chạy agent trên bộ test trace-v0.5 ảnh mockup (evaluation/evaluators/run_trace_mockup.py)."""

import collections
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from evaluation.evaluators import run_trace_mockup  # noqa: E402

PAIR = {"pair_id": "t5-001", "design_id": "abc", "local_path": "data/designs/abc.png", "product_style": "G5000",
        "color_name": "BLACK", "color_hex": "#25282A"}
HARD = {"sample_id": "t5-001", "design_id": "abc", "design_version": "sha", "product_style": "G5000",
        "color_id": "BLACK", "status": "needs_vision", "label": None, "score": None, "reason_codes": [], "reasons": [],
        "decision_source": None, "rule_version": "v4.2", "note": "Chưa đủ rõ",
        "metrics": {"delta_e": 15.0, "submerged_area_percent": 50.0, "has_opaque_background": False,
                    "lightness_submerged_by_delta": {"15": 37.6}}}
ANSWER = {"label": "can_nhac", "score": 5, "reason_codes": ["chim_vien_manh"], "reasons": ["Viền đen chìm trên áo đen"]}


def result(sample_id, label, source="code"):
    return {"sample_id": sample_id, "status": "completed", "label": label, "decision_source": source}


class CasesTest(unittest.TestCase):
    def test_pair_becomes_a_case_keyed_by_pair_id(self):
        case = run_trace_mockup.case_from_pair(PAIR)
        self.assertEqual(case["case_id"], "t5-001")
        self.assertEqual((case["product_style"], case["color_name"], case["local_path"]),
                         ("G5000", "BLACK", "data/designs/abc.png"))


class ReviewTest(unittest.TestCase):
    def test_hard_cases_are_sent_on_the_mockup_with_the_mockup_prompt(self):
        sent = []

        def ask(image, prompt, schema):
            sent.append((Path(image).name, prompt))
            return ANSWER

        decided = result("t5-002", "hop")
        reviewed = run_trace_mockup.review(HARD, Path("imgs"), ask, rules=None)
        self.assertEqual(sent[0][0], "t5-001.png")
        self.assertTrue(sent[0][1].startswith("Ảnh là mockup"))
        self.assertEqual((reviewed["label"], reviewed["decision_source"]), ("can_nhac", "gpt_vision"))
        self.assertIs(run_trace_mockup.review(decided, Path("imgs"), ask, rules=None), decided)
        self.assertEqual(len(sent), 1)

    def test_only_unfinished_hard_cases_are_pending(self):
        results = [HARD, result("t5-002", "hop"), {**HARD, "sample_id": "t5-003"}]
        done = {"t5-003": result("t5-003", "hop", "gpt_vision")}
        self.assertEqual([r["sample_id"] for r in run_trace_mockup.pending(results, done)], ["t5-001"])


class LabelsTest(unittest.TestCase):
    def test_agreed_pairs_get_the_label_and_disagreements_need_a_referee(self):
        pairs = [{"pair_id": p} for p in ("a", "b", "c", "d")]
        first = {"a": "hop", "b": "hop", "c": "khong_hop"}
        second = {"a": "hop", "b": "can_nhac", "c": "can_nhac", "d": "hop"}
        labels, unresolved = run_trace_mockup.final_labels(pairs, first, second, referee={"c": "khong_hop"})
        self.assertEqual(labels, {"a": "hop", "c": "khong_hop"})
        self.assertEqual(unresolved, {"b": "hai người lệch, chưa có trọng tài", "d": "thiếu người chấm"})

    def test_referee_cannot_overrule_two_raters_who_agree(self):
        labels, _ = run_trace_mockup.final_labels([{"pair_id": "a"}], {"a": "hop"}, {"a": "hop"},
                                                  referee={"a": "khong_hop"})
        self.assertEqual(labels, {"a": "hop"})


class ScoreTest(unittest.TestCase):
    def test_counts_matches_heavy_errors_and_unscored_cases(self):
        results = [result("a", "hop"), result("b", "hop", "gpt_vision"), result("c", "can_nhac", "gpt_vision"),
                   result("d", "khong_hop"), {**HARD, "sample_id": "e", "status": "error"}, result("f", "hop")]
        labels = {"a": "hop", "b": "khong_hop", "c": "khong_hop", "d": "hop", "e": "hop"}
        score = run_trace_mockup.score(results, labels)
        self.assertEqual(score["cases"], 5)
        self.assertEqual(score["matched"], 1)
        self.assertEqual(score["heavy_errors"], ["b"])
        self.assertEqual(score["khong_hop_to_can_nhac"], ["c"])
        self.assertEqual(score["hop_downgraded"], ["d"])
        self.assertEqual(score["unfinished"], ["e"])
        self.assertEqual(score["table"]["hop"]["khong_hop"], 1)
        self.assertEqual(score["by_source"], {"code": 2, "gpt_vision": 2})
        self.assertEqual((score["khong_hop_cases"], score["caught"], score["hop_cases"]), (2, 0, 3))  # e: Hợp, chưa có kết quả


class GateTest(unittest.TestCase):
    def test_heavy_errors_are_measured_against_khong_hop_cases(self):
        score = {"cases": 150, "matched": 120, "heavy_errors": ["x"], "khong_hop_to_can_nhac": [], "hop_downgraded": [],
                 "unfinished": [], "table": {k: collections.Counter() for k in run_trace_mockup.LABEL_ORDER}, "by_source": {},
                 "khong_hop_cases": 40, "caught": 38, "hop_cases": 80}
        text = "\n".join(run_trace_mockup.render(score, {}, 0.02))
        self.assertIn("lỗi nặng 1/40 ca Không hợp (2.5%)", text)
        self.assertIn("chưa đạt", text)
        self.assertIn("bắt được màu chìm 38/40", text)
        self.assertIn("hạ nhầm màu Hợp 0/80", text)


class TestSetsTest(unittest.TestCase):
    def test_c1717_set_has_its_own_folder_lock_and_version(self):
        from training.backtracking import trace_c1717

        sets = run_trace_mockup.TEST_SETS
        c1717, v05 = sets["trace-c1717-v0.1"](), sets["trace-v0.5"]()
        self.assertEqual((c1717.version, c1717.folder), (trace_c1717.VERSION, trace_c1717.FOLDER))
        self.assertEqual(c1717.lock, trace_c1717.FOLDER / "agent" / "da-doi-chieu.json")
        self.assertNotEqual(c1717.lock, v05.lock)
        self.assertEqual(len(c1717.bestsellers), 14)
        self.assertEqual(c1717.results_path("v4.2", "codex"),
                         trace_c1717.FOLDER / "agent" / f"results-v4.2-{run_trace_mockup.PROMPT_VERSION}-codex.jsonl")

    def test_render_names_the_test_set_being_measured(self):
        score = {"cases": 1, "matched": 1, "heavy_errors": [], "khong_hop_to_can_nhac": [], "hop_downgraded": [],
                 "unfinished": [], "table": {k: collections.Counter() for k in run_trace_mockup.LABEL_ORDER},
                 "by_source": {}, "khong_hop_cases": 1, "caught": 1, "hop_cases": 0}
        text = "\n".join(run_trace_mockup.render(score, {}, 0.02, version="trace-c1717-v0.1"))
        self.assertTrue(text.startswith("trace-c1717-v0.1 mockup"))


class BreakdownTest(unittest.TestCase):
    def test_heavy_errors_and_downgrades_are_split_by_group(self):
        results = [{**result("a", "hop"), "color_id": "BLACK"},
                   {**result("b", "hop", "gpt_vision"), "color_id": "IVORY"},
                   {**result("c", "khong_hop"), "color_id": "IVORY"},
                   {**result("d", "khong_hop", "gpt_vision"), "color_id": "BLACK"}]
        labels = {"a": "hop", "b": "khong_hop", "c": "khong_hop", "d": "hop"}
        by_source = run_trace_mockup.breakdown(results, labels, lambda r: r["decision_source"])
        self.assertEqual(by_source["code"], {"khong_hop": 1, "heavy": [], "hop": 1, "downgraded": []})
        self.assertEqual(by_source["gpt_vision"], {"khong_hop": 1, "heavy": ["b"], "hop": 1, "downgraded": ["d"]})
        by_color = run_trace_mockup.breakdown(results, labels, lambda r: r["color_id"] in {"BLACK"})
        self.assertEqual(by_color[True]["downgraded"], ["d"])
        self.assertEqual(by_color[False]["heavy"], ["b"])


class RunOnceTest(unittest.TestCase):
    def test_a_new_version_cannot_run_on_a_test_set_already_compared(self):
        import tempfile

        with tempfile.TemporaryDirectory() as folder:
            lock = Path(folder, "da-doi-chieu.json")
            run_trace_mockup.check_not_compared(lock, "v4.2-p7-codex")
            run_trace_mockup.mark_compared(lock, "v4.2-p7-codex")
            run_trace_mockup.check_not_compared(lock, "v4.2-p7-codex")  # cùng bản: chỉ chạy nốt ca còn thiếu
            with self.assertRaises(SystemExit) as stopped:
                run_trace_mockup.check_not_compared(lock, "v4.2-p8-codex")
        self.assertIn("bộ test kế tiếp", str(stopped.exception))


if __name__ == "__main__":
    unittest.main()
