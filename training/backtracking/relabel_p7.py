"""Chấm lại ca dữ liệu tìm luật mà Fable nêu khi soạn lời dặn p7 (mục "Ca cho người chấm lại" của loi-dan-gpt-p7.md).

Chạy từ gốc repo:
    python -m training.backtracking.relabel_p7 page     # dựng trang data/evaluation/cham_lai_p7/
    python -m training.backtracking.relabel_p7 merge    # sau khi có cham_lai_p7/answers.csv: ghi nhãn người vào overrides

Ca chấm lại = ca có mã trong mục đó + ca p7 (ảnh mockup) cho Hợp mà nhãn người là Không hợp. Ảnh là mockup chuẩn GPT đã
xem. Trang hiện nhãn hiện tại, ghi chú của Fable và câu trả lời p7 (người chấm biết rõ đây là chấm lại theo định nghĩa
12/12, như vòng 2 của relabel_tone). Nhãn người là nhãn cuối; merge ghi cham_lai_p7/overrides.json (file riêng, vì
relabel_tone merge dựng lại overrides.json của nó), rule_v4_2.load_cases áp file này sau relabel_tone. Nhãn trước khi
chấm lại giữ trong merged.json; label_before của ca vẫn là nhãn gốc. Không sửa file ca gốc.
"""

import argparse
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / "data/evaluation/cham_lai_p7"
SOURCE = ROOT / "training/rules/loi-dan-gpt-p7.md"
NAMES = {"hop": "Hợp", "can_nhac": "Cân nhắc", "khong_hop": "Không hợp", None: "lỗi"}
CASE_ID = re.compile(r"`((?:r\d+|[ck]-[0-9a-f]+-[A-Z_]+|trace-v0-\d+))`")
SECTION = ("## Ca cho người chấm lại", "## Việc cho Opus")
OVERRIDES = FOLDER / "overrides.json"


def load_overrides(path=OVERRIDES):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def apply(cases, overrides):
    """Nhãn chấm lại p7 thay nhãn hiện tại; label_before giữ nhãn gốc (trước mọi lần chấm lại)."""
    return [{**c, "label": overrides[c["case_id"]], "label_before": c.get("label_before", c["label"])}
            if c.get("case_id") in overrides else c for c in cases]


def listed_cases(text):
    """{case_id: dòng ghi chú của Fable nhắc tới ca đó}, theo thứ tự xuất hiện trong mục chấm lại."""
    section = text.split(SECTION[0], 1)[1].split(SECTION[1], 1)[0]
    found = {}
    for line in section.splitlines():
        for case_id in CASE_ID.findall(line):
            found.setdefault(case_id, re.sub(r"[`*|]+", " ", line).strip(" -").replace("  ", " "))
    return found


def to_review(listed, labels, p7):
    """Ca cần chấm: ca trong danh sách của Fable (có trong dữ liệu) rồi ca p7 cho Hợp mà người chấm Không hợp."""
    heavy = [k for k, r in p7.items() if labels.get(k) == "khong_hop" and r.get("label") == "hop"]
    return list(dict.fromkeys(k for k in [*listed, *heavy] if k in labels))


def hint(case_id, labels, notes, p7):
    answer = p7.get(case_id, {})
    reason = " / ".join(answer.get("reasons") or [])
    parts = [f"Nhãn hiện tại: {NAMES[labels[case_id]]}.",
             f"p7: {NAMES[answer.get('label')]}" + (f" {answer['score']}" if answer.get("score") is not None else "")
             + (f" ({reason})" if reason else "") + "."]
    if case_id in notes:
        parts.append(f"Fable: {notes[case_id][:300]}")
    return " ".join(parts)


def page(folder=FOLDER):
    from training.backtracking import prompt_trial, rating_pairs

    if (folder / "pairs.jsonl").exists():
        raise SystemExit(f"Đã có {folder}; không tạo lại để câu trả lời không lệch cặp.")
    labels = prompt_trial._labels()
    cases = {c["case_id"]: c for c in prompt_trial._read(prompt_trial.FOLDER / "cases.jsonl")}
    p7 = {r["case_id"]: r for r in prompt_trial._read(prompt_trial.FOLDER / prompt_trial.results_name("p7", "mockup"))}
    notes = listed_cases(SOURCE.read_text(encoding="utf-8"))
    chosen = to_review(notes, labels, p7)
    missing = [k for k in chosen if k not in cases]
    if missing:
        raise SystemExit(f"Ca không có trong 156 ca khó (không có ảnh mockup): {', '.join(missing)}")
    (folder / "images").mkdir(parents=True, exist_ok=True)
    pairs = []
    for n, case_id in enumerate(chosen, 1):
        pair_id = f"p7-{n:03d}"
        shutil.copyfile(prompt_trial.FOLDER / prompt_trial.IMAGES["mockup"] / f"{case_id}.png",
                        folder / "images" / f"{pair_id}.png")
        pairs.append({"pair_id": pair_id, "case_id": case_id, "product_style": cases[case_id]["product_style"],
                      "color_name": cases[case_id]["color_id"], "label_before": labels[case_id],
                      "hint": hint(case_id, labels, notes, p7)})
    (folder / "pairs.jsonl").write_text("".join(json.dumps(p, ensure_ascii=False) + "\n" for p in pairs), encoding="utf-8")
    (folder / "index.html").write_text(rating_pairs.render_page(pairs, "cham_lai_p7"), encoding="utf-8")
    print(f"{len(pairs)} ca → {folder / 'index.html'}")


def merged_overrides(pairs, answers):
    """({case_id: nhãn người chọn}, [ca đổi nhãn so với nhãn lúc dựng trang]); cặp chưa chấm bỏ qua."""
    updated, changed = {}, []
    for pair in pairs:
        verdict = answers.get(pair["pair_id"])
        if verdict is None:
            continue
        updated[pair["case_id"]] = verdict
        if verdict != pair["label_before"]:
            changed.append((pair["case_id"], pair["label_before"], verdict))
    return updated, changed


def merge(folder=FOLDER):
    from training.backtracking import analyze_ratings

    pairs = [json.loads(line) for line in (folder / "pairs.jsonl").read_text(encoding="utf-8").splitlines()]
    answers = analyze_ratings.parse_answers((folder / "answers.csv").read_text(encoding="utf-8"))
    updated, changed = merged_overrides(pairs, answers)
    (folder / "overrides.json").write_text(json.dumps(updated, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (folder / "merged.json").write_text(json.dumps(
        [{"case_id": k, "label_before": a, "label": b} for k, a, b in changed], ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    print(f"Chấm {len(answers)}/{len(pairs)}; đổi nhãn {len(changed)}: "
          + ", ".join(f"{k} {NAMES[a]} → {NAMES[b]}" for k, a, b in changed))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("page", "merge"))
    {"page": page, "merge": merge}[parser.parse_args().command]()


if __name__ == "__main__":
    main()
