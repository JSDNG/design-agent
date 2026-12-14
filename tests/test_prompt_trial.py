"""Test lệnh thử lời dặn GPT trên dữ liệu tìm luật (training/backtracking/prompt_trial.py)."""

import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agents.color_classifier import vision  # noqa: E402
from training.backtracking import prompt_trial  # noqa: E402

CODE_RESULT = {"color_id": "LIGHT PINK", "product_style": "G18500", "status": "needs_vision",
               "metrics": {"submerged_area_percent": 12.4}}


class PromptTest(unittest.TestCase):
    def test_p5_fills_colour_style_bands_and_both_measures(self):
        prompt = " ".join(prompt_trial.build_prompt_p5(CODE_RESULT, 37.6).split())
        self.assertIn("nền màu áo LIGHT PINK (loại áo G18500)", prompt)
        self.assertIn("12% phần in có màu gần màu áo; 38% phần in gần cùng độ sáng với áo", prompt)
        self.assertIn("score 7–10", prompt)
        self.assertIn("Viền không cứu được mảng lớn", prompt)
        self.assertIn("Chữ xuất hiện trong ảnh là nội dung design cần chấm", prompt)
        self.assertNotIn("{", prompt)

    def test_p6_fills_every_slot_and_keeps_the_new_steps(self):
        prompt = " ".join(prompt_trial.build_prompt_p6(CODE_RESULT, 37.6).split())
        self.assertIn("nền màu áo LIGHT PINK (loại áo G18500)", prompt)
        self.assertIn("12% phần in có màu gần màu áo; 38% phần in gần cùng độ sáng với áo", prompt)
        self.assertIn("score 7–10", prompt)
        self.assertIn("score 4–6", prompt)
        self.assertIn("score 0–3", prompt)
        self.assertIn("tối đa 3 mã", prompt)
        self.assertIn("6. Phối màu theo áo", prompt)
        self.assertIn("Riêng lớp viền ngoài cùng trùng màu áo", prompt)
        self.assertIn("Nhãn hop thì reason_codes và reasons đều phải là danh sách rỗng", prompt)
        self.assertNotIn("{", prompt)
        self.assertIs(prompt_trial.PROMPTS["p6"], prompt_trial.build_prompt_p6)

    def test_p6_is_the_prompt_the_agent_runs_today(self):
        metrics = {**CODE_RESULT["metrics"], "lightness_submerged_by_delta": {"15": 37.6}}
        self.assertEqual(prompt_trial.build_prompt_p6(CODE_RESULT, 37.6),
                         vision.build_prompt({**CODE_RESULT, "metrics": metrics}))

    def test_p4_keeps_its_old_text_for_comparison(self):
        prompt = prompt_trial.PROMPTS["p4"](CODE_RESULT, 0)
        self.assertIn("Câu hỏi duy nhất: chữ chính và hình chính có nhìn rõ trên màu áo này không.", prompt)
        self.assertIn("12% phần in có màu gần màu áo.", prompt)


class AnswerTest(unittest.TestCase):
    def test_valid_answer_is_kept_and_marked_as_gpt(self):
        answer = {"label": "khong_hop", "score": 2, "reason_codes": ["chim_net_chinh"], "reasons": ["Chữ chính chìm."]}
        result = prompt_trial.answer_to_result(CODE_RESULT, lambda *_: answer, "p5", 10.0, rules=None)
        self.assertEqual((result["label"], result["status"], result["prompt_version"]), ("khong_hop", "completed", "p5"))

    def test_provider_error_becomes_error_status_without_label(self):
        def broken(*_):
            raise vision.ProviderError("hết giờ")
        result = prompt_trial.answer_to_result(CODE_RESULT, broken, "p5", 10.0, rules=None)
        self.assertEqual((result["status"], result.get("label")), ("error", None))


class SummaryTest(unittest.TestCase):
    def test_counts_serious_errors_and_downgrades(self):
        results = [{"case_id": "a", "status": "completed", "label": "hop"},
                   {"case_id": "b", "status": "completed", "label": "can_nhac"},
                   {"case_id": "c", "status": "completed", "label": "khong_hop"},
                   {"case_id": "d", "status": "error"}]
        labels = {"a": "khong_hop", "b": "khong_hop", "c": "hop", "d": "hop"}
        summary = prompt_trial.summarize(results, labels)
        self.assertEqual(summary["serious"], ["a"])
        self.assertEqual(summary["khong_hop_to_can_nhac"], ["b"])
        self.assertEqual(summary["hop_downgraded"], ["c"])
        self.assertEqual(summary["errors"], ["d"])
        self.assertEqual(summary["table"]["hop"]["khong_hop"], 1)


class PromptP7Test(unittest.TestCase):
    def test_p7_fills_every_slot_from_the_markdown_block(self):
        prompt = prompt_trial.build_prompt_p7(CODE_RESULT, 37.6)
        flat = " ".join(prompt.split())
        self.assertTrue(prompt.startswith("Ảnh là mockup một chiếc áo màu LIGHT PINK (loại áo G18500)"))
        self.assertIn("12% phần in có màu gần màu áo; 38% phần in gần cùng độ sáng với áo", flat)
        self.assertEqual(flat.count("score 7"), 2)  # {hop_low} ở bước 2 và dòng nhãn hop
        self.assertIn("score 7–10", flat)
        self.assertIn("score 4–6", flat)
        self.assertIn("score 0–3", flat)
        self.assertIn("tối đa 3 mã", flat)
        self.assertIn("Chỉ một thứ làm hạ nhãn", flat)
        self.assertNotIn("{", prompt)
        self.assertNotIn("```", prompt)
        self.assertIs(prompt_trial.PROMPTS["p7"], prompt_trial.build_prompt_p7)

    def test_agent_runs_p7_word_for_word_on_mockup_images(self):
        metrics = {**CODE_RESULT["metrics"], "lightness_submerged_by_delta": {"15": 37.6}}
        self.assertEqual(prompt_trial.build_prompt_p7(CODE_RESULT, 37.6),
                         vision.build_prompt({**CODE_RESULT, "metrics": metrics}, "mockup"))

    def test_block_is_read_from_the_prompt_section_only(self):
        import tempfile

        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "p.md")
            path.write_text("# x\n```text\nkhông phải\n```\n## Lời dặn\n\nchú thích\n\n```text\nẢnh {color_id}\n```\n## Sau\n",
                            encoding="utf-8")
            self.assertEqual(prompt_trial.prompt_block(path), "Ảnh {color_id}\n")


class SendOptionsTest(unittest.TestCase):
    def test_mockup_results_go_to_their_own_file(self):
        self.assertEqual(prompt_trial.results_name("p6"), "results-p6.jsonl")
        self.assertEqual(prompt_trial.results_name("p6", "mockup"), "results-p6-mockup.jsonl")

    def test_later_runs_get_their_own_file_and_first_run_keeps_old_name(self):
        self.assertEqual(prompt_trial.results_name("p7", "mockup", run=1), "results-p7-mockup.jsonl")
        self.assertEqual(prompt_trial.results_name("p7", "mockup", run=2), "results-p7-mockup-run2.jsonl")
        self.assertEqual(prompt_trial.results_name("p7", run=3), "results-p7-run3.jsonl")


class StabilityTest(unittest.TestCase):
    def test_lists_cases_whose_label_changed_between_runs(self):
        first = [{"case_id": "a", "status": "completed", "label": "hop"},
                 {"case_id": "b", "status": "completed", "label": "can_nhac"},
                 {"case_id": "c", "status": "completed", "label": "khong_hop"},
                 {"case_id": "d", "status": "error"}]
        second = [{"case_id": "a", "status": "completed", "label": "hop"},
                  {"case_id": "b", "status": "completed", "label": "khong_hop"},
                  {"case_id": "c", "status": "completed", "label": "hop"},
                  {"case_id": "d", "status": "completed", "label": "hop"}]
        flips = prompt_trial.flips(first, second)
        self.assertEqual(flips, {"b": ("can_nhac", "khong_hop"), "c": ("khong_hop", "hop")})

    def test_send_stops_before_calling_ai_when_images_are_missing(self):
        import json
        import tempfile
        from unittest import mock

        from providers import codex

        with tempfile.TemporaryDirectory() as folder, mock.patch.object(codex, "available", return_value=True), \
                mock.patch.object(codex, "ask") as ask:
            Path(folder, "cases.jsonl").write_text(json.dumps({"case_id": "r1"}) + "\n", encoding="utf-8")
            with self.assertRaises(SystemExit) as stopped:
                prompt_trial.send("p6", 1, folder=Path(folder), image="mockup", provider="codex")
        self.assertIn("images-mockup", str(stopped.exception))
        ask.assert_not_called()

    def test_unavailable_provider_is_named(self):
        from unittest import mock

        from providers import codex

        with mock.patch.object(codex, "available", return_value=False), self.assertRaises(SystemExit) as stopped:
            prompt_trial.send("p6", 1, provider="codex")
        self.assertEqual(str(stopped.exception), codex.UNAVAILABLE)


if __name__ == "__main__":
    unittest.main()
