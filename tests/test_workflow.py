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


def mockup_set(folder, names=("BLACK",)):
    """Bộ mockup thử: áo trơn 100 × 100 cho các màu names, vùng in giữa ngực."""
    rows = ["style_code,color_name,file,side,image_width,image_height,print_x,print_y,print_width,print_height"]
    for name in names:
        pixels = np.zeros((100, 100, 4), dtype=np.uint8)
        pixels[10:90, 20:80] = (*bytes.fromhex(REFERENCES[name][0][1:]), 255)
        path = Path(folder) / "mockups" / f"{name.lower()}-front.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        Image.fromarray(pixels, "RGBA").save(path)
        rows.append(f"G5000,{name},{path.name},front,100,100,30,20,40,50")
    table = Path(folder) / "mockups.csv"
    table.write_text("\n".join(rows) + "\n", encoding="utf-8")
    return mockup.load_set(REFERENCES, table, Path(folder) / "mockups")


class PreviewTest(unittest.TestCase):
    def test_colours_with_a_mockup_get_a_mockup_image_others_get_none(self):
        with tempfile.TemporaryDirectory() as folder:
            design = white_square(folder)
            result = workflow.measure(design, "Hoodie", ["BLACK", "WHITE"], SCOPE, REFERENCES)
            images = workflow.previews(design, result, REFERENCES, mockup_set(folder), Path(folder) / "out")
            self.assertEqual(set(images), {"BLACK"})
            with Image.open(images["BLACK"]) as image:
                self.assertEqual(image.size, (100, 100))


class VisionTest(unittest.TestCase):
    def test_hard_colour_without_mockup_is_not_sent_and_says_why(self):
        sent = []
        result = {"colors": [{"name": "WHITE", "result": {"status": "needs_vision", "rule_version": "v4.2"}}]}
        workflow.add_vision(result, {}, lambda *args: sent.append(args))
        self.assertEqual(sent, [])
        self.assertEqual(result["colors"][0]["result"]["note"], workflow.NO_MOCKUP_NOTE)
        self.assertNotIn("gpt", result["colors"][0])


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
