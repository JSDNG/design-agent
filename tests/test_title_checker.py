import unittest

from agents.title_writer import checker, writer

ITEM = {"product_type": "sweatshirt", "personalized": True}
GOOD = ("Custom Mama Grandma Lolli Gigi Sweatshirt, Personalized Leopard Print Family Name Crewneck, "
        "Custom Nana Mimi Auntie Pullover, Mother's Day Gift for Mom Grandma")


def codes(title, item=None):
    return {v["code"] for v in checker.check(title, item if item is not None else ITEM)["violations"]}


class CheckerV1Test(unittest.TestCase):
    def test_default_rules_are_v1(self):
        self.assertEqual(checker.load_rules()["version"], "v1")

    def test_best_selling_title_is_clean(self):
        self.assertEqual(codes(GOOD), set())

    def test_repeat_limit_is_four(self):
        self.assertNotIn("keyword_repeat", codes("Dad One, Dad Two, Dad Three, Dad Four Shirt Gift"))
        self.assertIn("keyword_repeat", codes("Dad One, Dad Two, Dad Three, Dad Four, Dad Five Shirt Gift"))

    def test_sale_tag_code_and_shop_are_blocked(self):
        self.assertIn("discount_tag", codes("[SALE OFF 50%] " + GOOD))
        for code in ("1SN", "MX1", "44M", "Oct3", "jun10"):
            self.assertIn("trailing_code", codes(GOOD + " " + code), code)
        for shop in ("-DF", " - DPCLICK", "-DarkFlex", " - Lily Comfort Studio", " - TrendWear USA"):
            self.assertIn("shop_name", codes(GOOD + shop), shop)

    def test_real_endings_are_not_codes(self):
        for end in ("Size 2XL", "July 4th", "Retro 90s", "Class of 2026", "for Mom"):
            self.assertNotIn("trailing_code", codes(GOOD + " " + end), end)

    def test_plain_number_ending_only_warns(self):
        self.assertIn("trailing_number_review", codes(GOOD + " 355"))
        self.assertTrue(checker.check(GOOD + " 355", ITEM)["passed"])

    def test_blank_brand_needs_matching_input(self):
        title = "Comfort Colors " + GOOD
        self.assertIn("blank_brand_not_in_input", codes(title))
        self.assertIn("blank_brand_not_in_input", codes(title, dict(ITEM, blank_brand="Gildan")))
        self.assertNotIn("blank_brand_not_in_input", codes(title, dict(ITEM, blank_brand="Comfort Colors")))
        self.assertIn("bad_chars", codes("Comfort Colors® " + GOOD, dict(ITEM, blank_brand="Comfort Colors")))

    def test_custom_follows_input(self):
        self.assertIn("custom_not_in_input", codes(GOOD, dict(ITEM, personalized=False)))
        unknown = checker.check(GOOD, {"product_type": "sweatshirt"})
        self.assertTrue(unknown["passed"])
        self.assertIn("custom_unconfirmed", {v["code"] for v in unknown["violations"]})
        self.assertIn("custom_late", codes(GOOD.replace("Custom ", "").replace("Personalized ", "")))

    def test_product_synonyms(self):
        self.assertNotIn("product_type_mismatch", codes("Nana Floral Crewneck Shirt Gift"))
        self.assertNotIn("product_type_mismatch", codes("Zodiac Pullover Hoodie Gift", {"product_type": "hoodie"}))
        self.assertIn("product_type_mismatch", codes("Zodiac Hoodie Gift", {"product_type": "tshirt"}))
        self.assertIn("product_type_mismatch", codes("Nana Shirt Gift"))  # chỉ ghi Shirt cho áo sweatshirt
        self.assertIn("product_type_missing", codes("Nana Gift"))

    def test_garment_color_is_blocked(self):
        for text in ("Black Crewneck Gift", "Light Pink Cozy Sweatshirt Gift", "Dark Heather Mama Crewneck Gift",
                     "Mama Sweatshirt in Black, Gift", "White Shirts for Mom"):
            result = checker.check(text, ITEM)
            self.assertFalse(result["passed"], text)
            self.assertIn("garment_color", {v["code"] for v in result["violations"]}, text)

    def test_design_color_is_allowed(self):
        for text in ("Gray Sneaker Graphic Sweatshirt Gift", "Pink Bow Crewneck Gift", "Sweatshirt, Black, Cat Gift"):
            result = checker.check(text, ITEM)
            levels = {v["code"]: v["level"] for v in result["violations"]}
            self.assertNotIn("garment_color", levels, text)
            self.assertEqual(levels.get("color_review"), "hint", text)
        for text in ("Rainbow Sweatshirt Gift", "Black History Month Sweatshirt, Black Girl Crewneck Gift"):
            self.assertFalse({"garment_color", "color_review"} & codes(text), text)
        self.assertIn("Không ghi màu áo", writer.build_prompt(ITEM))

    def test_sweater_is_blocked(self):
        for title in ("Nana Sweatshirt, Cute Mom Sweater Gift", "Nana Sweatshirts, Cozy Sweaters Gift"):
            self.assertIn("product_word_blocked", codes(title))
        self.assertNotIn("product_word_blocked", codes(GOOD))
        self.assertIn("Không ghi: sweater", writer.build_prompt(ITEM))

    def test_plural_and_tshirt_counted_once(self):
        self.assertEqual(sorted(checker._take_phrases("men's t-shirts", ["shirt", "t-shirt"])), ["t-shirt"])

    def test_recipient_names_only_for_family_designs(self):
        self.assertIn("recipient_names_few", codes("Nana Sweatshirt, Floral Crewneck, Gift for Mom"))
        self.assertNotIn("recipient_names_few", codes("Funny Nurse Sweatshirt, Retro Crewneck, Gift for Mom"))


class PromptV2Test(unittest.TestCase):
    def test_custom_line_follows_input(self):
        self.assertIn("phải nằm trong 60", writer.build_prompt(ITEM))
        self.assertIn("đặt chữ riêng được: không", writer.build_prompt(dict(ITEM, personalized=False)))
        self.assertIn("Chưa rõ", writer.build_prompt({"product_type": "tshirt"}))
        self.assertIn("Title gốc có ghi", writer.build_prompt({"product_type": "tshirt", "original_title": "Custom Tee"}))

    def test_three_lengths_and_no_fixed_template(self):
        prompt = writer.build_prompt(ITEM)
        for text in ("130–140", "190–210", "không phải khuôn bắt buộc"):
            self.assertIn(text, prompt)
        rules = checker.load_rules()
        self.assertEqual([writer.length_group(n, rules) for n in (135, 200, 170)], ["short", "long", "free"])

    def test_hints_do_not_change_rank_and_missing_length_is_noted(self):
        plain = "Mama Bear Sweatshirt for Women, Soft Everyday Crewneck, Sunday Morning Pullover for New Moms"
        ask = lambda *a, **k: {"titles": [{"title": t, "main_keyword": "x"} for t in (plain, GOOD, GOOD)]}
        result = writer.write(ITEM, None, ask)
        self.assertEqual(result["options"][0]["title"], plain)  # thiếu Gift, thiếu tên gọi vẫn giữ thứ tự GPT trả
        self.assertEqual({v["level"] for v in result["options"][0]["violations"]}, {"hint"})
        self.assertIn("130–140 và 190–210", result["note"])

    def test_original_is_cleaned(self):
        rules = checker.load_rules()
        self.assertEqual(writer.clean_original("[SALE OFF 50%] Nana Shirt, Cute Top 0TO", rules), "Nana Shirt, Cute Top")
        self.assertEqual(writer.clean_original("Nana Shirt, Gift for Women-DF", rules), "Nana Shirt, Gift for Women")
        self.assertEqual(writer.clean_original("Papa T-Shirt – DPCLICK", rules), "Papa T-Shirt")
        prompt = writer.build_prompt(dict(ITEM, original_title="Nana Shirt - Lily Comfort Studio"))
        self.assertNotIn("Lily Comfort", prompt)


if __name__ == "__main__":
    unittest.main()
