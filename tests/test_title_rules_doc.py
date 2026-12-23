"""Tài liệu luật title (references/luat.md) phải khớp code: đủ mã, đúng mức, đủ từ trong danh sách."""

import re
import unittest
from pathlib import Path

from agents.title_writer import checker

ROOT = Path(__file__).resolve().parents[1]
DOC = (ROOT / "agents/title_writer/references/luat.md").read_text(encoding="utf-8")
SOURCE = (ROOT / "agents/title_writer/checker.py").read_text(encoding="utf-8")
RULES = checker.load_rules()


class RulesDocTest(unittest.TestCase):
    def test_every_code_is_listed_with_its_real_level(self):
        coded = {code: "hint" if code in RULES["hint_codes"] else level
                 for code, level in re.findall(r'_violation\("(\w+)", "(\w+)"', SOURCE)}
        self.assertEqual(set(coded), set(checker.MESSAGES))
        rows = re.findall(r"^\| `(\w+)` \| (error|warning|hint) \| (có)? ?\|", DOC, re.M)
        self.assertEqual({code: level for code, level, _ in rows}, coded)
        self.assertEqual({code for code, _, severe in rows if severe}, set(RULES["severe_codes"]))

    def test_every_listed_word_is_written_down(self):
        names = ("promo_phrases", "promo_words_review", "ip_blocklist", "blank_brands", "shop_names", "material_words", "custom_words",
                 "color_words", "blank_color_names", "color_garment_gap_words", "color_words_allowed_in", "style_words",
                 "allowed_all_caps", "title_case_small_words", "product_words_blocked")
        lists = [RULES[name] for name in names] + [RULES["recipient_names"]["words"]]
        lists += [*RULES["product_type_words"].values(), *RULES["product_type_accept"].values()]
        for words in lists:
            self.assertIn(", ".join(f"`{word}`" for word in words), DOC)

    def test_version_matches(self):
        self.assertIn(f"# Luật kiểm title ({RULES['version']})", DOC)


if __name__ == "__main__":
    unittest.main()
