"""Test hàng đợi và API phân loại: hàng đợi bền, chống trùng, xác thực. Không gọi mạng, không gọi GPT thật."""

import dataclasses
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient  # noqa: E402

from app.api import main  # noqa: E402
from app.core import classifier, jobs  # noqa: E402
from app.core.config import Settings  # noqa: E402
from providers import openai_api  # noqa: E402
from tests.test_api import REFERENCES, SCOPE, URL, fake_download, mockup_set, needs_vision  # noqa: E402

KEY = "khoa-thu-" + "x" * 32
AUTH = {"Authorization": f"Bearer {KEY}"}
REQUEST = {"design_url": URL, "style_code": "Hoodie", "colors": ["BLACK", "SAND"]}


class JobStoreTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.store = jobs.JobStore(Path(self.folder.name) / "jobs.sqlite")

    def tearDown(self):
        self.store.close()
        self.folder.cleanup()

    def test_same_key_and_request_returns_the_same_job(self):
        first, created = self.store.create(REQUEST, "k1")
        again, created_again = self.store.create(REQUEST, "k1")
        self.assertEqual((first["job_id"], created, created_again), (again["job_id"], True, False))

    def test_same_key_with_another_request_is_a_conflict(self):
        self.store.create(REQUEST, "k1")
        with self.assertRaises(jobs.IdempotencyConflict):
            self.store.create({**REQUEST, "colors": ["WHITE"]}, "k1")

    def test_key_from_before_ai_review_was_dropped_still_finds_its_job(self):
        old, _ = self.store.create({**REQUEST, "ai_review": True}, "k1")
        again, created = self.store.create(REQUEST, "k1")
        self.assertEqual((again["job_id"], created), (old["job_id"], False))
        self.store.create({**REQUEST, "ai_review": False}, "k2")  # lượt cũ không có AI xem: kết quả khác, không dùng lại
        with self.assertRaises(jobs.IdempotencyConflict):
            self.store.create(REQUEST, "k2")

    def test_jobs_are_claimed_once_in_order(self):
        a, _ = self.store.create(REQUEST, None)
        b, _ = self.store.create(REQUEST, None)
        self.assertEqual(self.store.claim_next()["job_id"], a["job_id"])
        self.assertEqual(self.store.claim_next()["job_id"], b["job_id"])
        self.assertIsNone(self.store.claim_next())
        self.assertEqual(self.store.get(a["job_id"])["status"], "running")

    def test_jobs_left_running_by_a_crash_are_queued_again(self):
        job, _ = self.store.create(REQUEST, None)
        self.store.claim_next()
        reopened = jobs.JobStore(Path(self.folder.name) / "jobs.sqlite")
        self.addCleanup(reopened.close)
        self.assertEqual(reopened.requeue_running(), 1)
        self.assertEqual(reopened.get(job["job_id"])["status"], "queued")

    def test_finish_and_fail_keep_result_or_error(self):
        a, _ = self.store.create(REQUEST, None)
        b, _ = self.store.create(REQUEST, None)
        self.store.finish(a["job_id"], {"ok": 1})
        self.store.fail(b["job_id"], "download_failed", "Không tải được")
        self.assertEqual((self.store.get(a["job_id"])["status"], self.store.get(a["job_id"])["result"]), ("completed", {"ok": 1}))
        failed = self.store.get(b["job_id"])
        self.assertEqual((failed["status"], failed["error"]), ("failed", {"code": "download_failed", "message": "Không tải được"}))
        self.assertIsNotNone(failed["finished_at"])


class RunnerTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.store = jobs.JobStore(Path(self.folder.name) / "jobs.sqlite")

    def tearDown(self):
        self.store.close()
        self.folder.cleanup()

    def runner(self, process):
        return jobs.JobRunner(self.store, process, workers=1)

    def test_known_errors_become_failed_jobs_with_a_code(self):
        cases = [(classifier.InputError("Màu lạ"), "invalid_input", "Màu lạ"),
                 (classifier.DownloadError("Hết giờ"), "download_failed", "Hết giờ"),
                 (RuntimeError("chi tiết nội bộ /Users/x"), "internal_error", "Lỗi nội bộ của agent")]
        for error, code, message in cases:
            def boom(request, error=error):
                raise error
            job, _ = self.store.create(REQUEST, None)
            self.runner(boom).run_pending()
            self.assertEqual(self.store.get(job["job_id"])["error"], {"code": code, "message": message})

    def test_completed_job_keeps_the_result(self):
        job, _ = self.store.create(REQUEST, None)
        self.runner(lambda request: {"colors": request["colors"]}).run_pending()
        self.assertEqual(self.store.get(job["job_id"])["result"], {"colors": ["BLACK", "SAND"]})

    def test_threads_process_jobs_in_the_background(self):
        runner = self.runner(lambda request: {"done": True})
        runner.start()
        try:
            job, _ = self.store.create(REQUEST, None)
            runner.wake()
            self.assertTrue(runner.wait_idle(timeout=10))
        finally:
            runner.stop()
        self.assertEqual(self.store.get(job["job_id"])["status"], "completed")


class SettingsTest(unittest.TestCase):
    def test_reads_environment_with_defaults(self):
        settings = Settings.from_env({"AGENT_API_KEY": KEY, "AGENT_WORKERS": "3", "OPENAI_MODEL": " gpt-khac "})
        self.assertEqual((settings.api_key, settings.workers, settings.ai_model), (KEY, 3, "gpt-khac"))
        self.assertEqual(Settings.from_env({"OPENAI_MODEL": ""}).ai_model, openai_api.MODEL)

    def test_real_service_sends_the_configured_model_to_openai(self):
        service = classifier.default_service(Settings(api_key=None, ai_model="gpt-khac"))
        self.assertEqual((service.ask.keywords, service.ai_model), ({"model": "gpt-khac"}, "gpt-khac"))
        self.assertIsNone(Settings.from_env({}).api_key)

    def test_server_refuses_to_listen_outside_this_machine_without_a_key(self):
        with self.assertRaises(SystemExit):
            main.check_startup(Settings.from_env({}), host="0.0.0.0", no_auth=False)
        with self.assertRaises(SystemExit):
            main.check_startup(Settings.from_env({}), host="0.0.0.0", no_auth=True)
        main.check_startup(Settings.from_env({}), host="127.0.0.1", no_auth=True)
        main.check_startup(Settings.from_env({"AGENT_API_KEY": KEY}), host="0.0.0.0", no_auth=False)


class JobApiTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        root = Path(self.folder.name)

        def ask(image, prompt, schema):
            return {"label": "can_nhac", "score": 5, "reason_codes": ["chim_vien_manh"], "reasons": ["Viền chìm"]}

        self.service = classifier.ClassificationService(
            scope=SCOPE, references=lambda style: REFERENCES, ask=ask, download=fake_download(root / "designs", []),
            ai_available=lambda: True, out_dir=root / "out", designs_dir=root / "designs", measure=needs_vision,
            mockups=mockup_set(root))
        self.settings = Settings(api_key=KEY, workers=1, data_dir=root)
        self.store = jobs.JobStore(root / "jobs.sqlite")
        self.runner = jobs.JobRunner(self.store, main.processor(self.service), workers=1)
        overrides = {main.get_service: lambda: self.service, main.get_settings: lambda: self.settings,
                     main.get_runner: lambda: self.runner}
        main.app.dependency_overrides.update(overrides)
        self.client = TestClient(main.app)

    def tearDown(self):
        main.app.dependency_overrides.clear()
        self.store.close()
        self.folder.cleanup()

    def submit(self, body=REQUEST, headers=AUTH):
        return self.client.post("/v1/design-classifications", json=body, headers=headers)

    def test_every_v1_route_needs_the_key_but_health_does_not(self):
        self.assertEqual(self.client.get("/health").status_code, 200)
        for headers in ({}, {"Authorization": "Bearer sai"}):
            self.assertEqual(self.submit(headers=headers).status_code, 401)
            self.assertEqual(self.client.get("/v1/design-classifications/x", headers=headers).status_code, 401)
            self.assertEqual(self.client.get("/v1/styles", headers=headers).status_code, 401)

    def test_job_is_queued_then_processed_and_read_back(self):
        accepted = self.submit()
        self.assertEqual(accepted.status_code, 202)
        job_id = accepted.json()["id"]
        self.assertEqual(self.client.get(f"/v1/design-classifications/{job_id}", headers=AUTH).json()["status"], "queued")
        self.runner.run_pending()
        body = self.client.get(f"/v1/design-classifications/{job_id}", headers=AUTH).json()
        self.assertEqual(body["status"], "completed")
        labels = {c["color"]: (c["label"], c["decision_source"]) for c in body["result"]["colors"]}
        self.assertEqual(labels["SAND"], ("can_nhac", "ai_review"))
        self.assertIsNone(body["error"])

    def test_idempotency_key_returns_the_existing_job_or_409(self):
        headers = {**AUTH, "Idempotency-Key": "file-sha-v4.2-p6"}
        first = self.submit(headers=headers)
        again = self.submit(headers=headers)
        self.assertEqual((again.status_code, again.json()["id"]), (200, first.json()["id"]))
        self.assertEqual(self.submit({**REQUEST, "colors": ["WHITE"]}, headers).status_code, 409)

    def test_bad_requests_are_refused_before_queueing(self):
        bad = [{**REQUEST, "design_url": "https://127.0.0.1/a.png"}, {**REQUEST, "callback_url": "https://hook.test/x"},
               {**REQUEST, "use_gpt": True},
               {**REQUEST, "colors": []}]
        for body in bad:
            self.assertIn(self.submit(body).status_code, (400, 422), body)
        self.assertIsNone(self.store.claim_next())

    def test_retry_with_a_freshly_signed_link_gets_the_same_job(self):
        headers = {**AUTH, "Idempotency-Key": "file-1:sha:BLACK,SAND"}
        first = self.submit({**REQUEST, "design_url": "https://r2.example.com/a.png?X-Amz-Signature=lan1"}, headers)
        again = self.submit({**REQUEST, "design_url": "https://r2.example.com/a.png?X-Amz-Signature=lan2"}, headers)
        self.assertEqual((first.status_code, again.status_code), (202, 200))
        self.assertEqual(again.json()["id"], first.json()["id"])

    def test_unknown_job_is_404(self):
        self.assertEqual(self.client.get("/v1/design-classifications/khong-co", headers=AUTH).status_code, 404)

    def test_ai_unavailable_is_refused_at_submit(self):
        self.service = dataclasses.replace(self.service, ai_available=lambda: False)
        main.app.dependency_overrides[main.get_service] = lambda: self.service
        self.assertEqual(self.submit().status_code, 503)

    def test_unknown_fields_are_refused_by_name(self):
        response = self.submit({**REQUEST, "use_gpt": True})
        self.assertEqual(response.status_code, 422)
        self.assertEqual([d["target"] for d in response.json()["error"]["details"]], ["use_gpt"])


if __name__ == "__main__":
    unittest.main()
