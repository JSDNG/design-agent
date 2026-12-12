"""Quy ước API (README mục "Quy ước API"): đối chiếu Zalando RESTful API Guidelines cho tên đường dẫn và trường JSON,
Microsoft REST API Guidelines cho việc chạy nền và dạng lỗi. Kiểm trên OpenAPI sinh ra, không gọi mạng."""

import re
import sys
import tomllib
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient  # noqa: E402

from app.api import main  # noqa: E402
from app.core.config import VERSION, Settings  # noqa: E402

KEBAB = re.compile(r"^[a-z][a-z0-9-]*$")
SNAKE = re.compile(r"^[a-z][a-z0-9_]*$")


def schemas():
    return main.app.openapi()["components"]["schemas"]


class NamingTest(unittest.TestCase):
    def test_path_segments_are_kebab_case_plural_nouns_under_v1(self):
        for path in main.app.openapi()["paths"]:
            segments = [s for s in path.strip("/").split("/") if not s.startswith("{")]
            for segment in segments:
                self.assertRegex(segment, KEBAB, path)
            if path != "/health":
                self.assertEqual(segments[0], "v1", path)
                self.assertTrue(segments[-1].endswith("s"), f"{path}: tài nguyên đặt tên số nhiều")

    def test_json_properties_are_snake_case_and_arrays_plural(self):
        for name, schema in schemas().items():
            if name.startswith("Body_"):  # multipart của /v1/instant-classifications
                continue
            for prop, spec in schema.get("properties", {}).items():
                self.assertRegex(prop, SNAKE, f"{name}.{prop}")
                if spec.get("type") == "array":
                    self.assertTrue(prop.endswith("s"), f"{name}.{prop}: mảng đặt tên số nhiều")

    def test_booleans_are_never_nullable(self):
        for name, schema in schemas().items():
            for prop, spec in schema.get("properties", {}).items():
                types = [item.get("type") for item in spec.get("anyOf", [])] or [spec.get("type")]
                if "boolean" in types:
                    self.assertNotIn("null", types, f"{name}.{prop}")

    def test_times_are_declared_as_date_time(self):
        for name, prop in (("DesignClassification", "created_at"), ("DesignClassification", "started_at"),
                           ("DesignClassification", "finished_at"), ("ClassificationResult", "run_at")):
            spec = schemas()[name]["properties"][prop]
            formats = [item.get("format") for item in spec.get("anyOf", [])] + [spec.get("format")]
            self.assertIn("date-time", formats, f"{name}.{prop}")

    def test_status_monitor_has_id_status_result_error(self):
        props = schemas()["DesignClassification"]["properties"]
        self.assertTrue({"id", "status", "result", "error"} <= set(props))


class ErrorFormatTest(unittest.TestCase):
    def setUp(self):
        main.app.dependency_overrides[main.get_settings] = lambda: Settings(api_key="k" * 32)
        self.client = TestClient(main.app)

    def tearDown(self):
        main.app.dependency_overrides.clear()

    def test_every_error_response_in_openapi_uses_error_body(self):
        for path, operations in main.app.openapi()["paths"].items():
            for method, operation in operations.items():
                for status_code, response in operation["responses"].items():
                    if status_code.startswith(("4", "5")):
                        ref = response["content"]["application/json"]["schema"]["$ref"]
                        self.assertTrue(ref.endswith("/ErrorBody"), f"{method.upper()} {path} {status_code}")
        self.assertNotIn("HTTPValidationError", schemas())

    def test_unknown_path_and_wrong_method_use_the_same_shape_in_vietnamese(self):
        missing = self.client.get("/v1/khong-co")
        self.assertEqual(missing.json(), {"error": {"code": "not_found", "message": "Không có đường dẫn này"}})
        wrong = self.client.delete("/health")
        self.assertEqual((wrong.status_code, wrong.json()["error"]["code"]), (405, "method_not_allowed"))


class VersionTest(unittest.TestCase):
    def test_one_version_everywhere(self):
        project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
        compose = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
        self.assertEqual(project, VERSION)
        self.assertIn(f"image: design-color-agent:{VERSION}", compose)
        self.assertEqual(main.app.version, VERSION)
        self.assertEqual(TestClient(main.app).get("/health").json()["version"], VERSION)


if __name__ == "__main__":
    unittest.main()
