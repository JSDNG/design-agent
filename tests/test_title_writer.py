import unittest

from agents.title_writer import writer

ITEM = {"product_type": "tshirt", "material": "100% cotton", "niche": "mom", "occasion": "Mother's Day",
        "main_keyword": "mama bear shirt"}
GOOD = "Mama Bear Shirt, Mother's Day Gift for Mom, Unisex Cotton Graphic Tee, Casual Short Sleeve Top"
BAD = "Disney Mama Bear Shirt, Mother's Day Gift for Mom, Unisex Cotton Graphic Tee"


def fake(answers):
    calls = []

    def ask(image, prompt, schema, model=None):
        calls.append(prompt)
        answer = answers[len(calls) - 1]
        if isinstance(answer, Exception):
            raise answer
        return {"titles": [{"title": t, "main_keyword": "mama bear shirt"} for t in answer]}
    return ask, calls


class WriterTest(unittest.TestCase):
    def test_mode(self):
        self.assertEqual(writer.mode(ITEM), "new")
        self.assertEqual(writer.mode(dict(ITEM, original_title="Old Title")), "rewrite")

    def test_prompt_has_no_private_fields(self):
        item = dict(ITEM, listing_id="1729384756", design_image="https://cdn.example/x.png", shop="dragon")
        prompt = writer.build_prompt(item)
        for secret in ("1729384756", "cdn.example", "dragon"):
            self.assertNotIn(secret, prompt)
        self.assertIn("design mới", prompt)

    def test_rewrite_prompt_includes_original(self):
        prompt = writer.build_prompt(dict(ITEM, original_title="BEST SELLER Mama Shirt"))
        self.assertIn("BEST SELLER Mama Shirt", prompt)
        self.assertIn("viết lại", prompt)

    def test_passing_title_ranked_first(self):
        ask, calls = fake([[BAD, GOOD, BAD]])
        result = writer.write(ITEM, None, ask)
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["options"][0]["title"], GOOD)
        self.assertEqual(len(calls), 1)

    def test_retry_once_then_needs_review(self):
        ask, calls = fake([[BAD, BAD, BAD], [BAD, BAD, BAD]])
        result = writer.write(ITEM, None, ask)
        self.assertEqual(result["status"], "needs_review")
        self.assertEqual(len(calls), 2)
        self.assertIn("ip_brand", calls[1])

    def test_retry_can_recover(self):
        ask, calls = fake([[BAD, BAD, BAD], [GOOD, BAD, BAD]])
        self.assertEqual(writer.write(ITEM, None, ask)["status"], "completed")

    def test_gpt_error_gives_no_titles(self):
        ask, _ = fake([TimeoutError()])
        result = writer.write(ITEM, None, ask)
        self.assertEqual(result["status"], "error")
        self.assertEqual(result["options"], [])

    def test_bad_format_is_error(self):
        result = writer.write(ITEM, None, lambda *a, **k: {"titles": [{"title": ""}]})
        self.assertEqual(result["status"], "error")


if __name__ == "__main__":
    unittest.main()
