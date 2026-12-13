"""Bộ ảnh mẫu cho từng nhãn, dựng trên mockup chuẩn, để Tan hoặc designer duyệt định nghĩa nhãn (bước 1 của review 12/12).

Chạy từ gốc repo:
    python -m training.backtracking.label_examples page      # dựng trang data/evaluation/vi_du_nhan/
    python -m training.backtracking.label_examples summary   # sau khi có vi_du_nhan/answers.csv (xuất từ trang)

Ca lấy từ dữ liệu tìm luật (311 ca, nhãn đã chấm lại), bỏ mọi design có trong bộ test (trace-v0 … v0.4, trace-v0.5),
mỗi design tối đa một ca, mỗi màu tối đa MAX_PER_COLOR ca. Ưu tiên: ca người đã xác nhận nhãn, màu áo của ca gần màu
mockup chuẩn G5000 (ΔE nhỏ), rồi ca Hợp bán nhiều đơn. Trang hiện nhãn và lý do đã ghi; người duyệt chọn Đồng ý hoặc
nhãn đúng phải là. Không sửa nhãn nào trong dữ liệu.
"""

import argparse
import collections
import csv
import json
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / "data/evaluation/vi_du_nhan"
TEMPLATE = Path(__file__).with_name("label_examples.html")
MOCKUP_STYLE = "G5000"
MOCKUP_TABLE = ROOT / "configs/mockups.csv"
MOCKUPS_DIR = ROOT / "data/mockups"
PER_LABEL = 20
MAX_PER_COLOR = 4
CLOSE_HEX = 5.0  # ΔE2000 giữa hex của ca và hex G5000 cùng tên màu: dưới mốc này ảnh mockup đúng màu ca đã chấm
LABELS = {"hop": "Hợp", "can_nhac": "Cân nhắc", "khong_hop": "Không hợp"}
TEST_SETS = ("data/evaluation/trace_v0*/cases.jsonl", "data/evaluation/cham_trace_v0.5/pairs.jsonl")
# Các vòng chấm trước, xếp từ cũ đến mới; vòng sau ghi đè lý do của vòng trước.
ROUNDS = ("data/evaluation/relabel/page-*", "data/evaluation/cham_lai_v4_2",
          "data/evaluation/cham_lai_v4_2/can-nhac", "data/evaluation/cham_lai_v4_2/vong-2")
CASE_LISTS = {"data/processed/ca_khong_hop.csv": "reject_reason", "data/processed/ca_can_nhac.csv": "consider_reason"}
ORDERS = ROOT / "data/processed/ca_hop.csv"


@dataclass(frozen=True)
class Candidate:
    case_id: str
    design: str  # tên file design (sha256), không đuôi
    label: str
    product_style: str
    color_name: str
    hex: str
    mockup_delta: float  # ΔE2000 giữa hex của ca và hex mockup G5000 cùng tên
    confirmed: bool  # người đã xác nhận nhãn này ở một vòng chấm
    orders: int
    reason: str


def priority(candidate):
    return (not candidate.confirmed, candidate.mockup_delta > CLOSE_HEX, -candidate.orders, candidate.case_id)


def select(candidates, per_label=PER_LABEL, max_per_color=MAX_PER_COLOR):
    """{nhãn: [Candidate]}: mỗi design một ca, mỗi màu tối đa max_per_color ca trong một nhãn."""
    if per_label < 1 or max_per_color < 1:
        raise ValueError("per_label và max_per_color phải từ 1")
    picked, used = {label: [] for label in LABELS}, set()
    for candidate in sorted(candidates, key=priority):
        group = picked[candidate.label]
        colors = collections.Counter(c.color_name for c in group)
        if len(group) >= per_label or candidate.design in used or colors[candidate.color_name] >= max_per_color:
            continue
        group.append(candidate)
        used.add(candidate.design)
    return picked


def parse_answers(text):
    """{pair_id: {"verdict", "note"}}; bỏ đuôi .png của pair_id (trang cũ ghi kèm)."""
    return {row["pair_id"].removesuffix(".png"): {"verdict": row["verdict"], "note": (row.get("note") or "").strip()}
            for row in csv.DictReader(text.splitlines()) if row.get("verdict")}


def reasons_from_rounds(folders):
    """({case_id: lý do khớp nhãn cuối của vòng đó}, {case_id: nhãn người chọn}) qua các vòng chấm, vòng sau thắng."""
    notes, human = {}, {}
    for folder in folders:
        pairs_file = folder / "pairs.jsonl"
        if not pairs_file.exists():
            continue
        # Trang chấm đầu (relabel page-3 … 8) không ghi case_id; lý do của các ca đó đã nằm trong CASE_LISTS.
        case_of = {p["pair_id"]: p["case_id"] for p in map(json.loads, pairs_file.read_text(encoding="utf-8").splitlines())
                   if "case_id" in p}
        answers = {name: parse_answers(path.read_text(encoding="utf-8")) if path.exists() else {}
                   for name, path in (("human", folder / "answers.csv"), ("fable", folder / "answers-fable.csv"))}
        for pair_id, case_id in case_of.items():
            person, fable = answers["human"].get(pair_id), answers["fable"].get(pair_id)
            if not person:
                continue
            human[case_id] = person["verdict"]
            if person["note"]:
                notes[case_id] = (person["verdict"], f"Người chấm: {person['note']}")
            elif fable and fable["verdict"] == person["verdict"] and fable["note"]:
                notes[case_id] = (person["verdict"], fable["note"])
    return notes, human


def describe(case, notes, human, listed, orders):
    """Lý do hiện trên trang: lý do của vòng chấm cùng nhãn, rồi lý do trong danh sách ca, rồi số đơn."""
    label = case["label"]
    if case["case_id"] in notes and notes[case["case_id"]][0] == label:
        return notes[case["case_id"]][1]
    if case["case_id"] in listed and listed[case["case_id"]][0] == label and listed[case["case_id"]][1]:
        return listed[case["case_id"]][1]
    if label == "hop" and orders.get(case["case_id"]):
        return f"Đã bán {orders[case['case_id']]} đơn ở màu này"
    return ""


def _test_designs():
    found = set()
    for pattern in TEST_SETS:
        for path in ROOT.glob(pattern):
            found |= {Path(json.loads(line)["local_path"]).stem for line in path.read_text(encoding="utf-8").splitlines()}
    return found


def _listed_reasons():
    found = {}
    for name, column in CASE_LISTS.items():
        with open(ROOT / name, encoding="utf-8-sig", newline="") as handle:
            found |= {row["case_id"]: (row["label"], row[column].strip()) for row in csv.DictReader(handle)}
    return found


def _orders():
    with open(ORDERS, encoding="utf-8-sig", newline="") as handle:
        return {row["case_id"]: int(row["order_count"] or 0) for row in csv.DictReader(handle)}


def mockup_rows(path=MOCKUP_TABLE, style=MOCKUP_STYLE):
    """{tên màu: (file, (x, y, rộng, cao))} mặt trước của một kiểu áo trong configs/mockups.csv."""
    with open(path, encoding="utf-8", newline="") as handle:
        return {row["color_name"]: (row["file"], tuple(int(row[k]) for k in ("print_x", "print_y", "print_width", "print_height")))
                for row in csv.DictReader(handle) if row["style_code"] == style and row["side"] == "front"}


def candidates():
    from tools.color_analysis import garment_hex
    from training.backtracking import rule_v4_2
    from training.datasets import hex_table

    test, listed, orders = _test_designs(), _listed_reasons(), _orders()
    notes, human = reasons_from_rounds([p for pattern in ROUNDS for p in sorted(ROOT.glob(pattern))])
    mockups = mockup_rows()
    found = []
    for case in rule_v4_2.load_cases():
        if case["design"] in test or case["color_name"] not in mockups:
            continue
        [standard] = hex_table.hexes(MOCKUP_STYLE, case["color_name"])
        found.append(Candidate(
            case_id=case["case_id"], design=case["design"], label=case["label"], product_style=case["product_style"],
            color_name=case["color_name"], hex=case["hex"], mockup_delta=garment_hex.delta_e(case["hex"], standard),
            confirmed=human.get(case["case_id"]) == case["label"] or case["label"] != "hop",
            orders=orders.get(case["case_id"], 0), reason=describe(case, notes, human, listed, orders)))
    return found


def build_page(picked, folder=FOLDER):
    from agents.color_classifier import mockup
    from training.datasets import design_store

    mockups = mockup_rows()
    pairs = []
    for label in LABELS:
        for n, c in enumerate(picked[label], 1):
            pair_id = f"{label}-{n:02d}"
            file, box = mockups[c.color_name]
            source = design_store.ensure(ROOT / "data/designs" / f"{c.design}.png")
            mockup.compose(source, mockup.Mockup(MOCKUPS_DIR / file, box), folder / "images" / f"{pair_id}.png")
            pairs.append({"pair_id": pair_id, "case_id": c.case_id, "label": label, "product_style": c.product_style,
                          "color_name": c.color_name, "case_hex": c.hex, "mockup_delta": round(c.mockup_delta, 1),
                          "confirmed": c.confirmed, "orders": c.orders, "reason": c.reason})
    (folder / "pairs.jsonl").write_text("".join(json.dumps(p, ensure_ascii=False) + "\n" for p in pairs), encoding="utf-8")
    shown = [{"id": p["pair_id"], "label": p["label"], "color": p["color_name"], "style": p["product_style"],
              "reason": p["reason"], "far": p["mockup_delta"] > CLOSE_HEX} for p in pairs]
    page = TEMPLATE.read_text(encoding="utf-8").replace("__DATA__", json.dumps(shown, ensure_ascii=False))
    (folder / "index.html").write_text(page, encoding="utf-8")
    return pairs


def summarize(pairs, answers):
    """Dòng báo cáo: mỗi nhãn đồng ý bao nhiêu, ca không đồng ý kèm nhãn người duyệt chọn và ghi chú."""
    lines, missing = [], [p["pair_id"] for p in pairs if p["pair_id"] not in answers]
    for label, name in LABELS.items():
        group = [p for p in pairs if p["label"] == label and p["pair_id"] in answers]
        agree = sum(answers[p["pair_id"]]["verdict"] == "dong_y" for p in group)
        lines.append(f"{name}: đồng ý {agree}/{len(group)}")
    for p in pairs:
        answer = answers.get(p["pair_id"])
        if answer and answer["verdict"] != "dong_y":
            lines.append(f"  {p['pair_id']} ({p['color_name']}): {LABELS[p['label']]} → "
                         f"{LABELS.get(answer['verdict'], answer['verdict'])}. {answer['note']}".rstrip())
    if missing:
        lines.append("Chưa duyệt: " + ", ".join(missing))
    return lines


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("page", "summary"))
    args = parser.parse_args()
    if args.command == "page":
        pairs = build_page(select(candidates()))
        counts = collections.Counter(p["label"] for p in pairs)
        print(f"{FOLDER / 'index.html'}: " + ", ".join(f"{LABELS[k]} {counts[k]}" for k in LABELS))
    else:
        pairs = [json.loads(line) for line in (FOLDER / "pairs.jsonl").read_text(encoding="utf-8").splitlines()]
        print("\n".join(summarize(pairs, parse_answers((FOLDER / "answers.csv").read_text(encoding="utf-8")))))


if __name__ == "__main__":
    main()
