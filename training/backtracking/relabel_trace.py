"""Chấm lại nhãn bộ test trace-v0.3 theo định nghĩa nhãn mới (chốt 11/12/2026), trước khi chạy luật v4.2 trên bộ test.

Chạy từ gốc repo:
    python -m training.backtracking.relabel_trace page   # dựng trang chấm data/evaluation/cham_lai_trace_v0.3/
    python -m training.backtracking.relabel_trace merge  # sau khi có answers.csv và answers-fable.csv: ghi trace-v0.4

Chỉ đọc cases.jsonl, không đọc labels.jsonl: trang không hiện nhãn cũ hay số đo. Bỏ hai ca đã chuyển sang dữ liệu tìm
luật (rule_v4_2.MOVED), còn 107 ca. Người và một phiên Fable mới chấm độc lập vào answers.csv và answers-fable.csv
trong thư mục trang; thứ tự cặp trộn cố định. Cách dựng trang và ảnh như relabel_tone.

merge ghi bộ test mới trace-v0.4 (data/evaluation/trace_v0.4/), không sửa trace-v0.3: nhãn người chấm là nhãn cuối của
mọi ca (người chốt 11/12/2026), nhãn cũ giữ ở label_before; cặp người và Fable chấm lệch ghi trong manifest. Bản mới
chưa khoá (frozen: null) và chỉ tạo một lần.
"""

import argparse
import collections
import hashlib
import json
from pathlib import Path

from training.backtracking import analyze_ratings, rating_pairs, relabel_tone
from training.backtracking.rule_v4_2 import MOVED

ROOT = Path(__file__).resolve().parents[2]
TRACE = ROOT / "data/evaluation/trace_v0.3"
FOLDER = ROOT / "data/evaluation/cham_lai_trace_v0.3"
TARGET = ROOT / "data/evaluation/trace_v0.4"
PREFIX, BATCH = "tr", "cham_lai_trace_v0_3"
VERSION, SOURCE = "trace-v0.4", "cham_lai_trace_v0.3"


def cases(trace=TRACE):
    """Ca của bộ test (không nhãn) theo dạng build_page cần. Kiểu áo hiện tên thường gọi (Youth, Hoodie…): ca thêm ở
    bước kiểm chứng không ghi product_name thì lấy tên của ca khác cùng mã kiểu áo, không có thì hiện mã."""
    rows = [json.loads(line) for line in (trace / "cases.jsonl").read_text(encoding="utf-8").splitlines()]
    names = {r["product_style"]: r["product_name"] for r in rows if r.get("product_name")}
    return [{"case_id": r["case_id"], "design": Path(r["local_path"]).stem,
             "product_style": names.get(r["product_style"], r["product_style"]), "color_name": r["color_name"],
             "hex": r["color_hex"]}
            for r in rows if r["case_id"] not in MOVED]


def page(out=FOLDER, trace=TRACE):
    if (out / "pairs.jsonl").exists():
        raise SystemExit(f"Đã có {out}; không tạo lại để câu trả lời không lệch cặp.")
    out.mkdir(parents=True, exist_ok=True)
    pairs = relabel_tone.build_page(out, cases(trace), PREFIX, BATCH)
    print(f"cặp {len(pairs)} → {out / 'index.html'}")


def relabel(cases, labels, pairs, human, fable):
    """(ca, nhãn, cặp lệch) của bộ test mới. Giữ thứ tự ca, bỏ ca MOVED; nhãn người là nhãn cuối, nhãn cũ ở
    label_before. Thiếu cặp cho một ca hoặc người chưa chấm đủ thì báo lỗi, không ghi bộ test thiếu nhãn."""
    kept = [c for c in cases if c["case_id"] not in MOVED]
    pair_of = {p["case_id"]: p["pair_id"] for p in pairs}
    uncovered = [c["case_id"] for c in kept if c["case_id"] not in pair_of]
    if uncovered:
        raise ValueError(f"ca không có trong trang chấm: {', '.join(uncovered)}")
    unrated = [pair_of[c["case_id"]] for c in kept if pair_of[c["case_id"]] not in human]
    if unrated:
        raise ValueError(f"người chưa chấm: {', '.join(unrated)}")
    before = {row["case_id"]: row["label"] for row in labels}
    new_labels = [{"case_id": c["case_id"], "label": human[pair_of[c["case_id"]]], "label_source": SOURCE,
                   "label_before": before[c["case_id"]]} for c in kept]
    kept_ids = {c["case_id"] for c in kept}
    disputed = [{"pair_id": p["pair_id"], "case_id": p["case_id"], "human": human[p["pair_id"]],
                 "fable": fable.get(p["pair_id"])}
                for p in pairs if p["case_id"] in kept_ids and human[p["pair_id"]] != fable.get(p["pair_id"])]
    return kept, new_labels, disputed


def _read_jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def _write_jsonl(path, rows):
    text = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
    path.write_text(text, encoding="utf-8")
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _answers(path):
    return analyze_ratings.parse_answers(path.read_text(encoding="utf-8"))


def merge(folder=FOLDER, trace=TRACE, target=TARGET):
    if (target / "manifest.json").exists():
        raise SystemExit(f"{target} đã có; bộ trace chỉ tạo một lần")
    old_cases, old_labels = _read_jsonl(trace / "cases.jsonl"), _read_jsonl(trace / "labels.jsonl")
    previous = json.loads((trace / "manifest.json").read_text(encoding="utf-8"))["version"]
    try:
        cases, labels, disputed = relabel(old_cases, old_labels, rating_pairs.load_pairs(folder),
                                          _answers(folder / "answers.csv"), _answers(folder / "answers-fable.csv"))
    except ValueError as error:
        raise SystemExit(str(error)) from error
    changed = sum(row["label"] != row["label_before"] for row in labels)
    target.mkdir(parents=True, exist_ok=True)
    digests = {"cases.jsonl": _write_jsonl(target / "cases.jsonl", cases),
               "labels.jsonl": _write_jsonl(target / "labels.jsonl", labels)}
    manifest = {
        "version": VERSION,
        "cases": len(cases),
        "labels": dict(collections.Counter(row["label"] for row in labels)),
        "sha256": digests,
        "approval": None,
        "note": f"Từ {previous}: chấm lại nhãn theo định nghĩa chốt 11/12/2026, nhãn người là nhãn cuối, nhãn cũ ở "
                f"label_before; bỏ ca đã chuyển sang dữ liệu tìm luật. Danh sách ca và hex không đổi.",
        "dropped": [c["case_id"] for c in old_cases if c["case_id"] in MOVED],
        "previous": previous,
        "frozen": None,
        "relabel": {"source": SOURCE, "agreed": len(cases) - len(disputed), "changed": changed,
                    "disputed": disputed},
    }
    (target / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
                                          encoding="utf-8")
    moves = collections.Counter((row["label_before"], row["label"]) for row in labels
                                if row["label"] != row["label_before"])
    print(f"{VERSION}: {len(cases)} ca {manifest['labels']} → {target}")
    print(f"đổi nhãn {changed} ca: " + ", ".join(f"{a}→{b} {n}" for (a, b), n in sorted(moves.items())))
    print(f"người và Fable cùng nhãn {len(cases) - len(disputed)}/{len(cases)}; lệch: "
          + ", ".join(d["pair_id"] for d in disputed))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("page", "merge"))
    {"page": page, "merge": merge}[parser.parse_args().command]()


if __name__ == "__main__":
    main()
