"""Agent chạy độc lập: không nhập gì từ training/, luật mặc định là luật đã duyệt cho bản này."""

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

from agents.color_classifier import decision  # noqa: E402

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


if __name__ == "__main__":
    unittest.main()
