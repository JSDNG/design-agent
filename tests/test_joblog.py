"""Test nhật ký theo id lượt phân loại: mỗi lượt một file, ghi lúc nhận, bắt đầu, kết quả hay lỗi,
và mọi dòng log phát ra trong lúc xử lý lượt đó (vd. câu lỗi OpenAI). Không gọi mạng."""

import logging
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core import classifier, jobs  # noqa: E402
from app.core.joblog import JobLog, JobLogHandler  # noqa: E402

REQUEST = {"design_sha256": "abc", "style_code": "G5000", "colors": ["BLACK"], "ai_review": True}


class JobLogTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        self.journal = JobLog(root / "logs")
        self.store = jobs.JobStore(root / "jobs.sqlite")
        self.addCleanup(self.store.close)
        self.handler = JobLogHandler(self.journal)
        logging.getLogger().addHandler(self.handler)
        self.addCleanup(logging.getLogger().removeHandler, self.handler)

    def run_job(self, process):
        job, _ = self.store.create(REQUEST, None)
        jobs.JobRunner(self.store, process, workers=1, journal=self.journal).run_pending()
        return job["job_id"]

    def events(self, job_id):
        return [line["event"] for line in self.journal.read(job_id)]

    def test_completed_job_logs_start_and_full_result(self):
        job_id = self.run_job(lambda request: {"colors": [{"color": "BLACK", "status": "error", "note": "429"}]})
        lines = self.journal.read(job_id)
        self.assertEqual(self.events(job_id), ["started", "completed"])
        self.assertEqual(lines[1]["result"]["colors"][0]["note"], "429")
        self.assertIn("duration_s", lines[1])
        self.assertTrue(all("at" in line for line in lines))

    def test_messages_logged_while_processing_go_to_that_job_only(self):
        def process(request):
            logging.getLogger("agent.thu").warning("OpenAI lỗi: You have no credits remaining")
            return {}

        job_id = self.run_job(process)
        logged = [line for line in self.journal.read(job_id) if line["event"] == "log"]
        self.assertEqual((logged[0]["level"], logged[0]["message"]), ("WARNING", "OpenAI lỗi: You have no credits remaining"))
        logging.getLogger("agent.thu").warning("ngoài lượt phân loại")
        self.assertEqual(len(list(self.journal.folder.iterdir())), 1)
        self.assertNotIn("ngoài", self.journal.path(job_id).read_text(encoding="utf-8"))

    def test_internal_error_keeps_the_traceback_in_the_log_but_not_in_the_api(self):
        def process(request):
            raise RuntimeError("chi tiết nội bộ")

        job_id = self.run_job(process)
        failed = self.journal.read(job_id)[-1]
        self.assertEqual((failed["event"], failed["code"]), ("failed", "internal_error"))
        text = self.journal.path(job_id).read_text(encoding="utf-8")
        self.assertIn("RuntimeError: chi tiết nội bộ", text)
        self.assertEqual(self.store.get(job_id)["error"]["message"], jobs.INTERNAL_MESSAGE)

    def test_known_error_logs_code_and_message(self):
        def process(request):
            raise classifier.DownloadError("File design không còn trên máy agent")

        failed = self.journal.read(self.run_job(process))[-1]
        self.assertEqual((failed["code"], failed["message"]), ("download_failed", "File design không còn trên máy agent"))

    def test_unknown_id_has_no_log_and_ids_cannot_escape_the_folder(self):
        self.assertEqual(self.journal.read("khong-co"), [])
        with self.assertRaises(ValueError):
            self.journal.path("../queue")


if __name__ == "__main__":
    unittest.main()
