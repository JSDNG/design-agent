"""Chấm lại ca của dữ liệu tìm luật có thể trái định nghĩa nhãn mới (gần cùng độ sáng dù khác màu là chìm).

Chạy từ gốc repo:
    python -m training.backtracking.relabel_tone page    # dựng trang chấm data/evaluation/cham_lai_v4_2/
    python -m training.backtracking.relabel_tone merge   # sau khi có answers.csv (người) và answers-fable.csv
    python -m training.backtracking.relabel_tone round2  # trang chấm lại cặp lệch ở vong-2/, hiện lý do Fable
    python -m training.backtracking.relabel_tone can-nhac  # trang người xem lại ca Cân nhắc ở can-nhac/, hiện nhãn và lý do Fable lần trước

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
import csv
import hashlib
import json
import shutil
from pathlib import Path

from training.backtracking import analyze_ratings, rating_pairs

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / "data/evaluation/cham_lai_v4_2"
ROUND2 = FOLDER / "vong-2"
CAN_NHAC = FOLDER / "can-nhac"
EARLIER = ROOT / "data/evaluation/relabel"
VERDICT_NAMES = {"hop": "Hợp", "can_nhac": "Cân nhắc", "khong_hop": "Không hợp"}
OVERRIDES = FOLDER / "overrides.json"
HOP_EXPOSED, HOP_CLOSE, CAN_NHAC_CLOSE = 0.10, 0.5, 0.999


def _worst(case, key):
    return max(m[key] for m in case["per_hex"])


def select(cases):
    """Ca cần chấm lại, theo thứ tự trong dữ liệu."""
    return [c for c in cases
            if (c["label"] == "hop" and (_worst(c, "le15") >= HOP_EXPOSED or _worst(c, "l15") > HOP_CLOSE))
            or (c["label"] == "can_nhac" and _worst(c, "l15") >= CAN_NHAC_CLOSE)]


def can_nhac_to_review(cases):
    """Ca Cân nhắc chưa được chấm lại hôm nay (không có label_before)."""
    return [c for c in cases if c["label"] == "can_nhac" and "label_before" not in c]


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


def hint(human, fable, note, when="Lần 1"):
    return (f"{when}: bạn chọn {VERDICT_NAMES.get(human, 'chưa chấm')}, Fable chọn {VERDICT_NAMES[fable]}. "
            f"Lý do Fable: {note}")


def earlier_notes(root=EARLIER):
    """{(design_id 16 ký tự, MÀU): (nhãn người, nhãn Fable, lý do Fable)} từ các trang chấm nhãn trước (relabel/page-*)."""
    found = {}
    for folder in sorted(root.glob("page-*")):
        if not (folder / "answers-fable.csv").exists():
            continue
        pairs = {p["pair_id"].removesuffix(".png"): p for p in rating_pairs.load_pairs(folder)}
        human = _normalize(_read(folder / "answers.csv")) if (folder / "answers.csv").exists() else {}
        fable = _normalize(_read(folder / "answers-fable.csv"))
        notes = _notes(folder / "answers-fable.csv")
        for pair_id, verdict in fable.items():
            pair = pairs[pair_id]
            found[pair["design_id"][:16], pair["color_name"].upper()] = (human.get(pair_id), verdict, notes[pair_id])
    return found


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
    pairs = build_page(FOLDER, chosen, "rl", "cham_lai_v4_2")
    labels = {}
    for c in chosen:
        labels[c["label"]] = labels.get(c["label"], 0) + 1
    print(f"cặp {len(pairs)} (nhãn cũ {labels}) → {FOLDER / 'index.html'}")


def _read(path):
    return analyze_ratings.parse_answers(path.read_text(encoding="utf-8"))


def _notes(path):
    with path.open(encoding="utf-8") as handle:
        return _normalize({row["pair_id"]: row.get("note", "") for row in csv.DictReader(handle)})


def round2():
    if (ROUND2 / "pairs.jsonl").exists():
        raise SystemExit(f"Đã có {ROUND2}; không tạo lại để câu trả lời không lệch cặp.")
    pairs = rating_pairs.load_pairs(FOLDER)
    human, fable = _normalize(_read(FOLDER / "answers.csv")), _normalize(_read(FOLDER / "answers-fable.csv"))
    notes = _notes(FOLDER / "answers-fable.csv")
    _, disputed = agreed(pairs, human, fable)
    again = [p | {"hint": hint(human.get(p["pair_id"]), fable[p["pair_id"]], notes[p["pair_id"]])}
             for p in pairs if p["pair_id"] in disputed]
    (ROUND2 / "images").mkdir(parents=True, exist_ok=True)
    for pair in again:
        shutil.copy(FOLDER / "images" / f"{pair['pair_id']}.png", ROUND2 / "images")
    (ROUND2 / "pairs.jsonl").write_text("".join(json.dumps(p, ensure_ascii=False) + "\n" for p in again),
                                        encoding="utf-8")
    (ROUND2 / "index.html").write_text(rating_pairs.render_page(again, "cham_lai_v4_2_vong_2"), encoding="utf-8")
    print(f"cặp lệch {len(again)} → {ROUND2 / 'index.html'}")


def build_page(folder, chosen, prefix, batch, hint_of=None):
    """Dựng trang chấm cho các ca đã chọn (thứ tự trộn cố định), trả về danh sách cặp."""
    chosen = sorted(chosen, key=lambda c: hashlib.sha256(f"{batch}|{c['case_id']}".encode()).hexdigest())
    pairs = [{"pair_id": f"{prefix}-{n:03d}", "case_id": c["case_id"], "design_id": c["design"][:16],
              "local_path": f"data/designs/{c['design']}.png", "product_style": c["product_style"],
              "color_name": c["color_name"], "color_hex": c["hex"]} for n, c in enumerate(chosen, start=1)]
    if hint_of:
        pairs = [p | {"hint": hint_of(p)} for p in pairs]
    (folder / "images").mkdir(parents=True, exist_ok=True)
    for pair in pairs:
        rating_pairs.render_image(pair, folder)
    (folder / "pairs.jsonl").write_text("".join(json.dumps(p, ensure_ascii=False) + "\n" for p in pairs),
                                        encoding="utf-8")
    (folder / "index.html").write_text(rating_pairs.render_page(pairs, batch), encoding="utf-8")
    return pairs


def can_nhac():
    from training.backtracking import rule_v4_2

    if (CAN_NHAC / "pairs.jsonl").exists():
        raise SystemExit(f"Đã có {CAN_NHAC}; không tạo lại để câu trả lời không lệch cặp.")
    notes = earlier_notes()
    pairs = build_page(CAN_NHAC, can_nhac_to_review(rule_v4_2.load_cases()), "cn", "cham_lai_v4_2_can_nhac",
                   lambda pair: hint(*notes[pair["design_id"], pair["color_name"].upper()], when="Lần trước")
                   if (pair["design_id"], pair["color_name"].upper()) in notes else "")
    print(f"ca Cân nhắc {len(pairs)} → {CAN_NHAC / 'index.html'}")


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
    parser.add_argument("command", choices=("page", "merge", "round2", "can-nhac"))
    {"page": page, "merge": merge, "round2": round2, "can-nhac": can_nhac}[parser.parse_args().command]()


if __name__ == "__main__":
    main()
