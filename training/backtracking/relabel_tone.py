"""Chấm lại ca của dữ liệu tìm luật có thể trái định nghĩa nhãn mới (gần cùng độ sáng dù khác màu là chìm).

Chạy từ gốc repo:
    python -m training.backtracking.relabel_tone page    # dựng trang chấm data/evaluation/cham_lai_v4_2/
    python -m training.backtracking.relabel_tone merge   # sau khi có answers.csv (người) và answers-fable.csv

Chọn theo luat-v4-2.md mục "Nhãn Hợp từ đơn đã bán có thể trái định nghĩa mới": ca Hợp có mảng gần cùng độ sáng lộ
ra áo (le15) từ 10% hoặc hơn nửa phần in có |ΔL*| < 15 (l15); ca Cân nhắc có toàn bộ phần in |ΔL*| < 15 (chấm theo
định nghĩa cũ). Trang không hiện nhãn cũ hay số đo. merge ghi nhãn mới mà người và Fable cùng chọn vào overrides.json;
rule_v4_2 đọc file này khi dựng dữ liệu tìm luật (nhãn cũ giữ ở label_before). Không sửa file ca gốc.
"""

import argparse
import hashlib
import json
from pathlib import Path

from training.backtracking import analyze_ratings, rating_pairs

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / "data/evaluation/cham_lai_v4_2"
OVERRIDES = FOLDER / "overrides.json"
HOP_EXPOSED, HOP_CLOSE, CAN_NHAC_CLOSE = 0.10, 0.5, 0.999


def _worst(case, key):
    return max(m[key] for m in case["per_hex"])


def select(cases):
    """Ca cần chấm lại, theo thứ tự trong dữ liệu."""
    return [c for c in cases
            if (c["label"] == "hop" and (_worst(c, "le15") >= HOP_EXPOSED or _worst(c, "l15") > HOP_CLOSE))
            or (c["label"] == "can_nhac" and _worst(c, "l15") >= CAN_NHAC_CLOSE)]


def _normalize(answers):
    return {pair_id.removesuffix(".png"): verdict for pair_id, verdict in answers.items()}


def agreed(pairs, human, fable):
    """({case_id: nhãn mới} hai bên cùng chọn, [pair_id lệch hoặc thiếu])."""
    human, fable = _normalize(human), _normalize(fable)
    overrides, disputed = {}, []
    for pair in pairs:
        verdicts = human.get(pair["pair_id"]), fable.get(pair["pair_id"])
        if verdicts[0] and verdicts[0] == verdicts[1]:
            overrides[pair["case_id"]] = verdicts[0]
        else:
            disputed.append(pair["pair_id"])
    return overrides, disputed


def apply(cases, overrides):
    """Ca với nhãn đã chấm lại; nhãn cũ giữ ở label_before."""
    return [{**c, "label": overrides[c["case_id"]], "label_before": c["label"]} if c.get("case_id") in overrides else c
            for c in cases]


def load_overrides(path=OVERRIDES):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def page():
    from training.backtracking import rule_v4_2

    if (FOLDER / "pairs.jsonl").exists():
        raise SystemExit(f"Đã có {FOLDER}; không tạo lại để câu trả lời không lệch cặp.")
    chosen = select(rule_v4_2.load_cases(apply_overrides=False))
    chosen.sort(key=lambda c: hashlib.sha256(f"cham-lai|{c['case_id']}".encode()).hexdigest())
    pairs = [{"pair_id": f"rl-{n:03d}", "case_id": c["case_id"], "design_id": c["design"][:16],
              "local_path": f"data/designs/{c['design']}.png", "product_style": c["product_style"],
              "color_name": c["color_name"], "color_hex": c["hex"]} for n, c in enumerate(chosen, start=1)]
    (FOLDER / "images").mkdir(parents=True, exist_ok=True)
    for pair in pairs:
        rating_pairs.render_image(pair, FOLDER)
    (FOLDER / "pairs.jsonl").write_text("".join(json.dumps(p, ensure_ascii=False) + "\n" for p in pairs),
                                        encoding="utf-8")
    (FOLDER / "index.html").write_text(rating_pairs.render_page(pairs, "cham_lai_v4_2"), encoding="utf-8")
    labels = {}
    for c in chosen:
        labels[c["label"]] = labels.get(c["label"], 0) + 1
    print(f"cặp {len(pairs)} (nhãn cũ {labels}) → {FOLDER / 'index.html'}")


def merge():
    read = lambda name: analyze_ratings.parse_answers((FOLDER / name).read_text(encoding="utf-8"))  # noqa: E731
    pairs = rating_pairs.load_pairs(FOLDER)
    overrides, disputed = agreed(pairs, read("answers.csv"), read("answers-fable.csv"))
    OVERRIDES.write_text(json.dumps(overrides, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    before = {p["case_id"]: p for p in pairs}
    print(f"cùng nhãn {len(overrides)}/{len(pairs)} → {OVERRIDES.relative_to(ROOT)}; lệch {len(disputed)}: "
          f"{', '.join(disputed)}")
    print(f"nhãn mới: { {label: list(overrides.values()).count(label) for label in set(overrides.values())} }; "
          f"{len(before)} ca đã chọn")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("page", "merge"))
    {"page": page, "merge": merge}[parser.parse_args().command]()


if __name__ == "__main__":
    main()
