"""Test luồng nhập tay: nối tool B và in kết quả. Không gọi mạng."""

import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import measure_design  # noqa: E402


def result():
    base = {"sample_id": "s", "design_id": "d", "design_version": "sha", "product_style": "Hoodie", "rule_version": "v0",
            "reason_codes": [], "reasons": [], "metrics": {"delta_e": 15.0, "submerged_area_percent": 50.0,
                                                          "has_opaque_background": False, "lightness_close_percent": 40.0}}
    return {"product_style": "Hoodie", "colors": [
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
