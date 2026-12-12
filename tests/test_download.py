"""Test tải design: chỉ https tới máy chủ cho phép, kiểm PNG đủ, lưu theo sha256, không ghi link. Không gọi mạng."""

import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core import download  # noqa: E402

PNG = download.PNG_MAGIC + b"noi dung" + download.PNG_END
HOSTS = frozenset({"bucket.r2.test"})


class DownloadTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)

    def test_only_https_on_listed_hosts(self):
        self.assertTrue(download.allowed("https://bucket.r2.test/a.png?sig=1", HOSTS))
        self.assertTrue(download.allowed("https://BUCKET.r2.test/a.png", HOSTS))
        self.assertFalse(download.allowed("http://bucket.r2.test/a.png", HOSTS))
        self.assertFalse(download.allowed("https://evil.test/a.png", HOSTS))
        self.assertTrue(download.allowed("https://zipimgs.com/a.png", download.DEFAULT_HOSTS))

    def test_saves_by_sha256_without_keeping_the_link(self):
        path = download.save("https://bucket.r2.test/a.png?sig=bi-mat", self.folder.name, HOSTS,
                             fetch=lambda url, hosts: (PNG, None))
        self.assertEqual(path.name, hashlib.sha256(PNG).hexdigest() + ".png")
        self.assertEqual(path.read_bytes(), PNG)
        self.assertEqual([p.name for p in Path(self.folder.name).iterdir()], [path.name])

    def test_retries_then_reports_without_the_link(self):
        calls = []

        def fetch(url, hosts):
            calls.append(url)
            return None, "incomplete_or_not_png"

        with self.assertRaises(ValueError) as caught:
            download.save("https://bucket.r2.test/a.png?sig=bi-mat", self.folder.name, HOSTS, fetch=fetch)
        self.assertEqual(len(calls), download.ATTEMPTS)
        self.assertNotIn("bi-mat", str(caught.exception))

    def test_refuses_unlisted_hosts_before_fetching(self):
        with self.assertRaises(ValueError):
            download.save("https://evil.test/a.png", self.folder.name, HOSTS, fetch=lambda url, hosts: self.fail())

    def test_png_must_be_complete(self):
        self.assertTrue(download.is_complete_png(PNG))
        self.assertFalse(download.is_complete_png(PNG[:-3]))
        self.assertFalse(download.is_complete_png(b"GIF89a"))


if __name__ == "__main__":
    unittest.main()
