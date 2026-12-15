"""Trang ảnh mẫu nhãn đã chốt, gửi kèm người chấm bộ test (review 12/12 bước 1: định nghĩa chốt bằng ảnh).

Chạy từ gốc repo:
    python -m training.backtracking.reference_examples   # ghi data/evaluation/cham_trace_v0.5/vi-du/

Gộp hai bộ ảnh của dữ liệu tìm luật (không design nào của bộ test):
- vi_du_nhan: 54 ảnh, anh Tân duyệt; ảnh anh đổi nhãn lấy nhãn anh sửa.
- ranh_gioi: 10 ảnh hai ranh giới khó, nhãn người chốt 15/12.
Lý do chỉ hiện khi nhãn không đổi và lý do nói về màu trên áo (bỏ lý do "đã bán N đơn": bán được không phải tiêu chí).
"""

import json
import shutil
from pathlib import Path

from training.backtracking import analyze_ratings, label_examples, rating_pairs

ROOT = Path(__file__).resolve().parents[2]
SOURCES = (ROOT / "data/evaluation/vi_du_nhan", ROOT / "data/evaluation/ranh_gioi")
OUT = ROOT / "data/evaluation/cham_trace_v0.5/vi-du"
TEMPLATE = Path(__file__).with_name("reference_examples.html")
ORDER = ("hop", "can_nhac", "khong_hop")


def definition():
    """Đoạn định nghĩa nhãn ở đầu trang chấm (rating_pairs.html), để hai trang luôn cùng một chữ."""
    text = rating_pairs.TEMPLATE.read_text(encoding="utf-8")
    start = text.index("<p>", text.index("<header>"))
    return text[start:text.index("</p>", start) + len("</p>")]


def final_examples(pairs, answers):
    """[{id, label, color, style, reason}] theo nhãn đã chốt.

    answers: {pair_id: nhãn} hoặc "dong_y" (đồng ý nhãn trong pairs). Ca chưa có câu trả lời thì bỏ."""
    found = []
    for p in pairs:
        verdict = answers.get(p["pair_id"])
        if verdict is None:
            continue
        label = p["label"] if verdict == "dong_y" else verdict
        reason = p.get("reason", "") if label == p["label"] else ""
        if reason.startswith("Đã bán"):
            reason = ""
        found.append({"id": p["pair_id"], "label": label, "color": p["color_name"], "style": p["product_style"],
                      "reason": reason})
    return sorted(found, key=lambda e: ORDER.index(e["label"]))


def _load(folder):
    pairs = [json.loads(line) for line in (folder / "pairs.jsonl").read_text(encoding="utf-8").splitlines()]
    text = (folder / "answers.csv").read_text(encoding="utf-8")
    if folder.name == "vi_du_nhan":
        answers = {k: v["verdict"] for k, v in label_examples.parse_answers(text).items()}
    else:
        answers = analyze_ratings.parse_answers(text)
    return pairs, answers


def build(sources=SOURCES, out=OUT):
    examples = []
    (out / "images").mkdir(parents=True, exist_ok=True)
    for folder in sources:
        pairs, answers = _load(folder)
        for example in final_examples(pairs, answers):
            name = f"{folder.name}-{example['id']}.png"
            shutil.copyfile(folder / "images" / f"{example['id']}.png", out / "images" / name)
            examples.append({**example, "image": f"images/{name}"})
    examples.sort(key=lambda e: ORDER.index(e["label"]))
    page = (TEMPLATE.read_text(encoding="utf-8").replace("__DEFINITION__", definition())
            .replace("__DATA__", json.dumps(examples, ensure_ascii=False)))
    (out / "index.html").write_text(page, encoding="utf-8")
    counts = {label: sum(e["label"] == label for e in examples) for label in ORDER}
    print(f"{len(examples)} ảnh mẫu {counts} → {out / 'index.html'}")


if __name__ == "__main__":
    build()
