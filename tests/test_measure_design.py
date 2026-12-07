"""Test luồng nhập tay: nối tool B và in kết quả. Không gọi mạng."""

import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import measure_design  # noqa: E402


def result():
    base = {"reason_codes": [], "score": None, "metrics": {"lightness_close": 0.4, "submerged_20": 0.5,
                                                          "solid_background": False}}
    return {"product_style": "Hoodie", "colors": [
        {"name": "BLACK", "result": {**base, "color_name": "BLACK", "label": None, "status": "needs_vision",
                                     "source": None, "reasons": ["Chưa đủ rõ"]}},
        {"name": "WHITE", "result": {**base, "color_name": "WHITE", "label": "hop", "status": "decided",
                                     "source": "code", "reasons": ["Ổn"]}},
    ]}


class ManualFlowTest(unittest.TestCase):
    def test_only_hard_colors_are_sent_with_their_own_image(self):
        sent = []

        def ask(image, prompt, schema):
            sent.append(image)
            return {"label": "can_nhac", "score": 6, "reason_codes": ["chim_vien_manh"], "reasons": ["Viền chìm"]}

        data = result()
        measure_design.add_vision(data, {"BLACK": "black.png", "WHITE": "white.png"}, ask)
        self.assertEqual(sent, ["black.png"])
        self.assertEqual([c["result"]["source"] for c in data["colors"]], ["gpt_vision", "code"])

    def test_summary_says_when_a_case_is_still_waiting(self):
        text = measure_design.summary(result(), {"BLACK": "black.png", "WHITE": "white.png"})
        self.assertIn("BLACK: Ca khó, chưa gửi GPT", text)
        self.assertIn("WHITE: Hợp (code)", text)

    def test_summary_warns_about_solid_background(self):
        data = result()
        data["colors"][0]["result"]["metrics"]["solid_background"] = True
        self.assertIn("nền đặc", measure_design.summary(data, {"BLACK": "b.png", "WHITE": "w.png"}))


if __name__ == "__main__":
    unittest.main()
