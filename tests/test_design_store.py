"""Test tải lại file design khi cần. Không gọi mạng."""

import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "training/datasets")]

from training.datasets import design_store  # noqa: E402

BODY = b"png-bytes"
SHA = hashlib.sha256(BODY).hexdigest()


class EnsureTest(unittest.TestCase):
    def run_ensure(self, body, sources=None):
        with tempfile.TemporaryDirectory() as folder:
            table = Path(folder) / "sources.csv"
            for sha, url in (sources or {SHA: "https://x.test/a.png"}).items():
                design_store.record(sha, url, table)
            path = Path(folder) / f"{SHA}.png"
            design_store.ensure(path, table, fetch=lambda url: (body, None))
            return path.read_bytes()

    def test_downloads_missing_file_from_recorded_source(self):
        self.assertEqual(self.run_ensure(BODY), BODY)

    def test_changed_content_is_rejected(self):
        with self.assertRaises(ValueError):
            self.run_ensure(b"other")

    def test_unknown_file_is_rejected(self):
        with self.assertRaises(ValueError):
            self.run_ensure(BODY, sources={"0" * 64: "https://x.test/b.png"})


GOOD_URL = "https://zipimgs.com/designs/a.png"


class FromUrlTest(unittest.TestCase):
    def download(self, url, replies):
        calls = []

        def fetch(link):
            calls.append(link)
            return replies[min(len(calls), len(replies)) - 1]

        with tempfile.TemporaryDirectory() as folder:
            table = Path(folder) / "sources.csv"
            try:
                path = design_store.from_url(url, Path(folder) / "designs", table, fetch=fetch)
            except ValueError as error:
                return None, str(error), calls, None
            return path.read_bytes(), path.name, calls, design_store.load_sources(table)

    def test_saves_file_by_sha_and_remembers_the_source(self):
        body, name, _, sources = self.download(GOOD_URL, [(BODY, None)])
        self.assertEqual((body, name, sources), (BODY, f"{SHA}.png", {SHA: GOOD_URL}))

    def test_retries_a_broken_download(self):
        body, _, calls, _ = self.download(GOOD_URL, [(None, "incomplete_or_not_png"), (BODY, None)])
        self.assertEqual((body, len(calls)), (BODY, 2))

    def test_refuses_other_hosts_and_plain_http_without_fetching(self):
        for url in ("https://example.com/a.png", "http://zipimgs.com/a.png", "file:///etc/passwd"):
            body, error, calls, _ = self.download(url, [(BODY, None)])
            self.assertIsNone(body)
            self.assertEqual(calls, [])
            self.assertNotIn(url, error)

    def test_error_message_never_contains_the_url(self):
        _, error, calls, _ = self.download(GOOD_URL, [(None, "HTTPError")])
        self.assertEqual(len(calls), design_store.ATTEMPTS)
        self.assertIn("HTTPError", error)
        self.assertNotIn("zipimgs", error)


if __name__ == "__main__":
    unittest.main()
