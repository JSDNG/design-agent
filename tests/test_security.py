"""Test bảo mật của server: khoá API khai báo trong OpenAPI (nút Authorize ở /docs), khoá đủ mạnh, bật tắt /docs,
header an toàn trên mọi response. Không gọi mạng."""

import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient  # noqa: E402

from app.api import main  # noqa: E402
from app.core.config import MIN_KEY_LENGTH, Settings  # noqa: E402

KEY = "k" * MIN_KEY_LENGTH


class OpenApiSecurityTest(unittest.TestCase):
    def setUp(self):
        main.app.dependency_overrides[main.get_settings] = lambda: Settings(api_key=KEY)
        self.client = TestClient(main.app)

    def tearDown(self):
        main.app.dependency_overrides.clear()

    def test_bearer_scheme_is_declared_so_docs_show_authorize(self):
        schema = main.app.openapi()
        self.assertEqual(schema["components"]["securitySchemes"]["AgentApiKey"],
                         {"type": "http", "scheme": "bearer", "description": main.KEY_DESCRIPTION})

    def test_every_v1_route_requires_the_key_and_health_does_not(self):
        paths = main.app.openapi()["paths"]
        for path, operations in paths.items():
            for method, operation in operations.items():
                expected = [{"AgentApiKey": []}] if path.startswith("/v1/") else None
                self.assertEqual(operation.get("security"), expected, f"{method.upper()} {path}")

    def test_wrong_scheme_missing_or_wrong_key_is_401_with_challenge(self):
        for headers in ({}, {"Authorization": f"Basic {KEY}"}, {"Authorization": "Bearer sai"},
                        {"Authorization": f"Bearer {KEY}x"}):
            response = self.client.get("/v1/design-classifications/x", headers=headers)
            self.assertEqual(response.status_code, 401, headers)
            self.assertEqual(response.headers["www-authenticate"], "Bearer")
            self.assertEqual(response.json(), {"error": {"code": "unauthorized", "message": "Sai hoặc thiếu khoá API"}})
        self.assertEqual(self.client.get("/v1/design-classifications/x", headers={"Authorization": f"Bearer {KEY}"}).status_code, 404)

    def test_responses_carry_safe_headers(self):
        for path in ("/health", "/v1/design-classifications/x"):
            headers = self.client.get(path).headers
            self.assertEqual(headers["x-content-type-options"], "nosniff")
            self.assertEqual(headers["cache-control"], "no-store")
            self.assertEqual(headers["referrer-policy"], "no-referrer")
            self.assertEqual(headers["x-frame-options"], "DENY")


    def test_unexpected_error_hides_details(self):
        class Broken:
            def styles(self):
                raise RuntimeError("chi tiết nội bộ /Users/x")

        main.app.dependency_overrides[main.get_service] = lambda: Broken()
        client = TestClient(main.app, raise_server_exceptions=False)
        with self.assertLogs("agent.server", "ERROR"):
            response = client.get("/v1/styles", headers={"Authorization": f"Bearer {KEY}"})
        self.assertEqual(response.status_code, 500)
        self.assertEqual(response.json(), {"error": {"code": "internal_error", "message": "Lỗi nội bộ của agent"}})
        self.assertNotIn("/Users/x", response.text)


class SettingsSecurityTest(unittest.TestCase):
    def test_short_key_is_refused_at_startup(self):
        with self.assertRaises(SystemExit):
            main.check_startup(Settings(api_key="ngan"), host="0.0.0.0", no_auth=False)
        main.check_startup(Settings(api_key=KEY), host="0.0.0.0", no_auth=False)

    def test_key_and_no_auth_together_is_refused(self):
        with self.assertRaises(SystemExit):
            main.check_startup(Settings(api_key=KEY), host="127.0.0.1", no_auth=True)

    def test_public_url_must_be_https_unless_it_is_this_machine(self):
        for url in ("https://agent.example.com", "http://127.0.0.1:8000", "http://localhost:8000", None):
            main.check_startup(Settings(api_key=KEY, public_url=url), host="0.0.0.0", no_auth=False)
        for url in ("http://agent.example.com", "ftp://agent.example.com", "agent.example.com", "https://"):
            with self.assertRaises(SystemExit, msg=url):
                main.check_startup(Settings(api_key=KEY, public_url=url), host="0.0.0.0", no_auth=False)

    def test_public_url_is_read_without_a_trailing_slash_and_shown_in_openapi(self):
        self.assertEqual(Settings.from_env({"AGENT_URL": " https://agent.example.com/ "}).public_url,
                         "https://agent.example.com")
        self.assertIsNone(Settings.from_env({"AGENT_URL": ""}).public_url)
        self.assertEqual(main.openapi_servers(Settings(api_key=KEY, public_url="https://agent.example.com")),
                         {"servers": [{"url": "https://agent.example.com"}]})
        self.assertEqual(main.openapi_servers(Settings(api_key=KEY)), {})

    def test_docs_are_off_unless_turned_on(self):
        self.assertFalse(Settings.from_env({}).docs)
        for value in ("1", "true", "TRUE", "yes", "on"):
            self.assertTrue(Settings.from_env({"AGENT_DOCS": value}).docs, value)
        self.assertFalse(Settings.from_env({"AGENT_DOCS": "false"}).docs)
        self.assertEqual(main.docs_urls(Settings(api_key=KEY)),
                         {"docs_url": None, "redoc_url": None, "openapi_url": None})
        self.assertEqual(main.docs_urls(Settings(api_key=KEY, docs=True)),
                         {"docs_url": "/docs", "redoc_url": None, "openapi_url": "/openapi.json"})


if __name__ == "__main__":
    unittest.main()
