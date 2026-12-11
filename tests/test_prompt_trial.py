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


if __name__ == "__main__":
    unittest.main()
