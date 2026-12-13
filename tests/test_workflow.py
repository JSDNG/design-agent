"""Test luồng một lượt kiểm tra dùng chung cho lệnh nhập tay và API. Không gọi mạng."""

import datetime
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agents.color_classifier import mockup, workflow  # noqa: E402

SCOPE = {("Hoodie", "BLACK"), ("Hoodie", "WHITE")}
REFERENCES = {"BLACK": ["#000000"], "WHITE": ["#ffffff"]}


def white_square(folder):
    """Ô vuông trắng trên nền trong suốt: rõ trên áo đen, chìm trên áo trắng."""
    pixels = np.zeros((120, 100, 4), dtype=np.uint8)
    pixels[20:100, 20:80] = (255, 255, 255, 255)
    path = Path(folder) / "design.png"
    Image.fromarray(pixels, "RGBA").save(path)
    return path


class MeasureTest(unittest.TestCase):
    def test_one_result_per_colour_named_by_the_file_hash(self):
        with tempfile.TemporaryDirectory() as folder:
            design = white_square(folder)
            result = workflow.measure(design, "Hoodie", ["black", " White "], SCOPE, REFERENCES)
            digest = hashlib.sha256(design.read_bytes()).hexdigest()
        self.assertEqual(result["design_id"], digest[:16])
        self.assertEqual([c["name"] for c in result["colors"]], ["BLACK", "WHITE"])
        black, white = (c["result"] for c in result["colors"])
        self.assertEqual((black["label"], black["decision_source"]), ("hop", "code"))
        self.assertEqual((white["label"], white["decision_source"]), ("khong_hop", "code"))

    def test_unknown_style_and_colour_are_refused_with_the_valid_choices(self):
        with tempfile.TemporaryDirectory() as folder:
            design = white_square(folder)
            with self.assertRaisesRegex(ValueError, "Chọn: Hoodie"):
                workflow.measure(design, "Polo", ["BLACK"], SCOPE, REFERENCES)
            with self.assertRaisesRegex(ValueError, "Chọn: BLACK, WHITE"):
                workflow.measure(design, "Hoodie", ["NAVY"], SCOPE, REFERENCES)

    def test_colour_without_hex_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaisesRegex(ValueError, "chưa có mã hex"):
                workflow.measure(white_square(folder), "Hoodie", ["WHITE"], SCOPE, {"WHITE": []})


class PreviewTest(unittest.TestCase):
    def test_each_colour_gets_its_own_image_in_the_given_folder(self):
        with tempfile.TemporaryDirectory() as folder:
            design = white_square(folder)
            result = workflow.measure(design, "Hoodie", ["BLACK", "WHITE"], SCOPE, REFERENCES)
            images = workflow.previews(design, result, REFERENCES, Path(folder) / "out")
            self.assertEqual(set(images), {"BLACK", "WHITE"})
            self.assertTrue(all(path.is_file() for path in images.values()))

    def test_colour_with_a_mockup_is_shown_on_the_mockup_others_on_a_flat_square(self):
        with tempfile.TemporaryDirectory() as folder:
            design = white_square(folder)
            shirt = Path(folder) / "black-front.png"
            Image.new("RGBA", (200, 200), (0, 0, 0, 255)).save(shirt)
            result = workflow.measure(design, "Hoodie", ["BLACK", "WHITE"], SCOPE, REFERENCES)
            images = workflow.previews(design, result, REFERENCES, Path(folder) / "out",
                                       mockups={"BLACK": mockup.Mockup(shirt, (50, 40, 100, 120))})
            self.assertEqual(Image.open(images["BLACK"]).size, (200, 200))
            self.assertEqual(images["BLACK"].name, f"{result['design_id']}-BLACK-mockup.png")
            self.assertEqual(Image.open(images["WHITE"]).size, (640, 640))
            self.assertEqual(workflow.image_kinds(images), {"BLACK": "mockup", "WHITE": "flat"})


class AddVisionTest(unittest.TestCase):
    def test_records_which_kind_of_image_the_ai_saw(self):
        with tempfile.TemporaryDirectory() as folder:
            design = white_square(folder)
            result = workflow.measure(design, "Hoodie", ["BLACK"], SCOPE, REFERENCES)
            result["colors"][0]["result"] |= {"status": "needs_vision", "label": None, "score": None,
                                              "decision_source": None, "note": "khó"}
            answer = {"label": "hop", "score": 8, "reason_codes": [], "reasons": []}
            workflow.add_vision(result, {"BLACK": Path("x-BLACK-mockup.png")}, lambda *args: answer)
        self.assertEqual(result["colors"][0]["gpt"]["image"], "mockup")


class RecordRunTest(unittest.TestCase):
    def test_channel_is_part_of_the_run_id(self):
        now = datetime.datetime(2026, 12, 9, 1, tzinfo=datetime.timezone.utc)
        with tempfile.TemporaryDirectory() as folder:
            log = Path(folder) / "runs.jsonl"
            workflow.record_run({"design_id": "d"}, log, now, channel="api")
            row = json.loads(log.read_text(encoding="utf-8"))
        self.assertEqual(row["run_id"], "20261209T010000Z-api-d")


if __name__ == "__main__":
    unittest.main()
