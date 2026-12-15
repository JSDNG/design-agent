"""Test API chạy thử: nhận request, trả kết quả từng màu. Không gọi mạng, không gọi GPT thật."""

import dataclasses
import io
import json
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
from app.core import checks  # noqa: E402

URL = "https://zipimgs.com/supover/designs/a.png"
SCOPE = {("Hoodie", "BLACK"), ("Hoodie", "WHITE"), ("Hoodie", "SAND")}
REFERENCES = {"BLACK": ["#000000"], "WHITE": ["#ffffff"], "SAND": ["#cbb994"]}


def png_bytes():
    pixels = np.zeros((120, 100, 4), dtype=np.uint8)
    pixels[20:100, 20:80] = (255, 255, 255, 255)
    buffer = io.BytesIO()
    Image.fromarray(pixels, "RGBA").save(buffer, "PNG")
    return buffer.getvalue()


def needs_vision(design, style, colors, scope, references):
    """Kết quả code giả: SAND còn là ca khó để kiểm phần gửi GPT."""
    result = workflow.measure(design, style, colors, scope, references)
    for color in result["colors"]:
        if color["name"] == "SAND":
            color["result"] = {**color["result"], "status": "needs_vision", "label": None, "score": None,
                               "decision_source": None, "reason_codes": [], "reasons": [], "note": "Chưa đủ rõ"}
    return result


def mockup_set(root, names=("BLACK", "SAND")):
    """Bộ mockup trơn thử cho các màu names (WHITE không có mockup)."""
    rows = ["style_code,color_name,file,side,image_width,image_height,print_x,print_y,print_width,print_height"]
    for name in names:
        pixels = np.zeros((100, 100, 4), dtype=np.uint8)
        pixels[10:90, 20:80] = (*bytes.fromhex(REFERENCES[name][0][1:]), 255)
        path = Path(root) / "mockups" / f"{name.lower()}-front.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        Image.fromarray(pixels, "RGBA").save(path)
        rows.append(f"G5000,{name},{path.name},front,100,100,30,20,40,50")
    table = Path(root) / "mockups.csv"
    table.write_text("\n".join(rows) + "\n", encoding="utf-8")
    found = mockup.load_set(REFERENCES, table, Path(root) / "mockups")
    return lambda: found


class ApiTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        root = Path(self.folder.name)
        self.sent, self.downloads = [], []

        def download(url):
            self.downloads.append(url)
            path = root / "designs" / "d.png"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(png_bytes())
            return path

        def ask(image, prompt, schema):
            self.sent.append(Path(image).name)
            return {"label": "can_nhac", "score": 5, "reason_codes": ["chim_vien_manh"], "reasons": ["Viền chìm"]}

        self.service = checks.CheckService(
            scope=SCOPE, references=lambda style: REFERENCES, ask=ask, download=download, gpt_available=lambda: True,
            mockups=mockup_set(root), out_dir=root / "out", designs_dir=root / "designs", measure=needs_vision)
        main.app.dependency_overrides[main.get_service] = lambda: self.service
        self.client = TestClient(main.app)

    def tearDown(self):
        main.app.dependency_overrides.clear()
        self.folder.cleanup()

    def runs(self):
        lines = (Path(self.folder.name) / "out" / "runs.jsonl").read_text(encoding="utf-8").splitlines()
        return [json.loads(line) for line in lines]

    def test_health_reports_rule_and_prompt_versions(self):
        body = self.client.get("/health").json()
        self.assertEqual((body["status"], body["rule_version"], body["prompt_version"]), ("ok", "v4.2", "p7"))
        self.assertNotIn("prompt_versions", body)

    def test_styles_list_the_colours_that_can_be_checked(self):
        body = self.client.get("/v1/styles").json()
        self.assertEqual(body, {"Hoodie": ["BLACK", "SAND", "WHITE"]})

    def test_request_by_url_returns_one_result_per_colour_without_the_link(self):
        response = self.client.post("/v1/checks", json={"design_url": URL, "product_style": "Hoodie",
                                                        "colors": ["BLACK", "WHITE"]})
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual([(c["color"], c["label"], c["decision_source"], c["seller_view"]) for c in body["colors"]],
                         [("BLACK", "hop", "code", "khong_hien"), ("WHITE", "khong_hop", "code", "canh_bao")])
        self.assertIn("-api-", body["run_id"])
        self.assertNotIn("zipimgs", response.text)
        self.assertEqual(self.runs()[0]["run_id"], body["run_id"])
        self.assertNotIn("zipimgs", json.dumps(self.runs()))

    def test_hard_case_stays_pending_unless_gpt_is_asked_for(self):
        body = self.client.post("/v1/checks", json={"design_url": URL, "product_style": "Hoodie",
                                                    "colors": ["BLACK", "SAND"]}).json()
        sand = body["colors"][1]
        self.assertEqual((sand["status"], sand["label"]), ("needs_vision", None))
        self.assertEqual(self.sent, [])

    def test_gpt_sees_only_the_hard_colour(self):
        body = self.client.post("/v1/checks", json={"design_url": URL, "product_style": "Hoodie",
                                                    "colors": ["BLACK", "SAND"], "use_gpt": True}).json()
        black, sand = body["colors"]
        self.assertEqual(self.sent, [f"{body['design_id']}-SAND.png"])
        self.assertEqual((sand["label"], sand["decision_source"], sand["gpt"]["prompt_version"], sand["seller_view"]),
                         ("can_nhac", "gpt_vision", "p7", "khong_hien"))
        self.assertIsNone(black["gpt"])

    def test_gpt_requested_but_not_installed_is_service_unavailable(self):
        self.service = dataclasses.replace(self.service, gpt_available=lambda: False)
        response = self.client.post("/v1/checks", json={"design_url": URL, "product_style": "Hoodie",
                                                        "colors": ["SAND"], "use_gpt": True})
        self.assertEqual(response.status_code, 503)

    def test_link_from_another_host_is_refused_before_download_without_echoing_it(self):
        response = self.client.post("/v1/checks", json={"design_url": "https://example.com/secret-token.png",
                                                        "product_style": "Hoodie", "colors": ["BLACK"]})
        self.assertEqual(response.status_code, 400)
        self.assertNotIn("secret-token", response.text)
        self.assertEqual(self.downloads, [])

    def test_failed_download_is_bad_gateway(self):
        def broken(url):
            raise ValueError("Tải design lỗi: timeout")

        self.service = dataclasses.replace(self.service, download=broken)
        response = self.client.post("/v1/checks", json={"design_url": URL, "product_style": "Hoodie",
                                                        "colors": ["BLACK"]})
        self.assertEqual(response.status_code, 502)

    def test_unknown_colour_is_bad_request_with_choices(self):
        response = self.client.post("/v1/checks", json={"design_url": URL, "product_style": "Hoodie",
                                                        "colors": ["NAVY"]})
        self.assertEqual(response.status_code, 400)
        self.assertIn("BLACK, SAND, WHITE", response.json()["detail"])

    def test_empty_colour_list_is_rejected_by_the_schema(self):
        response = self.client.post("/v1/checks", json={"design_url": URL, "product_style": "Hoodie", "colors": []})
        self.assertEqual(response.status_code, 422)

    def test_upload_png_with_form_fields(self):
        response = self.client.post("/v1/checks/upload", files={"file": ("a.png", png_bytes(), "image/png")},
                                    data={"product_style": "Hoodie", "colors": ["BLACK", "WHITE"]})
        self.assertEqual(response.status_code, 200)
        self.assertEqual([c["color"] for c in response.json()["colors"]], ["BLACK", "WHITE"])
        self.assertEqual(self.runs()[0]["input"]["source"], "upload")

    def test_upload_that_is_not_a_png_is_refused(self):
        response = self.client.post("/v1/checks/upload", files={"file": ("a.png", b"not an image", "image/png")},
                                    data={"product_style": "Hoodie", "colors": ["BLACK"]})
        self.assertEqual(response.status_code, 400)


class ServerTest(unittest.TestCase):
    def test_server_listens_on_this_machine_only_by_default(self):
        self.assertEqual(main.parse_args([]).host, "127.0.0.1")


if __name__ == "__main__":
    unittest.main()
