"""Test API tạo bản nháp listing: nhận, xử lý nền, đọc lại. Bảng màu và giá thật; tải design và AI giả."""

import json
import tempfile
import unittest
from functools import partial
from pathlib import Path

from fastapi.testclient import TestClient

from agents.color_classifier import workflow
from app.api import main
from app.core import classifier, colors, jobs, listings, titles
from app.core.config import Settings
from app.core.joblog import JobLog
from providers.errors import ProviderError
from tests.test_api import URL, fake_download, mockup_set

GOOD = "Mama Bear Shirt, Mother's Day Gift for Mom, Unisex Graphic Tee, Casual Short Sleeve Top"
PATH = "/v1/listing-drafts"


class ListingApiTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = root = Path(folder.name)
        self.downloads, self.prompts, self.ready = [], [], True
        self.titles = [GOOD, "Disney " + GOOD, GOOD]
        self.hard = set()  # màu coi là ca khó; "*" là mọi màu
        self.sunk = False  # True: mọi màu Không hợp
        table = colors.load()

        def ask_title(image, prompt, schema, model=None):
            self.prompts.append(prompt)
            if isinstance(self.titles, Exception):
                raise self.titles
            return {"titles": [{"title": title, "main_keyword": "Mama Bear Shirt"} for title in self.titles]}

        def ask_color(image, prompt, schema):
            raise ProviderError("AI lỗi")

        def measure(design, style, names, scope, references):
            result = workflow.measure(design, style, names, scope, references)
            for color in result["colors"]:
                if self.sunk:
                    color["result"] |= {"label": "khong_hop", "score": 1.0, "status": "completed", "decision_source": "code",
                                        "reason_codes": ["chim_net_chinh"], "reasons": ["Chìm"]}
                if color["name"] in self.hard or "*" in self.hard:
                    color["result"] |= {"status": "needs_vision", "label": None, "score": None, "decision_source": None,
                                        "reason_codes": [], "reasons": []}
            return result

        shirts = mockup_set(root)["Hoodie"]
        self.colors = classifier.ClassificationService(
            scope=colors.scope(table), references=partial(colors.references, table), ask=ask_color,
            download=fake_download(root / "designs", self.downloads), ai_available=lambda: self.ready, out_dir=root / "out",
            designs_dir=root / "designs", measure=measure, popular=colors.load_popular(table),
            mockups={style: {name: shirts["BLACK"] for name in names} for style, names in table.items()})
        self.service = listings.ListingService(catalog=listings.Catalog.load(table), colors=self.colors,
                                               titles=titles.TitleService(ask=ask_title, ai_model="gpt-thu"))
        self.store = jobs.JobStore(root / "listings.sqlite")
        self.addCleanup(self.store.close)
        self.runner = jobs.JobRunner(self.store, main.listing_processor(self.service), workers=1, journal=JobLog(root / "logs"))
        main.app.dependency_overrides.update({
            main.get_service: lambda: self.colors, main.get_listing_service: lambda: self.service,
            main.get_listing_runner: lambda: self.runner, main.get_settings: lambda: Settings(api_key=None)})
        self.addCleanup(main.app.dependency_overrides.clear)
        self.client = TestClient(main.app)

    def submit(self, key=None, **fields):
        body = {"title": "Mama Bear Shirt", "design_url": URL, "product_type": "tshirt", **fields}
        return self.client.post(PATH, json=body, headers={"Idempotency-Key": key} if key else {})

    def finish(self, **fields):
        accepted = self.submit(**fields)
        self.assertEqual((accepted.status_code, accepted.json()["status"]), (202, "queued"), accepted.text)
        self.runner.run_pending()
        return self.client.get(f"{PATH}/{accepted.json()['id']}").json()

    def test_draft_has_exactly_the_documented_fields(self):
        body = self.finish()
        self.assertEqual((body["status"], body["error"]), ("completed", None))
        result = body["result"]
        self.assertEqual(set(result), {"design_id", "style_code", "category", "original_title", "title_options", "title_note",
                                       "description", "colors", "sizes", "size_chart_url", "currency", "package", "rule_version",
                                       "title_rule_version"})
        self.assertEqual((result["style_code"], result["category"], result["currency"]), ("G5000", "T-Shirt", "USD"))
        self.assertEqual(result["sizes"][0], {"size": "S", "price": "19.99", "stock": 999})
        self.assertEqual((len(result["sizes"]), result["sizes"][-1]["price"]), (8, "24.99"))
        self.assertEqual(result["size_chart_url"], self.service.catalog.products["G5000"].size_chart_url)
        self.assertTrue(result["size_chart_url"].startswith("https://"))
        self.assertEqual(result["package"], {"weight_g": 272, "length_cm": 30, "width_cm": 23, "height_cm": 3})
        self.assertIn("everyday tee", result["description"])
        self.assertIn("\n\n✦ PRODUCT DETAILS\n\n- Fabric", result["description"])

    def test_colors_are_top_ten_hop_with_hex(self):
        chosen = self.finish()["result"]["colors"]
        self.assertEqual(len(chosen), 10)
        self.assertEqual(set(chosen[0]), {"color", "hex", "score", "decision_source"})
        scores = [color["score"] for color in chosen]
        self.assertEqual(scores, sorted(scores, reverse=True))
        self.assertGreaterEqual(scores[-1], 7)
        table = colors.load()["G5000"]
        for color in chosen:
            self.assertEqual(color["hex"], table[color["color"]])
        self.assertNotIn("WHITE", [color["color"] for color in chosen])  # design trắng

    def test_three_titles_with_every_message(self):
        result = self.finish(title="  Old Mama\nTee ")["result"]
        self.assertEqual(result["original_title"], "  Old Mama\nTee ")  # đúng như lúc gửi
        self.assertEqual([t["rank"] for t in result["title_options"]], [1, 2, 3])
        blocked = result["title_options"][2]
        self.assertFalse(blocked["passed"])
        self.assertIn("ip_brand", [v["code"] for v in blocked["violations"]])
        self.assertTrue(all(v["message"] and v["level"] for v in blocked["violations"]))
        self.assertIn("Chưa có title dùng được", result["title_note"])
        self.assertIn("Old Mama Tee", self.prompts[0])

    def test_comfort_colors_title_uses_c1717_and_allows_the_brand(self):
        self.titles = ["Comfort Colors " + GOOD] * 3
        result = self.finish(title="Mama Comfort Color Tee")["result"]
        self.assertEqual((result["style_code"], result["sizes"][0]["price"]), ("C1717", "24.99"))
        self.assertTrue(result["title_options"][0]["passed"])
        self.assertIn("Mama Comfort Colors Tee", self.prompts[0])  # AI nhận đúng tên hãng

    def test_gildan_title_may_not_claim_comfort_colors(self):
        self.titles = ["Comfort Colors " + GOOD] * 3
        self.assertFalse(any(t["passed"] for t in self.finish()["result"]["title_options"]))

    def test_paused_styles_are_refused_before_downloading(self):
        for product_type, style in (("hoodie", "C1567"), ("sweatshirt", "C1566")):
            response = self.submit(product_type=product_type, title="Comfort Colors Mama")
            self.assertEqual((response.status_code, response.json()["error"]["code"]), (400, "style_paused"))
            self.assertIn(style, response.json()["error"]["message"])
        self.assertEqual((self.downloads, self.store.count("queued")), ([], 0))

    def test_color_ai_errors_drop_the_color(self):
        self.hard = {"BLACK"}
        body = self.finish()
        self.assertEqual(body["status"], "completed")
        self.assertNotIn("BLACK", [color["color"] for color in body["result"]["colors"]])

    def test_no_hop_color_is_empty_but_ai_failure_is_failed(self):
        self.sunk = True
        self.assertEqual(self.finish()["result"]["colors"], [])
        self.hard = {"*"}
        with self.assertLogs("agent.listings", "WARNING"):
            body = self.finish()
        self.assertEqual((body["status"], body["error"]["code"]), ("failed", "ai_unavailable"))

    def test_title_ai_error_or_wrong_count_fails_the_run(self):
        for answer in (ProviderError("chi tiết nội bộ"), [GOOD, GOOD]):
            self.titles = answer
            with self.assertLogs("agent.titles", "WARNING"):
                body = self.finish()
            self.assertEqual((body["status"], body["result"], body["error"]["code"]), ("failed", None, "ai_unavailable"))
            self.assertNotIn("nội bộ", json.dumps(body, ensure_ascii=False))

    def test_link_is_never_stored(self):
        body = self.finish()
        stored = json.dumps(self.store.get(body["id"])) + (self.root / "logs" / f"{body['id']}.jsonl").read_text(encoding="utf-8")
        self.assertNotIn("zipimgs", stored + self.prompts[0] + json.dumps(body))

    def test_same_key_returns_the_first_run_and_another_request_conflicts(self):
        first, again = self.submit("k1"), self.submit("k1")
        self.assertEqual((first.status_code, again.status_code), (202, 200))
        self.assertEqual(first.json()["id"], again.json()["id"])
        self.assertEqual(self.submit("k1", title="Khac").status_code, 409)

    def test_wrong_requests_are_422_before_downloading(self):
        for fields in ({"title": None}, {"title": "  "}, {"title": "x" * 501}, {"title": "a https://b.co"}, {"design_url": None},
                       {"product_type": "tank"}, {"product_type": "T-Shirt"}, {"style_code": "G5000"}):
            response = self.submit(**fields)
            self.assertEqual((response.status_code, response.json()["error"]["code"]), (422, "invalid_input"), fields)
        self.assertEqual(self.downloads, [])

    def test_ai_not_ready_is_503_unknown_id_is_404_and_key_is_required(self):
        self.ready = False
        self.assertEqual(self.submit().status_code, 503)
        self.assertEqual(self.client.get(f"{PATH}/khong-co").status_code, 404)
        main.app.dependency_overrides[main.get_settings] = lambda: Settings(api_key="k" * 32)
        self.assertEqual((self.submit().status_code, self.client.get(f"{PATH}/x").status_code), (401, 401))

    def test_own_queue(self):
        settings = Settings.from_env({"AGENT_LISTING_WORKERS": "3"})
        self.assertEqual(len({settings.queue_path, settings.title_queue_path, settings.listing_queue_path}), 3)
        self.assertEqual((settings.listing_workers, Settings(api_key=None).listing_workers), (3, 1))


if __name__ == "__main__":
    unittest.main()
