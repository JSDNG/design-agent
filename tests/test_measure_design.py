"""Test luồng nhập tay: nối tool B và in kết quả. Không gọi mạng."""

import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agents.color_classifier import vision  # noqa: E402
from tools import measure_design  # noqa: E402


def result():
    base = {"sample_id": "s", "design_id": "d", "design_version": "sha", "product_style": "Hoodie", "rule_version": "v0",
            "reason_codes": [], "reasons": [], "metrics": {"delta_e": 15.0, "submerged_area_percent": 50.0,
                                                          "has_opaque_background": False, "lightness_close_percent": 40.0,
                                                          "lightness_submerged_by_delta": {"15": 45.0}}}
    return {"design_id": "d", "product_style": "Hoodie", "colors": [
        {"name": "BLACK", "result": {**base, "color_id": "BLACK", "label": None, "score": None, "status": "needs_vision",
                                     "decision_source": None, "note": "Chưa đủ rõ"}},
        {"name": "WHITE", "result": {**base, "color_id": "WHITE", "label": "hop", "score": 9.5, "status": "completed",
                                     "decision_source": "code"}},
    ]}


class ManualFlowTest(unittest.TestCase):
    def test_only_hard_colors_are_sent_with_their_own_image(self):
        sent = []

        def ask(image, prompt, schema):
            sent.append(image)
            return {"label": "can_nhac", "score": 5, "reason_codes": ["chim_vien_manh"], "reasons": ["Viền chìm"]}

        data = result()
        measure_design.add_vision(data, {"BLACK": "black.png", "WHITE": "white.png"}, ask)
        self.assertEqual(sent, ["black.png"])
        self.assertEqual([c["result"]["decision_source"] for c in data["colors"]], ["gpt_vision", "code"])

    def test_summary_says_when_a_case_is_still_waiting(self):
        text = measure_design.summary(result(), {"BLACK": "black.png", "WHITE": "white.png"})
        self.assertIn("BLACK: Ca khó, chưa gửi GPT", text)
        self.assertIn("WHITE: Hợp (code, 9.5/10)", text)
        self.assertIn("Chưa đủ rõ", text)

    def test_summary_warns_about_solid_background(self):
        data = result()
        data["colors"][0]["result"]["metrics"]["has_opaque_background"] = True
        self.assertIn("nền đặc", measure_design.summary(data, {"BLACK": "b.png", "WHITE": "w.png"}))


class RunLogTest(unittest.TestCase):
    def test_vision_records_prompt_version_and_time_only_for_sent_colours(self):
        ticks = iter([10.0, 12.5])

        def ask(image, prompt, schema):
            return {"label": "can_nhac", "score": 5, "reason_codes": ["chim_vien_manh"], "reasons": ["Viền chìm"]}

        data = result()
        measure_design.add_vision(data, {"BLACK": "b.png", "WHITE": "w.png"}, ask, clock=lambda: next(ticks))
        black, white = data["colors"]
        self.assertEqual(black["gpt"], {"prompt_version": "p6", "image": "flat", "latency_ms": 2500.0})
        self.assertNotIn("gpt", white)

    def test_mockup_images_are_sent_with_p7_and_recorded(self):
        prompts = []

        def ask(image, prompt, schema):
            prompts.append(prompt)
            return {"label": "can_nhac", "score": 5, "reason_codes": ["chim_vien_manh"], "reasons": ["Viền chìm"]}

        data = result()
        measure_design.add_vision(data, {"BLACK": "b.png", "WHITE": "w.png"}, ask, image_kind="mockup")
        self.assertTrue(prompts[0].startswith("Ảnh là mockup"))
        self.assertEqual(data["colors"][0]["gpt"]["prompt_version"], "p7")
        self.assertEqual(data["colors"][0]["gpt"]["image"], "mockup")

    def test_each_run_is_appended_not_overwritten(self):
        import datetime
        import json
        import tempfile

        with tempfile.TemporaryDirectory() as folder:
            log = Path(folder) / "runs.jsonl"
            for hour in (1, 2):
                now = datetime.datetime(2026, 12, 9, hour, tzinfo=datetime.timezone.utc)
                measure_design.record_run(result(), log, now)
            rows = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
        self.assertEqual([r["run_at"] for r in rows], ["2026-12-09T01:00:00Z", "2026-12-09T02:00:00Z"])
        self.assertEqual(len({r["run_id"] for r in rows}), 2)


class DesignSourceTest(unittest.TestCase):
    def test_url_is_downloaded_and_never_kept_in_the_result_input(self):
        seen = []

        def download(url):
            seen.append(url)
            return Path("/tmp/abc.png")

        path, source = measure_design.design_source(None, "https://zipimgs.com/a.png", download)
        self.assertEqual((path, source, seen), (Path("/tmp/abc.png"), "url", ["https://zipimgs.com/a.png"]))

    def test_local_file_is_used_as_is(self):
        path, source = measure_design.design_source(Path("a.png"), None, lambda url: self.fail("không được tải"))
        self.assertEqual((path, source), (Path("a.png"), "file"))

    def test_design_and_url_together_are_refused(self):
        with self.assertRaises(ValueError):
            measure_design.design_source(Path("a.png"), "https://zipimgs.com/a.png", lambda url: None)


if __name__ == "__main__":
    unittest.main()
