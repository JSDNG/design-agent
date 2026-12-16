"""Test bộ test Comfort Colors trace-c1717-v0.1 (training/backtracking/trace_c1717.py)."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from training.backtracking import trace_c1717  # noqa: E402

CLOSE = {"rat_nguy": 0.9, "nguy_cao": 0.7, "nguy_vua": 0.55, "giua": 0.3, "ro": 0.01}


def colors(count):
    """count màu giả, hex tăng dần độ sáng (màu 00 tối nhất)."""
    return {f"C{n:02d}": "#{0:02x}{0:02x}{0:02x}".format(20 + n * 4) for n in range(count)}


def candidate(design, color, group, palette):
    return {"design_id": design[:16], "local_path": f"data/designs/{design}.png", "product_style": "C1717",
            "color_name": color, "color_hex": palette[color], "close": CLOSE[group]}


def full_pool(palette, per_cell=3, groups=tuple(CLOSE)):
    """Mỗi (màu, nhóm) per_cell ứng viên, mỗi ứng viên một design riêng."""
    return [candidate(f"{color}-{group}-{n}".ljust(64, "0"), color, group, palette)
            for color in palette for group in groups for n in range(per_cell)]


class CellsTest(unittest.TestCase):
    def setUp(self):
        self.palette = colors(56)
        self.bestsellers = set(list(self.palette)[:14])
        self.cells = trace_c1717.main_cells(self.palette, self.bestsellers)

    def test_182_pairs_split_as_decided(self):
        per_group = {}
        for (_, group), need in self.cells.items():
            per_group[group] = per_group.get(group, 0) + need
        self.assertEqual(per_group, {"rat_nguy": 56, "nguy_cao": 56, "nguy_vua": 28, "giua": 28, "ro": 14})
        self.assertEqual(sum(self.cells.values()), 182)

    def test_every_color_gets_three_pairs_and_bestsellers_one_more(self):
        per_color = {}
        for (color, _), need in self.cells.items():
            per_color[color] = per_color.get(color, 0) + need
        self.assertEqual({c: n for c, n in per_color.items() if c not in self.bestsellers},
                         {c: 3 for c in self.palette if c not in self.bestsellers})
        self.assertEqual({c: per_color[c] for c in self.bestsellers}, {c: 4 for c in self.bestsellers})

    def test_middle_groups_alternate_by_lightness(self):
        order = sorted(self.palette, key=lambda c: trace_c1717.lightness(self.palette[c]))
        self.assertIn((order[0], "nguy_vua"), self.cells)
        self.assertIn((order[1], "giua"), self.cells)
        self.assertIn((order[2], "nguy_vua"), self.cells)
        self.assertNotIn((order[0], "giua"), self.cells)

    def test_reserve_is_bestsellers_on_the_two_closest_groups(self):
        reserve = trace_c1717.reserve_cells(self.bestsellers)
        self.assertEqual(sum(reserve.values()), 28)
        self.assertEqual({g for _, g in reserve}, {"rat_nguy", "nguy_cao"})


class SelectTest(unittest.TestCase):
    def setUp(self):
        self.palette = colors(56)
        self.bestsellers = set(list(self.palette)[:14])
        self.cells = trace_c1717.main_cells(self.palette, self.bestsellers)

    def test_full_pool_fills_every_cell_once_with_distinct_designs(self):
        pairs, manifest = trace_c1717.select_cells(full_pool(self.palette), self.cells, "cc")
        self.assertEqual(len(pairs), 182)
        self.assertEqual({p["color_name"] for p in pairs}, set(self.palette))
        self.assertEqual(len({p["design_id"] for p in pairs}), 182)
        self.assertEqual(manifest["fallbacks"], [])
        self.assertEqual(manifest["missing"], [])
        got = {}
        for p in pairs:
            key = (p["color_name"], manifest["groups"][p["pair_id"]])
            got[key] = got.get(key, 0) + 1
        self.assertEqual(got, self.cells)

    def test_result_is_fixed_whatever_the_candidate_order(self):
        pool = full_pool(self.palette)
        first = trace_c1717.select_cells(pool, self.cells, "cc")
        self.assertEqual(first, trace_c1717.select_cells(pool[::-1], self.cells, "cc"))

    def test_pair_ids_follow_the_prefix(self):
        pairs, _ = trace_c1717.select_cells(full_pool(self.palette), self.cells, "cc")
        self.assertEqual(pairs[0]["pair_id"], "cc-001")
        self.assertEqual(pairs[-1]["pair_id"], "cc-182")

    def test_pairs_carry_no_measure_or_group(self):
        pairs, _ = trace_c1717.select_cells(full_pool(self.palette), self.cells, "cc")
        self.assertEqual(set(pairs[0]), {"design_id", "local_path", "product_style", "color_name", "color_hex", "pair_id"})

    def test_rarest_cell_is_served_first(self):
        # một design hợp cả hai ô; ô hiếm (A rat_nguy) chỉ có design này nên phải được nó, ô kia lấy design khác
        palette = {"A": "#101010", "B": "#202020"}
        shared = "s".ljust(64, "0")
        pool = [candidate(shared, "A", "rat_nguy", palette), candidate(shared, "B", "rat_nguy", palette),
                candidate("b1".ljust(64, "0"), "B", "rat_nguy", palette),
                candidate("b2".ljust(64, "0"), "B", "rat_nguy", palette)]
        pairs, manifest = trace_c1717.select_cells(pool, {("A", "rat_nguy"): 1, ("B", "rat_nguy"): 1}, "cc")
        by_color = {p["color_name"]: p["design_id"] for p in pairs}
        self.assertEqual(by_color["A"], shared[:16])
        self.assertNotEqual(by_color["B"], shared[:16])
        self.assertEqual(manifest["missing"], [])

    def test_empty_cell_falls_back_to_the_next_lower_group_of_the_same_color(self):
        palette = {"A": "#101010"}
        pool = [candidate("a1".ljust(64, "0"), "A", "nguy_cao", palette),
                candidate("a2".ljust(64, "0"), "A", "nguy_cao", palette)]
        pairs, manifest = trace_c1717.select_cells(pool, {("A", "rat_nguy"): 1, ("A", "nguy_cao"): 1}, "cc")
        self.assertEqual(len(pairs), 2)
        self.assertEqual(sorted(manifest["groups"].values()), ["nguy_cao", "nguy_cao"])
        self.assertEqual(manifest["fallbacks"], [{"color": "A", "from": "rat_nguy", "to": "nguy_cao"}])

    def test_color_without_any_candidate_is_reported_not_dropped_silently(self):
        palette = {"A": "#101010"}
        pairs, manifest = trace_c1717.select_cells([], {("A", "ro"): 1}, "cc")
        self.assertEqual(pairs, [])
        self.assertEqual(manifest["missing"], [{"color": "A", "group": "ro"}])

    def test_reserve_never_reuses_a_main_design(self):
        pool = full_pool(self.palette)
        main, _ = trace_c1717.select_cells(pool, self.cells, "cc")
        used = {p["design_id"] for p in main}
        reserve, _ = trace_c1717.select_cells(pool, trace_c1717.reserve_cells(self.bestsellers), "ccb", used)
        self.assertEqual(len(reserve), 28)
        self.assertFalse(used & {p["design_id"] for p in reserve})
        self.assertEqual(reserve[0]["pair_id"], "ccb-001")


class NearDuplicateTest(unittest.TestCase):
    def test_keeps_the_first_of_designs_whose_pictures_almost_match(self):
        hashes = {"a": 0b1111_0000, "b": 0b1111_0001, "c": 0b0000_1111}
        self.assertEqual(trace_c1717.drop_near_duplicates(["a", "b", "c"], hashes, max_bits=2), ["a", "c"])

    def test_a_design_without_a_hash_is_kept(self):
        self.assertEqual(trace_c1717.drop_near_duplicates(["a", "b"], {"a": 1}, max_bits=2), ["a", "b"])


class PickUrlsTest(unittest.TestCase):
    def test_takes_comfort_colors_front_designs_not_known(self):
        rows = [{"shirt_type": "Comfort Colors Tee", "design_front": "https://zipimgs.com/a.png"},
                {"shirt_type": "Comfort Colors Tee", "design_front": "https://zipimgs.com/b.png"},
                {"shirt_type": "Hoodie", "design_front": "https://zipimgs.com/c.png"},
                {"shirt_type": "Comfort Colors Tee", "design_front": "NULL"}]
        picked = trace_c1717.pick_urls(rows, known={"https://zipimgs.com/b.png"}, count=10)
        self.assertEqual(picked, ["https://zipimgs.com/a.png"])


class FinalLabelTest(unittest.TestCase):
    def test_agreed_pairs_keep_their_label_and_the_third_rater_settles_the_rest(self):
        first = {"cc-001": "hop", "cc-002": "khong_hop", "cc-003": "hop"}
        second = {"cc-001": "hop", "cc-002": "can_nhac", "cc-003": "khong_hop"}
        final, missing = trace_c1717.final_labels(["cc-001", "cc-002", "cc-003"], first, second,
                                                  {"cc-002": "khong_hop"})
        self.assertEqual(final, {"cc-001": "hop", "cc-002": "khong_hop"})
        self.assertEqual(missing, ["cc-003"])


class ReserveGateTest(unittest.TestCase):
    def write(self, folder, name, rows):
        (folder / name).write_text("pair_id,verdict,note\n" + "".join(f"{k},{v},\n" for k, v in rows.items()),
                                   encoding="utf-8")

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.folder = Path(self.temp.name)
        ids = [f"cc-{n:03d}" for n in range(1, 61)]
        (self.folder / "pairs.jsonl").write_text("".join(json.dumps({"pair_id": i}) + "\n" for i in ids),
                                                 encoding="utf-8")
        self.ids = ids

    def tearDown(self):
        self.temp.cleanup()

    def test_refuses_while_a_pair_has_no_final_label(self):
        self.write(self.folder, "nguoi-1.csv", {i: "hop" for i in self.ids})
        self.write(self.folder, "nguoi-2.csv", {i: "hop" for i in self.ids[:-1]})
        with self.assertRaises(SystemExit):
            trace_c1717.reserve_needed(self.folder)

    def test_needed_only_below_50_not_suitable(self):
        labels = {i: ("khong_hop" if n < 49 else "hop") for n, i in enumerate(self.ids)}
        self.write(self.folder, "nguoi-1.csv", labels)
        self.write(self.folder, "nguoi-2.csv", labels)
        self.assertEqual(trace_c1717.reserve_needed(self.folder), (True, 49))
        labels = {i: ("khong_hop" if n < 50 else "hop") for n, i in enumerate(self.ids)}
        self.write(self.folder, "nguoi-1.csv", labels)
        self.write(self.folder, "nguoi-2.csv", labels)
        self.assertEqual(trace_c1717.reserve_needed(self.folder), (False, 50))


if __name__ == "__main__":
    unittest.main()
