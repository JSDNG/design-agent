"""Test API chấm ngay: nhận request, trả kết quả từng màu. Không gọi mạng, không gọi GPT thật."""

import dataclasses
import hashlib
import io
import json
import socket
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient  # noqa: E402

from agents.color_classifier import mockup, workflow  # noqa: E402
from app.api import main  # noqa: E402
from app.core import classifier, download, jobs  # noqa: E402
from app.core.joblog import JobLog  # noqa: E402
from app.core.config import Settings  # noqa: E402

URL = "https://zipimgs.com/supover/designs/a.png"
SCOPE = {("Hoodie", "BLACK"), ("Hoodie", "WHITE"), ("Hoodie", "SAND")}
REFERENCES = {"BLACK": ["#000000"], "WHITE": ["#ffffff"], "SAND": ["#cbb994"]}
POPULAR = {"Hoodie": ["SAND", "WHITE", "BLACK"]}  # theo thứ tự số đơn


def png_bytes():
    pixels = np.zeros((120, 100, 4), dtype=np.uint8)
    pixels[20:100, 20:80] = (255, 255, 255, 255)
    buffer = io.BytesIO()
    Image.fromarray(pixels, "RGBA").save(buffer, "PNG")
    return buffer.getvalue()


def public_dns(host, *args, **kwargs):
    """Mọi tên miền giả là địa chỉ Internet công khai; không gọi mạng."""
    return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443))]


def fake_download(folder, fetched, body=None):
    """download.save thật (kiểm link, lưu theo sha256) với phần tải giả; `fetched` ghi link đã thật sự tải."""
    def fetch(url):
        fetched.append(url)
        return png_bytes() if body is None else body()
    return lambda url: download.save(url, folder, fetch=fetch, resolve=public_dns)


def mockup_set(folder, names=("BLACK", "SAND")):
    """Kiểu áo Hoodie → {màu: Mockup} với ảnh áo trơn 200×200 trong folder; màu không có trong names thì chưa có mockup."""
    found = {}
    for name in names:
        shirt = Path(folder) / f"{name.lower()}-front.png"
        Image.new("RGBA", (200, 200), (90, 90, 90, 255)).save(shirt)
        found[name] = mockup.Mockup(shirt, (50, 40, 100, 120))
    return {"Hoodie": found}


def needs_vision(design, style, colors, scope, references):
    """Kết quả code giả: SAND còn là ca khó để kiểm phần gửi GPT."""
    result = workflow.measure(design, style, colors, scope, references)
    for color in result["colors"]:
        if color["name"] == "SAND":
            color["result"] = {**color["result"], "status": "needs_vision", "label": None, "score": None,
                               "decision_source": None, "reason_codes": [], "reasons": [], "note": "Chưa đủ rõ"}
    return result


class ApiCase(unittest.TestCase):
    """Server với dịch vụ giả: tải giả, AI giả ghi tên ảnh đã gửi, hàng đợi và nhật ký trong thư mục tạm."""

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        root = Path(self.folder.name)
        self.sent, self.downloads = [], []

        def ask(image, prompt, schema):
            self.sent.append(Path(image).name)
            return {"label": "can_nhac", "score": 5, "reason_codes": ["chim_vien_manh"], "reasons": ["Viền chìm"]}

        self.service = classifier.ClassificationService(
            scope=SCOPE, references=lambda style: REFERENCES, ask=ask, download=fake_download(root / "designs", self.downloads),
            ai_available=lambda: True, out_dir=root / "out", designs_dir=root / "designs", measure=needs_vision,
            ai_model="gpt-thu", popular=POPULAR, mockups=mockup_set(root))
        self.store = jobs.JobStore(root / "jobs.sqlite")
        self.runner = jobs.JobRunner(self.store, lambda request: main.processor(self.service)(request), workers=1,
                                     journal=JobLog(root / "logs"))
        main.app.dependency_overrides.update({main.get_service: lambda: self.service, main.get_runner: lambda: self.runner,
                                              main.get_settings: lambda: Settings(api_key=None, ai_model="gpt-thu")})
        self.client = TestClient(main.app)

    def tearDown(self):
        main.app.dependency_overrides.clear()
        self.store.close()
        self.folder.cleanup()

    def runs(self):
        lines = (Path(self.folder.name) / "out" / "runs.jsonl").read_text(encoding="utf-8").splitlines()
        return [json.loads(line) for line in lines]


class ApiTest(ApiCase):
    """Luồng /v1/design-classifications: nhận, xử lý nền (chạy tay bằng run_pending), đọc lại; và /v1/instant-classifications."""

    def submit(self, **fields):
        return self.client.post("/v1/design-classifications", json={"design_url": URL, "style_code": "Hoodie", **fields})

    def check(self, **fields):
        """Gửi, xử lý nền, trả lượt phân loại đã xong."""
        accepted = self.submit(**fields)
        self.assertEqual(accepted.status_code, 202, accepted.text)
        self.runner.run_pending()
        return self.client.get(f"/v1/design-classifications/{accepted.json()['id']}")

    def test_health_reports_rule_prompt_and_ai_model(self):
        body = self.client.get("/health").json()
        self.assertEqual((body["status"], body["rule_version"], body["prompt_version"], body["ai_model"]),
                         ("ok", "v4.2", "p7", "gpt-thu"))
        self.assertNotIn("prompt_versions", body)

    def test_styles_list_the_colours_that_can_be_checked(self):
        body = self.client.get("/v1/styles").json()
        self.assertEqual(body, {"Hoodie": ["BLACK", "SAND", "WHITE"]})

    def test_one_result_per_colour_without_the_link(self):
        response = self.check(colors=["BLACK", "WHITE"])
        body = response.json()
        self.assertEqual(body["status"], "completed")
        result = body["result"]
        self.assertEqual(result["style_code"], "Hoodie")
        self.assertEqual([(c["color"], c["label"], c["decision_source"], c["seller_view"]) for c in result["colors"]],
                         [("BLACK", "hop", "code", "khong_hien"), ("WHITE", "khong_hop", "code", "canh_bao")])
        self.assertIn("-api-", result["run_id"])
        self.assertNotIn("zipimgs", response.text)
        self.assertEqual(self.runs()[0]["run_id"], result["run_id"])
        self.assertNotIn("zipimgs", json.dumps(self.runs()))

    def test_ai_review_is_no_longer_a_request_field(self):
        """AI luôn xem ca khó: gửi ai_review (tên trường cũ) là trường lạ, báo 422 để bên gọi bỏ đi."""
        for value in (True, False):
            response = self.submit(colors=["SAND"], ai_review=value)
            self.assertEqual((response.status_code, response.json()["error"]["code"]), (422, "invalid_input"), value)
        self.assertIsNone(self.store.claim_next())

    def test_ai_sees_only_the_hard_colour(self):
        result = self.check(colors=["BLACK", "SAND"]).json()["result"]
        black, sand = result["colors"]
        self.assertEqual(self.sent, [f"{result['design_id']}-Hoodie-SAND.png"])
        self.assertEqual((sand["label"], sand["decision_source"], sand["ai_review"]["prompt_version"],
                          sand["ai_review"]["model"], sand["seller_view"]), ("can_nhac", "ai_review", "p7", "gpt-thu", "khong_hien"))
        self.assertIsNone(black["ai_review"])

    def test_ai_sees_the_design_on_the_plain_mockup(self):
        self.check(colors=["SAND"])
        with Image.open(Path(self.folder.name) / "out" / "images" / self.sent[0]) as image:
            self.assertEqual(image.size, (200, 200))

    def test_hard_colour_without_a_mockup_is_not_sent_to_the_ai(self):
        self.service = dataclasses.replace(self.service, mockups=mockup_set(self.folder.name, names=("BLACK",)))
        sand = self.check(colors=["SAND"]).json()["result"]["colors"][0]
        self.assertEqual(self.sent, [])
        self.assertEqual((sand["status"], sand["label"], sand["ai_review"]), ("needs_vision", None, None))
        self.assertEqual(sand["note"], workflow.NO_MOCKUP_NOTE)

    def test_ai_not_installed_is_503_at_submit(self):
        self.service = dataclasses.replace(self.service, ai_available=lambda: False)
        response = self.submit(colors=["SAND"])
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["error"]["code"], "ai_unavailable")

    def test_any_public_https_link_is_downloaded_at_submit(self):
        response = self.submit(design_url="https://cdn.bat-ky.example/x/front.png?sig=1", colors=["BLACK"])
        self.assertEqual(response.status_code, 202)
        self.assertEqual(len(self.downloads), 1)

    def test_internal_or_plain_http_links_are_refused_without_echoing_them(self):
        for url in ("https://10.0.0.1/secret-token.png", "https://169.254.169.254/secret-token",
                    "http://cdn.example.com/secret-token.png"):
            response = self.submit(design_url=url, colors=["BLACK"])
            self.assertEqual((response.status_code, response.json()["error"]["code"]), (400, "invalid_input"), url)
            self.assertNotIn("secret-token", response.text)
        self.assertEqual(self.downloads, [])
        self.assertIsNone(self.store.claim_next())

    def test_link_that_cannot_be_downloaded_is_502_at_submit_and_not_queued(self):
        def broken():
            raise download.DownloadFailed("máy chủ trả 403")

        self.service = dataclasses.replace(self.service, download=fake_download(
            Path(self.folder.name) / "designs", self.downloads, body=broken))
        response = self.submit(design_url="https://cdn.example.com/a.png?sig=bimat", colors=["BLACK"])
        self.assertEqual((response.status_code, response.json()["error"]["code"]), (502, "download_failed"))
        self.assertIn("403", response.json()["error"]["message"])
        self.assertNotIn("bimat", response.text)
        self.assertIsNone(self.store.claim_next())

    def test_link_to_a_file_that_is_not_png_is_400(self):
        self.service = dataclasses.replace(self.service, download=fake_download(
            Path(self.folder.name) / "designs", self.downloads, body=lambda: b"<html>trang dang nhap</html>"))
        response = self.submit(colors=["BLACK"])
        self.assertEqual((response.status_code, response.json()["error"]["code"]), (400, "invalid_input"))
        self.assertIsNone(self.store.claim_next())

    def test_each_classification_has_a_log_by_id_without_the_link(self):
        accepted = self.submit(design_url="https://cdn.example.com/a.png?sig=bimat", colors=["BLACK", "SAND"])
        self.runner.run_pending()
        classification_id = accepted.json()["id"]
        lines = self.runner.journal.read(classification_id)
        self.assertEqual([line["event"] for line in lines if line["event"] != "log"], ["received", "started", "completed"])
        self.assertEqual(lines[0]["request"]["design_sha256"], hashlib.sha256(png_bytes()).hexdigest())
        self.assertNotIn("bimat", self.runner.journal.path(classification_id).read_text(encoding="utf-8"))

    def test_queue_keeps_the_file_hash_not_the_link(self):
        self.submit(design_url="https://cdn.example.com/a.png?sig=bimat", colors=["sand"])
        queued = self.store.claim_next()["request"]
        self.assertEqual(queued, {"design_sha256": hashlib.sha256(png_bytes()).hexdigest(), "style_code": "Hoodie",
                                  "colors": ["SAND"]})

    def test_unknown_colour_is_skipped_and_the_others_are_classified(self):
        done = self.check(colors=["NAVY", "black", "sand"]).json()
        self.assertEqual(done["status"], "completed")
        colors = done["result"]["colors"]
        self.assertEqual([c["color"] for c in colors], ["NAVY", "BLACK", "SAND"])
        navy = colors[0]
        self.assertEqual((navy["status"], navy["label"], navy["score"], navy["decision_source"], navy["seller_view"],
                          navy["metrics"], navy["ai_review"]),
                         ("unknown_color", None, None, None, "khong_hien", None, None))
        self.assertIn("bảng màu chuẩn của Hoodie", navy["note"])
        self.assertEqual(colors[1]["status"], "completed")
        self.assertEqual([c["name"] for c in self.runs()[0]["colors"]], ["BLACK", "SAND"])

    def test_unknown_style_or_only_unknown_colours_is_refused_before_queueing_with_choices(self):
        response = self.submit(colors=["NAVY", "PINK"])
        self.assertEqual((response.status_code, response.json()["error"]["code"]), (400, "invalid_input"))
        self.assertIn("NAVY, PINK", response.json()["error"]["message"])
        self.assertIn("BLACK, SAND, WHITE", response.json()["error"]["message"])
        self.assertEqual(self.client.post("/v1/design-classifications", json={"design_url": URL, "style_code": "G0",
                                                                    "colors": ["BLACK"]}).status_code, 400)
        self.assertIsNone(self.store.claim_next())
        self.assertEqual(self.downloads, [])

    def test_instant_check_skips_an_unknown_colour(self):
        response = self.client.post("/v1/instant-classifications", files={"file": ("a.png", png_bytes(), "image/png")},
                                    data={"style_code": "Hoodie", "colors": ["BLACK", "NAVY"]})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual([(c["color"], c["status"]) for c in response.json()["colors"]],
                         [("BLACK", "completed"), ("NAVY", "unknown_color")])

    def test_malformed_request_lists_fields_without_echoing_values(self):
        response = self.client.post("/v1/design-classifications", json={"design_url": "https://zipimgs.com/x.png?sig=bimat",
                                                              "colors": []})
        self.assertEqual(response.status_code, 422)
        error = response.json()["error"]
        self.assertEqual(error["code"], "invalid_input")
        self.assertEqual({d["target"] for d in error["details"]}, {"style_code", "colors"})
        self.assertNotIn("bimat", response.text)

    def test_old_routes_are_gone(self):
        for path in ("/v1/jobs", "/v1/checks", "/v1/checks/upload"):
            response = self.client.post(path, json={})
            self.assertEqual((response.status_code, response.json()["error"]["code"]), (404, "not_found"), path)

    def test_instant_check_with_an_uploaded_png(self):
        response = self.client.post("/v1/instant-classifications", files={"file": ("a.png", png_bytes(), "image/png")},
                                    data={"style_code": "Hoodie", "colors": ["BLACK", "WHITE"]})
        self.assertEqual(response.status_code, 200)
        self.assertEqual([c["color"] for c in response.json()["colors"]], ["BLACK", "WHITE"])
        self.assertEqual(self.runs()[0]["input"], {"source": "upload", "ai_review": True})

    def test_instant_check_sends_the_hard_colour_to_the_ai(self):
        response = self.client.post("/v1/instant-classifications", files={"file": ("a.png", png_bytes(), "image/png")},
                                    data={"style_code": "Hoodie", "colors": ["SAND"]})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["colors"][0]["decision_source"], "ai_review")
        self.assertEqual(len(self.sent), 1)

    def test_instant_check_that_is_not_a_png_is_refused(self):
        response = self.client.post("/v1/instant-classifications", files={"file": ("a.png", b"not an image", "image/png")},
                                    data={"style_code": "Hoodie", "colors": ["BLACK"]})
        self.assertEqual((response.status_code, response.json()["error"]["code"]), (400, "invalid_input"))


class ShortlistApiTest(ApiCase):
    """/v1/color-shortlists: chọn sơ bộ màu trước khi gen mockup, chỉ dùng code, trả ngay."""

    def shortlist(self, **fields):
        return self.client.post("/v1/color-shortlists", json={"design_url": URL, "style_code": "Hoodie", **fields})

    def test_best_sellers_minus_clear_misfits_in_order_of_orders(self):
        response = self.shortlist()
        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        # Design trắng: trên áo trắng code đo chìm rõ → bỏ; SAND là ca khó → giữ; BLACK Hợp → giữ.
        self.assertEqual(body["selected_colors"], ["SAND", "BLACK"])
        self.assertEqual([item["color"] for item in body["excluded_colors"]], ["WHITE"])
        self.assertTrue(body["excluded_colors"][0]["reasons"])
        self.assertEqual(body["spare_colors"], [])
        self.assertEqual([c["color"] for c in body["colors"]], ["SAND", "WHITE", "BLACK"])
        self.assertEqual((body["style_code"], body["limit"], body["rule_version"]), ("Hoodie", 10, "v4.2"))
        self.assertEqual(self.sent, [], "chọn sơ bộ không gọi AI")
        self.assertIsNone(self.store.claim_next(), "chọn sơ bộ trả ngay, không xếp hàng")

    def test_limit_keeps_the_rest_as_spare(self):
        body = self.shortlist(limit=1).json()
        self.assertEqual((body["selected_colors"], body["spare_colors"]), (["SAND"], ["BLACK"]))

    def test_run_is_logged_without_the_link(self):
        body = self.shortlist(design_url="https://cdn.example.com/a.png?sig=bimat").json()
        self.assertEqual(self.runs()[0]["run_id"], body["run_id"])
        self.assertEqual(self.runs()[0]["input"], {"source": "shortlist", "ai_review": False})
        self.assertNotIn("bimat", json.dumps(self.runs()))

    def test_style_without_best_sellers_is_400_with_choices(self):
        response = self.shortlist(style_code="G0")
        self.assertEqual((response.status_code, response.json()["error"]["code"]), (400, "invalid_input"))
        self.assertIn("Hoodie", response.json()["error"]["message"])
        self.assertEqual(self.downloads, [], "kiểu áo sai thì không tải design")

    def test_limit_out_of_range_or_unknown_field_is_422(self):
        for fields in ({"limit": 0}, {"limit": 21}, {"colors": ["BLACK"]}):
            self.assertEqual(self.shortlist(**fields).status_code, 422, fields)

    def test_internal_link_is_refused(self):
        response = self.shortlist(design_url="https://10.0.0.1/secret-token.png")
        self.assertEqual((response.status_code, response.json()["error"]["code"]), (400, "invalid_input"))
        self.assertNotIn("secret-token", response.text)


class ServerTest(unittest.TestCase):
    def test_server_listens_on_this_machine_only_by_default(self):
        self.assertEqual(main.parse_args([]).host, "127.0.0.1")


if __name__ == "__main__":
    unittest.main()
