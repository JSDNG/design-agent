"""Chấm lại 92 ca Comfort Colors (C1717) cũ của dữ liệu tìm luật theo định nghĩa nhãn 11–12/12 (B2b C1717, việc sau
khi trace-c1717-v0.1 trượt cổng: "sửa trên dữ liệu tìm luật, chấm lại 92 ca cũ").

Chạy từ gốc repo:
    python -m training.backtracking.relabel_c1717 page    # dựng trang data/evaluation/cham_lai_c1717/
    python -m training.backtracking.relabel_c1717 merge   # sau khi có cham_lai_c1717/answers.csv: ghi overrides.json

Chấm mù: trang chỉ có ảnh mockup chuẩn C1717, mã cặp c17-NNN và tên màu; không hiện nhãn cũ (chấm 8–9/12, trước khi
chốt định nghĩa) hay ghi chú. Nhãn cũ giữ riêng ở before.json. Thứ tự cố định theo mã băm mã ca.

merge ghi overrides.json và merged.json (ca đổi nhãn). Ca có trong overrides.json trở lại dữ liệu tìm luật v4.2
(rule_v4_2_options.history_cases) với nhãn mới (rule_v4_2.load_cases áp apply sau relabel_tone, relabel_p7).
"""

import argparse
import hashlib
import json
from pathlib import Path

from training.backtracking import rule_v4_2_options
from training.datasets import design_store, standard_colors

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / "data/evaluation/cham_lai_c1717"
STYLE = "C1717"
PREFIX = "c17"
NAMES = {"hop": "Hợp", "can_nhac": "Cân nhắc", "khong_hop": "Không hợp"}
OVERRIDES = FOLDER / "overrides.json"


def load_overrides(path=OVERRIDES):
    """{case_id: nhãn chấm lại}; chưa chấm lại thì rỗng."""
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def apply(cases, overrides):
    """Nhãn chấm lại thay nhãn hiện tại; label_before giữ nhãn gốc (trước mọi lần chấm lại)."""
    return [{**c, "label": overrides[c["case_id"]], "label_before": c.get("label_before", c["label"])}
            if c.get("case_id") in overrides else c for c in cases]


def _order(case):
    return hashlib.sha256(case["case_id"].encode()).hexdigest()


def select(cases):
    """Ca của kiểu áo C1717, thứ tự cố định theo mã băm mã ca."""
    return sorted((c for c in cases if STYLE in standard_colors.style_codes(c["product_style"])), key=_order)


def to_pairs(cases):
    """(cặp cho trang chấm, {mã cặp: {case_id, label_before}}). Cặp không có nhãn cũ hay gợi ý."""
    pairs, before = [], {}
    for number, case in enumerate(cases, 1):
        pair_id = f"{PREFIX}-{number:03d}"
        pairs.append({"pair_id": pair_id, "design_id": case["design"][:16], "local_path": f"data/designs/{case['design']}.png",
                      "product_style": STYLE, "color_name": case["color_name"]})
        before[pair_id] = {"case_id": case["case_id"], "label_before": case["label"]}
    return pairs, before


def page(folder=FOLDER):
    from training.backtracking import rating_pairs
    from training.datasets import standard_mockups

    if (folder / "pairs.jsonl").exists():
        raise SystemExit(f"Đã có {folder}; không tạo lại để câu trả lời không lệch cặp.")
    cases = [json.loads(line) for line in rule_v4_2_options.CASES.read_text(encoding="utf-8").splitlines()]
    pairs, before = to_pairs(select(cases))
    table = standard_mockups.rows(STYLE)
    for pair in pairs:
        standard_mockups.compose(design_store.ensure(ROOT / pair["local_path"]), pair["color_name"],
                                 folder / "images" / f"{pair['pair_id']}.png", style=STYLE, table=table)
    (folder / "pairs.jsonl").write_text("".join(json.dumps(p, ensure_ascii=False) + "\n" for p in pairs), encoding="utf-8")
    (folder / "before.json").write_text(json.dumps(before, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (folder / "index.html").write_text(rating_pairs.render_page(pairs, "cham_lai_c1717"), encoding="utf-8")
    print(f"{len(pairs)} ca → {folder / 'index.html'}; xuất câu trả lời thành answers.csv trong cùng thư mục")


def merged_overrides(before, answers):
    """({case_id: nhãn người chọn}, [(case_id, nhãn cũ, nhãn mới) của ca đổi nhãn]); cặp chưa chấm bỏ qua."""
    updated, changed = {}, []
    for pair_id, old in before.items():
        verdict = answers.get(pair_id)
        if verdict is None:
            continue
        updated[old["case_id"]] = verdict
        if verdict != old["label_before"]:
            changed.append((old["case_id"], old["label_before"], verdict))
    return updated, changed


def merge(folder=FOLDER):
    from training.backtracking import analyze_ratings

    before = json.loads((folder / "before.json").read_text(encoding="utf-8"))
    answers = analyze_ratings.parse_answers((folder / "answers.csv").read_text(encoding="utf-8"))
    updated, changed = merged_overrides(before, answers)
    (folder / OVERRIDES.name).write_text(json.dumps(updated, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (folder / "merged.json").write_text(json.dumps(
        [{"case_id": k, "label_before": a, "label": b} for k, a, b in changed], ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    counts = {name: sum(v == key for v in updated.values()) for key, name in NAMES.items()}
    print(f"Chấm {len(updated)}/{len(before)} ({', '.join(f'{n} {c}' for n, c in counts.items())}); "
          f"đổi nhãn {len(changed)}: " + ", ".join(f"{k} {NAMES[a]} → {NAMES[b]}" for k, a, b in changed))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("page", "merge"))
    {"page": page, "merge": merge}[parser.parse_args().command]()


if __name__ == "__main__":
    main()
