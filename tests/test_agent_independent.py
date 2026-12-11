"""Agent chạy độc lập: không nhập gì từ training/, tự dựng ảnh ghép, luật mặc định là luật đã duyệt cho bản này."""

import ast
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from agents.color_classifier import decision, preview  # noqa: E402

AGENT = ROOT / "agents/color_classifier"


def imported_modules(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            yield node.module
        elif isinstance(node, ast.Import):
            yield from (alias.name for alias in node.names)


class IndependenceTest(unittest.TestCase):
    def test_agent_code_imports_nothing_from_training(self):
        found = {(path.name, module) for path in AGENT.glob("*.py") for module in imported_modules(path)
                 if module.split(".")[0] == "training"}
        self.assertEqual(found, set())

    def test_default_rules_are_v4_2(self):
        self.assertEqual(decision.load_rules()["version"], "v4.2")


class PreviewTest(unittest.TestCase):
    def test_design_is_centred_on_a_square_of_the_shirt_colour(self):
        with tempfile.TemporaryDirectory() as folder:
            pixels = np.zeros((50, 100, 4), dtype=np.uint8)
            pixels[10:40, 10:90] = (255, 255, 255, 255)
            design = Path(folder) / "design.png"
            Image.fromarray(pixels, "RGBA").save(design)
            out = preview.compose(design, "#000000", Path(folder) / "out" / "black.png")
            image = Image.open(out)
            self.assertEqual(image.size, (preview.IMAGE_SIDE, preview.IMAGE_SIDE))
            self.assertEqual(image.getpixel((0, 0)), (0, 0, 0))
            self.assertEqual(image.getpixel((preview.IMAGE_SIDE // 2, preview.IMAGE_SIDE // 2)), (255, 255, 255))


if __name__ == "__main__":
    unittest.main()
