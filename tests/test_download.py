"""Test tải design: nhận mọi link https ra Internet, chặn địa chỉ nội bộ (cả sau chuyển hướng), kiểm PNG đủ,
lưu theo sha256, không ghi link. Không gọi mạng: phân giải tên miền và tải đều giả."""

import hashlib
import socket
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core import download  # noqa: E402

PNG = download.PNG_MAGIC + b"noi dung" + download.PNG_END
DNS = {"cdn.example.com": "93.184.216.34", "noi-bo.example.com": "10.0.0.5", "metadata.example.com": "169.254.169.254"}


def resolve(host, *args, **kwargs):
    if host not in DNS:
        raise socket.gaierror("không có tên miền")
    return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (DNS[host], 443))]


class LinkTest(unittest.TestCase):
    def test_any_public_https_link_is_accepted(self):
        download.check_url("https://cdn.example.com/a.png?X-Amz-Signature=abc", resolve)
        download.check_url("https://93.184.216.34/a.png", resolve)

    def test_refused_links_say_why_without_the_link(self):
        cases = {"http://cdn.example.com/a.png?sig=bimat": "https",
                 "ftp://cdn.example.com/a.png": "https",
                 "https:///a.png": "tên máy chủ",
                 "https://noi-bo.example.com/a.png?sig=bimat": "mạng nội bộ",
                 "https://metadata.example.com/latest": "mạng nội bộ",
                 "https://127.0.0.1/a.png": "mạng nội bộ",
                 "https://localhost/a.png": "mạng nội bộ",
                 "https://[::1]/a.png": "mạng nội bộ",
                 "https://192.168.1.10/a.png": "mạng nội bộ",
                 "https://khong-co.example.com/a.png?sig=bimat": "tên miền"}
        for url, reason in cases.items():
            with self.assertRaises(download.LinkRefused, msg=url) as caught:
                download.check_url(url, resolve)
            self.assertIn(reason, str(caught.exception), url)
            self.assertNotIn("bimat", str(caught.exception))

    def test_redirect_into_the_internal_network_is_refused(self):
        handler = download.SafeRedirect(resolve)
        with self.assertRaises(download.LinkRefused):
            handler.redirect_request(None, None, 302, "Found", {}, "https://metadata.example.com/latest")


class SaveTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)

    def test_saves_by_sha256_without_keeping_the_link(self):
        path = download.save("https://cdn.example.com/a.png?sig=bimat", self.folder.name, fetch=lambda url: PNG,
                             resolve=resolve)
        self.assertEqual(path.name, hashlib.sha256(PNG).hexdigest() + ".png")
        self.assertEqual(path.read_bytes(), PNG)
        self.assertEqual([p.name for p in Path(self.folder.name).iterdir()], [path.name])

    def test_refused_link_is_never_fetched(self):
        with self.assertRaises(download.LinkRefused):
            download.save("https://10.0.0.1/a.png", self.folder.name, fetch=lambda url: self.fail(), resolve=resolve)

    def test_network_errors_and_cut_files_are_retried_then_reported_without_the_link(self):
        calls = []

        def fetch(url):
            calls.append(url)
            raise download.Retryable("file tải về bị cụt")

        with self.assertRaises(download.DownloadFailed) as caught:
            download.save("https://cdn.example.com/a.png?sig=bimat", self.folder.name, fetch=fetch, resolve=resolve)
        self.assertEqual(len(calls), download.ATTEMPTS)
        self.assertIn("cụt", str(caught.exception))
        self.assertNotIn("bimat", str(caught.exception))

    def test_cut_png_is_retried_but_another_file_type_is_refused_at_once(self):
        bodies = [PNG[:-3], PNG]
        path = download.save("https://cdn.example.com/a.png", self.folder.name, fetch=lambda url: bodies.pop(0),
                             resolve=resolve)
        self.assertEqual(path.read_bytes(), PNG)
        calls = []
        with self.assertRaises(download.LinkRefused):
            download.save("https://cdn.example.com/a.png", self.folder.name,
                          fetch=lambda url: calls.append(url) or b"<html>", resolve=resolve)
        self.assertEqual(len(calls), 1)

    def test_http_errors_like_403_or_404_are_not_retried(self):
        calls = []

        def fetch(url):
            calls.append(url)
            raise download.DownloadFailed("máy chủ trả 403")

        with self.assertRaises(download.DownloadFailed):
            download.save("https://cdn.example.com/a.png", self.folder.name, fetch=fetch, resolve=resolve)
        self.assertEqual(len(calls), 1)

    def test_http_status_errors_become_a_short_reason(self):
        self.assertEqual(download.reason(urllib.error.HTTPError("u", 403, "Forbidden", {}, None)), "máy chủ trả 403")
        self.assertEqual(download.reason(TimeoutError()), "hết giờ chờ máy chủ")

    def test_png_must_be_complete(self):
        self.assertTrue(download.is_complete_png(PNG))
        self.assertFalse(download.is_complete_png(PNG[:-3]))
        self.assertFalse(download.is_complete_png(b"GIF89a"))


if __name__ == "__main__":
    unittest.main()
