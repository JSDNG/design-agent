"""Test trang chấm lại nhãn bộ test trace-v0.3 (training/backtracking/relabel_trace.py)."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from training.backtracking import relabel_trace  # noqa: E402


def write_cases(folder, case_ids):
    rows = [{"case_id": case_id, "design_id": f"{n:016d}", "local_path": f"data/designs/{n:064d}.png",
             "product_style": "G5000B", "product_name": "Youth", "color_name": "RED", "color_hex": "#d50032"}
            for n, case_id in enumerate(case_ids)]
    (folder / "cases.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


class CasesTest(unittest.TestCase):
    def test_reads_cases_without_labels_and_drops_cases_moved_to_the_rule_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            write_cases(folder, ["trace-v0-003", "trace-v0-024", "trace-v0-050", "trace-v0-101"])
            found = relabel_trace.cases(folder)  # không có labels.jsonl: phải chạy được
        self.assertEqual([c["case_id"] for c in found], ["trace-v0-003", "trace-v0-101"])
        self.assertEqual(found[0], {"case_id": "trace-v0-003", "design": f"{0:064d}", "product_style": "Youth",
                                    "color_name": "RED", "hex": "#d50032"})
        self.assertNotIn("label", found[1])

    def test_case_without_product_name_takes_the_name_of_its_style_code(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            write_cases(folder, ["trace-v0-003", "kc-001"])
            rows = [json.loads(line) for line in (folder / "cases.jsonl").read_text().splitlines()]
            del rows[1]["product_name"]
            rows.append(rows[1] | {"case_id": "kc-002", "product_style": "G18000"})
            (folder / "cases.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
            found = relabel_trace.cases(folder)
        self.assertEqual([c["product_style"] for c in found], ["Youth", "Youth", "G18000"])


class PageTest(unittest.TestCase):
    def test_refuses_to_rebuild_an_existing_page(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "pairs.jsonl").write_text("", encoding="utf-8")
            with self.assertRaises(SystemExit):
                relabel_trace.page(out=folder, trace=folder)


class RelabelTest(unittest.TestCase):
    CASES = [{"case_id": c} for c in ("trace-v0-003", "trace-v0-024", "trace-v0-101", "kc-001")]
    LABELS = [{"case_id": "trace-v0-003", "label": "hop", "label_source": "hand_rated"},
              {"case_id": "trace-v0-024", "label": "khong_hop", "label_source": "hand_rated"},
              {"case_id": "trace-v0-101", "label": "hop", "label_source": "fulfilled_orders_ge_3"},
              {"case_id": "kc-001", "label": "can_nhac", "label_source": "kiem_chung_v0.2"}]
    PAIRS = [{"pair_id": "tr-001", "case_id": "kc-001"}, {"pair_id": "tr-002", "case_id": "trace-v0-003"},
             {"pair_id": "tr-003", "case_id": "trace-v0-101"}]

    def test_human_label_is_final_and_old_label_is_kept(self):
        human = {"tr-001": "khong_hop", "tr-002": "hop", "tr-003": "khong_hop"}
        fable = {"tr-001": "can_nhac", "tr-002": "hop", "tr-003": "khong_hop"}
        cases, labels, disputed = relabel_trace.relabel(self.CASES, self.LABELS, self.PAIRS, human, fable)
        # Thứ tự ca như bộ cũ; ca chuyển sang dữ liệu tìm luật (024) không còn.
        self.assertEqual([c["case_id"] for c in cases], ["trace-v0-003", "trace-v0-101", "kc-001"])
        self.assertEqual(labels, [
            {"case_id": "trace-v0-003", "label": "hop", "label_source": relabel_trace.SOURCE, "label_before": "hop"},
            {"case_id": "trace-v0-101", "label": "khong_hop", "label_source": relabel_trace.SOURCE,
             "label_before": "hop"},
            {"case_id": "kc-001", "label": "khong_hop", "label_source": relabel_trace.SOURCE,
             "label_before": "can_nhac"}])
        self.assertEqual(disputed, [{"pair_id": "tr-001", "case_id": "kc-001", "human": "khong_hop",
                                     "fable": "can_nhac"}])

    def test_refuses_when_the_human_has_not_rated_every_pair(self):
        with self.assertRaisesRegex(ValueError, "tr-003"):
            relabel_trace.relabel(self.CASES, self.LABELS, self.PAIRS, {"tr-001": "hop", "tr-002": "hop"},
                                  {"tr-001": "hop", "tr-002": "hop", "tr-003": "hop"})

    def test_refuses_when_pairs_do_not_cover_the_test_set(self):
        with self.assertRaisesRegex(ValueError, "trace-v0-101"):
            relabel_trace.relabel(self.CASES, self.LABELS, self.PAIRS[:2], {"tr-001": "hop", "tr-002": "hop"}, {})


class MergeTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.trace, self.folder, self.target = root / "old", root / "page", root / "new"
        self.trace.mkdir()
        self.folder.mkdir()
        write_cases(self.trace, ["trace-v0-003", "trace-v0-024", "kc-001"])
        labels = [{"case_id": "trace-v0-003", "label": "hop", "label_source": "hand_rated"},
                  {"case_id": "trace-v0-024", "label": "khong_hop", "label_source": "hand_rated"},
                  {"case_id": "kc-001", "label": "hop", "label_source": "kiem_chung_v0.2"}]
        (self.trace / "labels.jsonl").write_text("".join(json.dumps(r) + "\n" for r in labels), encoding="utf-8")
        (self.trace / "manifest.json").write_text(json.dumps({"version": "trace-v0.3"}), encoding="utf-8")
        pairs = [{"pair_id": "tr-001", "case_id": "kc-001"}, {"pair_id": "tr-002", "case_id": "trace-v0-003"}]
        (self.folder / "pairs.jsonl").write_text("".join(json.dumps(r) + "\n" for r in pairs), encoding="utf-8")
        (self.folder / "answers.csv").write_text('pair_id,verdict,note\ntr-001,khong_hop,""\ntr-002,hop,""\n',
                                                 encoding="utf-8")
        (self.folder / "answers-fable.csv").write_text("pair_id,verdict,note\ntr-001,can_nhac,x\ntr-002,hop,y\n",
                                                       encoding="utf-8")

    def test_writes_a_new_test_set_and_leaves_the_old_one_untouched(self):
        before = {p.name: p.read_bytes() for p in self.trace.iterdir()}
        relabel_trace.merge(folder=self.folder, trace=self.trace, target=self.target)
        self.assertEqual({p.name: p.read_bytes() for p in self.trace.iterdir()}, before)
        manifest = json.loads((self.target / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual((manifest["version"], manifest["previous"], manifest["cases"]),
                         (relabel_trace.VERSION, "trace-v0.3", 2))
        self.assertEqual(manifest["labels"], {"hop": 1, "khong_hop": 1})
        self.assertIsNone(manifest["frozen"])
        self.assertEqual(manifest["dropped"], ["trace-v0-024"])
        self.assertEqual(manifest["relabel"]["agreed"], 1)
        self.assertEqual(manifest["relabel"]["changed"], 1)
        self.assertEqual([d["pair_id"] for d in manifest["relabel"]["disputed"]], ["tr-001"])
        labels = [json.loads(line) for line in (self.target / "labels.jsonl").read_text().splitlines()]
        self.assertEqual([(r["case_id"], r["label"]) for r in labels],
                         [("trace-v0-003", "hop"), ("kc-001", "khong_hop")])
        cases = (self.target / "cases.jsonl").read_text(encoding="utf-8").splitlines()
        self.assertEqual(cases, [line for line in (self.trace / "cases.jsonl").read_text().splitlines()
                                 if "trace-v0-024" not in line])
        import hashlib
        self.assertEqual(manifest["sha256"]["labels.jsonl"],
                         hashlib.sha256((self.target / "labels.jsonl").read_bytes()).hexdigest())

    def test_refuses_to_overwrite_an_existing_test_set(self):
        relabel_trace.merge(folder=self.folder, trace=self.trace, target=self.target)
        with self.assertRaises(SystemExit):
            relabel_trace.merge(folder=self.folder, trace=self.trace, target=self.target)


if __name__ == "__main__":
    unittest.main()
