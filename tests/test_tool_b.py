"""Test tool B: GPT xem ảnh ca khó. Không gọi mạng."""

import base64
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import httpx2
import openai

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from agents.color_classifier import vision  # noqa: E402
from providers import openai_api  # noqa: E402

ANSWER = {"label": "khong_hop", "score": 3, "reason_codes": ["chim_net_chinh"], "reasons": ["Chữ đen chìm trên áo Navy"]}
PENDING = {"sample_id": "s1", "design_id": "d1", "design_version": "sha", "product_style": "Hoodie", "color_id": "NAVY",
           "status": "needs_vision", "label": None, "score": None, "reason_codes": [], "reasons": [], "decision_source": None,
           "rule_version": "v0", "note": "Chưa đủ rõ",
           "metrics": {"delta_e": 15.0, "submerged_area_percent": 50.0, "has_opaque_background": False,
                       "lightness_close_percent": 40.0, "lightness_submerged_by_delta": {"10": 30.0, "15": 37.6}}}


class FakeResponses:
    """Thay client.responses của OpenAI: ghi lại tham số, trả câu trả lời dựng sẵn hoặc ném lỗi."""

    def __init__(self, text=None, error=None, status="completed"):
        self.text, self.error, self.status, self.calls = text, error, status, []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return SimpleNamespace(output_text=json.dumps(ANSWER) if self.text is None else self.text, status=self.status,
                               incomplete_details=None)


def fake_client(**kwargs):
    return SimpleNamespace(responses=FakeResponses(**kwargs))


class OpenAIApiTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.image = Path(folder.name) / "a.png"
        self.image.write_bytes(b"\x89PNG fake")

    def test_sends_prompt_and_image_with_strict_schema_and_pinned_model(self):
        client = fake_client()
        self.assertEqual(openai_api.ask(self.image, "xin chấm", vision.SCHEMA, client=client), ANSWER)
        sent = client.responses.calls[0]
        self.assertEqual((sent["model"], sent["reasoning"]), (openai_api.MODEL, {"effort": openai_api.REASONING}))
        self.assertEqual(sent["text"]["format"]["schema"], vision.SCHEMA)
        self.assertIs(sent["text"]["format"]["strict"], True)
        self.assertIs(sent["store"], False)
        text, image = sent["input"][0]["content"]
        self.assertEqual(text, {"type": "input_text", "text": "xin chấm"})
        self.assertEqual(image["image_url"], "data:image/png;base64," + base64.b64encode(b"\x89PNG fake").decode())

    def test_model_can_be_overridden(self):
        client = fake_client()
        openai_api.ask(self.image, "x", {}, model="gpt-khac", client=client)
        self.assertEqual(client.responses.calls[0]["model"], "gpt-khac")

    def test_failures_become_provider_errors(self):
        request = httpx2.Request("POST", "https://api.openai.com/v1/responses")
        clients = [fake_client(text="không phải JSON"), fake_client(text=""), fake_client(status="incomplete"),
                   fake_client(error=openai.APITimeoutError(request=request)),
                   fake_client(error=openai.RateLimitError("hết hạn mức", response=httpx2.Response(429, request=request),
                                                           body=None))]
        for client in clients:
            with self.assertRaises(openai_api.ProviderError):
                openai_api.ask(self.image, "x", {}, client=client)

    def test_error_names_the_openai_status_and_code(self):
        request = httpx2.Request("POST", "https://api.openai.com/v1/responses")
        body = {"code": "unsupported_value", "message": "Unsupported value: 'none'", "param": "reasoning.effort"}
        error = openai.BadRequestError("bad", response=httpx2.Response(400, request=request), body=body)
        with self.assertRaises(openai_api.ProviderError) as caught, self.assertLogs("agent.openai", "WARNING") as logs:
            openai_api.ask(self.image, "x", {}, client=fake_client(error=error))
        self.assertEqual(str(caught.exception), "BadRequestError 400 unsupported_value")
        self.assertIn("Unsupported value: 'none'", logs.output[0])

    def test_reasoning_effort_is_one_the_api_accepts(self):
        # gpt-6.2-sol qua API trả 400 với "none" (kiểm 12/12/2026): chỉ nhận low, medium, high, xhigh, max.
        self.assertIn(openai_api.REASONING, {"low", "medium", "high", "xhigh", "max"})

    def test_missing_key_is_a_provider_error_and_not_available(self):
        self.assertFalse(openai_api.available({}))
        self.assertTrue(openai_api.available({"OPENAI_API_KEY": "sk-test"}))
        with mock.patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(openai_api.ProviderError):
                openai_api.ask(self.image, "x", {})

    def test_missing_image_is_a_provider_error(self):
        with self.assertRaises(openai_api.ProviderError):
            openai_api.ask(self.image.with_name("khong-co.png"), "x", {}, client=fake_client())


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
            raise openai_api.ProviderError("hết hạn mức")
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
    def test_mockup_image_gets_p7_and_flat_image_keeps_p6(self):
        self.assertEqual(vision.PROMPT_VERSIONS, {"flat": "p6", "mockup": "p7"})
        self.assertEqual(vision.PROMPT_VERSION, "p7")
        mockup = " ".join(vision.build_prompt(PENDING, "mockup").split())
        self.assertTrue(mockup.startswith("Ảnh là mockup một chiếc áo màu NAVY (loại áo Hoodie), mặt trước có in"))
        self.assertIn("Chỉ một thứ làm hạ nhãn: MÀU", mockup)
        self.assertEqual(mockup.count("score 7"), 2)
        self.assertNotIn("{", mockup)
        self.assertEqual(vision.build_prompt(PENDING), vision.build_prompt(PENDING, "flat"))
        with self.assertRaises(ValueError):
            vision.build_prompt(PENDING, "anh_la")

    def test_review_sends_the_prompt_for_the_image_kind(self):
        prompts = []

        def ask(image, prompt, schema):
            prompts.append(prompt)
            return ANSWER

        vision.review(PENDING, "a.png", ask, image_kind="mockup")
        vision.review(PENDING, "a.png", ask)
        self.assertTrue(prompts[0].startswith("Ảnh là mockup"))
        self.assertTrue(prompts[1].startswith("Ảnh là một design in đặt trên nền"))

    def test_p7_is_word_for_word_the_block_in_its_reference_file(self):
        text = (ROOT / "agents/color_classifier/references/loi-dan-gpt-p7.md").read_text(encoding="utf-8")
        block = text.split("\n## Lời dặn\n", 1)[1].split("```text\n", 1)[1].split("```", 1)[0]
        self.assertEqual(vision.PROMPT_TEMPLATE_P7, block)


if __name__ == "__main__":
    unittest.main()
