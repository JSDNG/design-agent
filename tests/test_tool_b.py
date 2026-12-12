"""Test tool B: GPT xem ảnh ca khó. Không gọi mạng."""

import json
import subprocess
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agents.color_classifier import vision  # noqa: E402
from providers import codex  # noqa: E402

ANSWER = {"label": "khong_hop", "score": 3, "reason_codes": ["chim_net_chinh"], "reasons": ["Chữ đen chìm trên áo Navy"]}
PENDING = {"sample_id": "s1", "design_id": "d1", "design_version": "sha", "product_style": "Hoodie", "color_id": "NAVY",
           "status": "needs_vision", "label": None, "score": None, "reason_codes": [], "reasons": [], "decision_source": None,
           "rule_version": "v0", "note": "Chưa đủ rõ",
           "metrics": {"delta_e": 15.0, "submerged_area_percent": 50.0, "has_opaque_background": False,
                       "lightness_close_percent": 40.0, "lightness_submerged_by_delta": {"10": 30.0, "15": 37.6}}}


def fake_runner(output=None, code=0, error=None, calls=None):
    def run(command, **kwargs):
        if calls is not None:
            calls.append((command, kwargs))
        if error:
            raise error
        Path(command[command.index("-o") + 1]).write_text(json.dumps(ANSWER) if output is None else output, encoding="utf-8")
        return subprocess.CompletedProcess(command, code, "", "")
    return run


class RunIsolatedTest(unittest.TestCase):
    def test_timeout_also_stops_child_processes_that_hold_the_output(self):
        """codex chạy một tiến trình con giữ stdout; hết giờ phải dừng cả nhóm, không treo chờ tiến trình con."""
        import time
        start = time.monotonic()
        with self.assertRaises(subprocess.TimeoutExpired):
            codex.run_isolated(["sh", "-c", "sleep 30 & sleep 30"], input="", timeout=1)
        self.assertLess(time.monotonic() - start, 10)

    def test_normal_run_returns_output_and_exit_code(self):
        done = codex.run_isolated(["sh", "-c", "cat; echo lỗi >&2; exit 3"], input="xin chào", timeout=10)
        self.assertEqual((done.returncode, done.stdout, done.stderr.strip()), (3, "xin chào", "lỗi"))


class CodexTest(unittest.TestCase):
    def test_runs_locked_down_with_prompt_on_stdin(self):
        calls = []
        self.assertEqual(codex.ask("a.png", "xin chấm", {}, runner=fake_runner(calls=calls)), ANSWER)
        command, kwargs = calls[0]
        for flag in ("--ephemeral", "--ignore-user-config", "features.shell_tool=false", "read-only"):
            self.assertIn(flag, command)
        self.assertEqual((command[-1], kwargs["input"]), ("-", "xin chấm"))

    def test_failures_become_provider_errors(self):
        for runner in (fake_runner(code=1), fake_runner(output="không phải JSON"),
                       fake_runner(error=subprocess.TimeoutExpired("codex", 1)), fake_runner(error=FileNotFoundError())):
            with self.assertRaises(codex.ProviderError):
                codex.ask("a.png", "x", {}, runner=runner)


class VisionTest(unittest.TestCase):
    def review(self, answer):
        return vision.review(PENDING, "a.png", lambda image, prompt, schema: answer)

    def test_valid_answer_is_marked_as_gpt(self):
        result = self.review(ANSWER)
        self.assertEqual((result["label"], result["decision_source"], result["status"], result["score"]),
                         ("khong_hop", "gpt_vision", "completed", 3))
        self.assertNotIn("note", result)

    def test_invalid_answers_never_become_a_label(self):
        bad = [{**ANSWER, "label": "ok"}, {**ANSWER, "score": 11}, {**ANSWER, "reason_codes": ["tu_che"]},
               {**ANSWER, "reasons": ["a", "b", "c", "d"]}, {**ANSWER, "reasons": ["xem https://x.test/a"]}, {},
               {**ANSWER, "score": 8}, {**ANSWER, "score": 2.5}, {**ANSWER, "label": "hop", "score": 9},
               {**ANSWER, "reasons": []}]
        for answer in bad:
            result = self.review(answer)
            self.assertEqual((result["label"], result["status"]), (None, "error"), answer)

    def test_provider_failure_stays_unlabelled(self):
        def boom(image, prompt, schema):
            raise codex.ProviderError("hết hạn mức")
        result = vision.review(PENDING, "a.png", boom)
        self.assertEqual((result["label"], result["status"]), (None, "error"))
        self.assertIn("hết hạn mức", result["note"])

    def test_decided_code_result_is_not_sent(self):
        decided = {**PENDING, "label": "hop", "status": "completed"}
        self.assertIs(vision.review(decided, "a.png", None), decided)

    def test_prompt_carries_no_paths_or_case_ids(self):
        prompt = vision.build_prompt(PENDING)
        self.assertIn("NAVY", prompt)
        self.assertNotIn("/", prompt.replace("0/10", "").replace("/10", ""))

    def test_prompt_names_main_parts_and_secondary_details(self):
        prompt = vision.build_prompt(PENDING)
        for rule in ("chữ chính", "hình chính", "chữ ký", "viền", "ảnh chụp", "không suy đoán"):
            self.assertIn(rule, prompt)

    def test_prompt_keeps_the_rules_that_block_serious_errors(self):
        prompt = " ".join(vision.build_prompt(PENDING).split()).lower()
        for rule in ("gần cùng độ sáng", "không áp dụng cho chữ chính", "nhãn phải khớp với câu lý do",
                     "phải nhìn kỹ mới đọc được"):
            self.assertIn(rule, prompt)

    def test_prompt_leans_to_safety_not_to_hop(self):
        prompt = vision.build_prompt(PENDING)
        self.assertNotIn("thì chọn hop", prompt)
        self.assertIn("chọn nhãn chặt hơn", prompt)
        self.assertIn("cho qua một màu bị chìm", prompt.lower())


EXPOSED_RULES = {"kind": "exposed", "reject_exposed": 0.5}


def exposed_case(percent):
    return {**PENDING, "metrics": {**PENDING["metrics"], "exposed_percent": percent}}


class GuardTest(unittest.TestCase):
    HOP = {"label": "hop", "score": 9, "reason_codes": [], "reasons": []}

    def review(self, percent, rules=EXPOSED_RULES, answer=None):
        return vision.review(exposed_case(percent), "a.png", lambda image, prompt, schema: answer or self.HOP, rules)

    def test_gpt_cannot_pass_a_colour_the_measures_already_reject(self):
        found = self.review(60.0)
        found_fields = (found["label"], found["reason_codes"], found["decision_source"])
        self.assertEqual(found_fields, ("can_nhac", ["chim_net_chinh"], "gpt_vision"))
        self.assertTrue(4 <= found["score"] <= 6)
        self.assertIn("hạ từ Hợp", found["note"])

    def test_hop_below_the_reject_line_is_kept(self):
        self.assertEqual(self.review(49.9)["label"], "hop")

    def test_non_hop_answers_and_rules_without_exposed_are_untouched(self):
        self.assertEqual(self.review(90.0, answer=ANSWER)["label"], "khong_hop")
        self.assertEqual(self.review(90.0, rules={"kind": "lightness"})["label"], "hop")
        self.assertEqual(self.review(90.0, rules=None)["label"], "hop")


class PromptTest(unittest.TestCase):
    def test_prompt_is_p6_filled_from_the_code_result(self):
        prompt = " ".join(vision.build_prompt(PENDING).split())
        self.assertIn("nền màu áo NAVY (loại áo Hoodie)", prompt)
        self.assertIn("50% phần in có màu gần màu áo; 38% phần in gần cùng độ sáng với áo", prompt)
        self.assertIn("6. Phối màu theo áo", prompt)
        self.assertNotIn("{", prompt)

    def test_result_without_the_lightness_share_is_an_error_not_a_crash(self):
        metrics = {k: v for k, v in PENDING["metrics"].items() if k != "lightness_submerged_by_delta"}
        result = vision.review({**PENDING, "metrics": metrics}, "a.png", lambda *_: ANSWER)
        self.assertEqual((result["status"], result["label"]), ("error", None))


class PromptVersionTest(unittest.TestCase):
    def test_each_prompt_version_has_its_own_result_file_and_run_label(self):
        from evaluation.evaluators import run_tool_b
        self.assertEqual(vision.PROMPT_VERSION, "p6")
        self.assertEqual(run_tool_b.results_path("p2").name, "results-p2.jsonl")
        self.assertEqual(run_tool_b.run_label("v3", "p2"), "v3-p2")

    def test_report_from_trace_v0_4_has_its_own_file(self):
        from evaluation.evaluators import run_tool_b
        self.assertEqual(run_tool_b.report_path("trace-v0.3").name, "p06-tool-b-trace.md")
        self.assertEqual(run_tool_b.report_path("trace-v0.4").name, "p06-tool-b-trace-v0.4.md")


if __name__ == "__main__":
    unittest.main()
