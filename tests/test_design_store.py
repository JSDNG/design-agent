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


if __name__ == "__main__":
    unittest.main()
