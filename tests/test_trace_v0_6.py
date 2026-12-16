"""Test bộ test kế tiếp trace-v0.6 (training/backtracking/trace_v0_6.py)."""

import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from training.backtracking import new_trace, trace_v0_6  # noqa: E402


def row(shirt, front, back="NULL"):
    return {"shirt_type": shirt, "design_front": front, "design_back": back}


class PickUrlsTest(unittest.TestCase):
    def test_takes_front_designs_of_gildan_styles_not_downloaded_yet(self):
        rows = [row("Sweatshirt", "https://zipimgs.com/a.png"), row("Hoodie", "https://zipimgs.com/b.png"),
                row("Comfort Colors Tee", "https://zipimgs.com/c.png"), row("T-Shirt", "NULL", "https://zipimgs.com/d.png"),
                row("Youth", "https://zipimgs.com/e.png"), row("Sweatshirt", "https://zipimgs.com/a.png")]
        picked = trace_v0_6.pick_urls(rows, known={"https://zipimgs.com/e.png"}, count=10)
        self.assertEqual(sorted(picked), ["https://zipimgs.com/a.png", "https://zipimgs.com/b.png"])

    def test_order_is_fixed_and_count_is_respected(self):
        rows = [row("Hoodie", f"https://zipimgs.com/{n}.png") for n in range(50)]
        first = trace_v0_6.pick_urls(rows, set(), 7)
        self.assertEqual(len(first), 7)
        self.assertEqual(first, trace_v0_6.pick_urls(rows[::-1], set(), 7))


class DownloadTest(unittest.TestCase):
    def test_each_design_is_recorded_as_soon_as_it_is_fetched(self):
        """Dừng giữa chừng vẫn giữ nguồn của các design đã tải, để lần sau không tải lại."""
        from unittest import mock

        recorded = []

        def fetch(url):
            if url.endswith("c.png"):
                raise KeyboardInterrupt
            return f"sha-{url[-5]}", url, None

        urls = ["https://zipimgs.com/a.png", "https://zipimgs.com/b.png", "https://zipimgs.com/c.png"]
        with mock.patch.object(trace_v0_6, "_fetch", fetch), \
                mock.patch.object(trace_v0_6.design_store, "load_sources", return_value={}), \
                mock.patch.object(trace_v0_6.design_store, "record", lambda sha, url: recorded.append((sha, url))):
            with self.assertRaises(KeyboardInterrupt):
                trace_v0_6.download(workers=1, urls=urls)
        self.assertEqual(recorded, [("sha-a", urls[0]), ("sha-b", urls[1])])


class GroupTest(unittest.TestCase):
    def test_very_close_prints_get_their_own_group(self):
        self.assertEqual(new_trace.group_of(0.85, trace_v0_6.GROUPS), "rat_nguy")
        self.assertEqual(new_trace.group_of(0.6, trace_v0_6.GROUPS), "nguy")
        self.assertEqual(new_trace.group_of(0.3, trace_v0_6.GROUPS), "giua")
        self.assertEqual(new_trace.group_of(0.01, trace_v0_6.GROUPS), "ro")

    def test_quota_is_about_150_pairs(self):
        self.assertEqual(sum(trace_v0_6.QUOTA.values()), 150)


class SelectTest(unittest.TestCase):
    def test_pair_ids_carry_the_set_prefix(self):
        candidates = [{"design_id": f"d{n}", "color_hex": f"#00000{n}", "color_name": "X", "product_style": "G18000",
                       "local_path": f"data/designs/d{n}.png", "close": 0.9} for n in range(3)]
        picked = new_trace.select(candidates, {"rat_nguy": 2}, 3, groups=trace_v0_6.GROUPS, prefix="t6")
        self.assertEqual([p["pair_id"] for p in picked], ["t6-001", "t6-002"])
        self.assertNotIn("close", picked[0])


if __name__ == "__main__":
    unittest.main()
