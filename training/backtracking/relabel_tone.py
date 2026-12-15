"""Chấm lại ca của dữ liệu tìm luật có thể trái định nghĩa nhãn mới (gần cùng độ sáng dù khác màu là chìm).

Chạy từ gốc repo:
    python -m training.backtracking.relabel_tone merge   # gộp answers.csv (người), answers-fable.csv, vòng 2, can-nhac/

Các trang chấm của đợt này (dựng trên ảnh ghép phẳng, 11/12/2026) đã chấm xong; lệnh dựng trang đã bỏ khi agent chỉ còn
dùng mockup trơn. Còn lại phần gộp nhãn mà rule_v4_2 đọc.

Chọn theo luat-v4-2.md mục "Nhãn Hợp từ đơn đã bán có thể trái định nghĩa mới": ca Hợp có mảng gần cùng độ sáng lộ
ra áo (le15) từ 10% hoặc hơn nửa phần in có |ΔL*| < 15 (l15); ca Cân nhắc có toàn bộ phần in |ΔL*| < 15 (chấm theo
định nghĩa cũ). Trang không hiện nhãn cũ hay số đo. merge ghi nhãn mới mà người và Fable cùng chọn vào overrides.json;
cặp lệch được người chấm lại ở vong-2/ (thấy câu trả lời vòng 1 và lý do Fable); có vong-2/answers.csv thì nhãn người
chọn ở vòng 2 là nhãn cuối của cặp đó. Ca Cân nhắc chưa chấm lại (chấm trước khi định nghĩa thêm "chi tiết phụ chìm
làm hỏng tổng thể là Không hợp") được người xem lại ở can-nhac/; có can-nhac/answers.csv thì nhãn người chọn là nhãn cuối.
rule_v4_2 đọc file này khi dựng dữ liệu tìm luật (nhãn cũ giữ ở label_before). Không sửa file ca gốc.
"""

import argparse
import collections
import json
from pathlib import Path

from training.backtracking import analyze_ratings, rating_pairs

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / "data/evaluation/cham_lai_v4_2"
ROUND2 = FOLDER / "vong-2"
CAN_NHAC = FOLDER / "can-nhac"
OVERRIDES = FOLDER / "overrides.json"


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


def final(overrides, disputed, pairs, round_two):
    """Nhãn cuối: cặp cùng nhãn ở vòng 1, cộng nhãn người chọn ở vòng 2 cho cặp lệch đã chấm lại."""
    round_two = _normalize(round_two)
    case_of = {p["pair_id"]: p["case_id"] for p in pairs}
    return overrides | {case_of[pair_id]: round_two[pair_id] for pair_id in disputed if pair_id in round_two}


def apply(cases, overrides):
    """Ca với nhãn đã chấm lại; nhãn cũ giữ ở label_before."""
    return [{**c, "label": overrides[c["case_id"]], "label_before": c["label"]} if c.get("case_id") in overrides else c
            for c in cases]


def load_overrides(path=OVERRIDES):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def _read(path):
    return analyze_ratings.parse_answers(path.read_text(encoding="utf-8"))


def merge():
    pairs = rating_pairs.load_pairs(FOLDER)
    overrides, disputed = agreed(pairs, _read(FOLDER / "answers.csv"), _read(FOLDER / "answers-fable.csv"))
    agreed_count = len(overrides)
    if (ROUND2 / "answers.csv").exists():
        overrides = final(overrides, disputed, pairs, _read(ROUND2 / "answers.csv"))
        print(f"vòng 2: người chốt {len(overrides) - agreed_count}/{len(disputed)} cặp lệch")
    if (CAN_NHAC / "answers.csv").exists():
        reviewed = rating_pairs.load_pairs(CAN_NHAC)
        answers = _read(CAN_NHAC / "answers.csv")
        overrides = final(overrides, [p["pair_id"] for p in reviewed], reviewed, answers)
        changed = collections.Counter(verdict for verdict in _normalize(answers).values())
        print(f"xem lại Cân nhắc: {len(_normalize(answers))}/{len(reviewed)} ca, nhãn người chọn {dict(changed)}")
    OVERRIDES.write_text(json.dumps(overrides, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    before = {p["case_id"]: p for p in pairs}
    print(f"cùng nhãn vòng 1 {agreed_count}/{len(pairs)} → {OVERRIDES.relative_to(ROOT)}; lệch {len(disputed)}: "
          f"{', '.join(disputed)}")
    print(f"nhãn mới: { {label: list(overrides.values()).count(label) for label in set(overrides.values())} }; "
          f"{len(before)} ca đã chọn")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("merge",))
    parser.parse_args()
    merge()


if __name__ == "__main__":
    main()
