"""So sánh phương án sửa luật v4.1 sau ca trace-v0-024 (bước B3), trên hex của bảng màu chuẩn. Không chọn phương án.

Chạy từ gốc repo:
    python -m training.backtracking.rule_v4_2_options          # bảng trên dữ liệu tìm luật (ca lịch sử)
    python -m training.backtracking.rule_v4_2_options trace    # thêm bảng trên trace-v0.3 (bộ test, xem cảnh báo)

Ca 024 (Hoodie MILITARY GREEN, đáp án Không hợp) lọt vào rõ Hợp qua dòng 2b khi màu chỉ còn một hex chuẩn.
- Hướng A: siết dòng 2b. A1 thêm mốc phần in ΔE < 30; A2 hạ mốc phần in ΔE < 20.
- Hướng B: biên quanh hex chuẩn: đo thêm hex lệch độ sáng L* ±m (hex phụ cũ cách hex chuẩn trung vị ΔE 5,1,
  chủ yếu lệch độ sáng); một dòng phải đúng với mọi hex như trước.
Dữ liệu tìm luật: danh sách ca của v3 (đã loại design của bộ trace), đổi sang hex chuẩn; ca màu ngoài bảng chuẩn bỏ.
Số đo lưu ở data/evaluation/rule_v4_2/measures.json. Mốc trong các phương án là điểm thử, chưa dò, chưa duyệt.
"""

import argparse
import collections
import json
from pathlib import Path
from typing import Callable, NamedTuple

import numpy as np
from skimage.color import lab2rgb, rgb2lab

from training.backtracking import rule_v2, rule_v4, rule_v4_1
from training.datasets import hex_table

ROOT = Path(__file__).resolve().parents[2]
STORE = ROOT / "data/evaluation/rule_v4_2/measures.json"
CASES = ROOT / "data/evaluation/rule_v3/cases.jsonl"
TRACE = ROOT / "data/evaluation/trace_v0.3"


def shifted(value, delta_l):
    """Hex lệch độ sáng L* một khoảng delta_l, giữ a*, b*; cắt vào dải RGB."""
    rgb = np.array([[[int(value[i:i + 2], 16) / 255 for i in (1, 3, 5)]]])
    lab = rgb2lab(rgb)
    lab[0, 0, 0] = np.clip(lab[0, 0, 0] + delta_l, 0, 100)
    out = np.clip(lab2rgb(lab)[0, 0], 0, 1)
    return "#" + "".join(f"{round(channel * 255):02x}" for channel in out)


def with_margin(value, margin):
    """Hex chuẩn và hai hex lệch L* ±margin (margin 0 → chỉ hex chuẩn)."""
    return [value] if margin == 0 else [value, shifted(value, -margin), shifted(value, margin)]


class Variant(NamedTuple):
    hexes: Callable[[str], list]
    zone: Callable[[list], str]


def _zone_with_enclosed(enclosed):
    return lambda per_hex: rule_v4.zone(per_hex, (rule_v4_1.ACCEPT_SUBMERGED, enclosed),
                                        rule_v4_1.REJECT_EXPOSED, rule_v4_1.REJECT_SMALL)


VARIANTS = {
    "v4.1": Variant(lambda h: with_margin(h, 0), rule_v4_1.zone),
    "A1 2b s30≤0.8": Variant(lambda h: with_margin(h, 0), _zone_with_enclosed(rule_v4_1.ACCEPT_ENCLOSED | {"s30": 0.8})),
    "A1 2b s30≤0.6": Variant(lambda h: with_margin(h, 0), _zone_with_enclosed(rule_v4_1.ACCEPT_ENCLOSED | {"s30": 0.6})),
    "A2 2b s20≤0.25": Variant(lambda h: with_margin(h, 0),
                              _zone_with_enclosed(rule_v4_1.ACCEPT_ENCLOSED | {"s20": 0.25})),
    "B L*±3": Variant(lambda h: with_margin(h, 3), rule_v4_1.zone),
    "B L*±5": Variant(lambda h: with_margin(h, 5), rule_v4_1.zone),
}


def history_cases():
    """Ca lịch sử của v3 với hex chuẩn: [{label, design, product_style, color_name, hex}]."""
    cases = []
    for line in CASES.read_text(encoding="utf-8").splitlines():
        case = json.loads(line)
        found = hex_table.hexes(case["product_style"], case["color_name"])
        if len(found) == 1:
            cases.append({**case, "hex": found[0]})
    return cases


def trace_cases():
    labels = {json.loads(l)["case_id"]: json.loads(l)["label"]
              for l in (TRACE / "labels.jsonl").read_text(encoding="utf-8").splitlines()}
    return [{"case_id": c["case_id"], "label": labels[c["case_id"]], "design": Path(c["local_path"]).stem,
             "product_style": c["product_style"], "color_name": c["color_name"], "hex": c["color_hex"]}
            for c in (json.loads(l) for l in (TRACE / "cases.jsonl").read_text(encoding="utf-8").splitlines())]


def measure_all(cases):
    """{(design, hex): số đo} cho mọi hex mọi phương án cần."""
    jobs = [{"design": c["design"], "hexes": sorted({h for v in VARIANTS.values() for h in v.hexes(c["hex"])})}
            for c in cases]
    done = rule_v4.measured(jobs, STORE)
    return {(job["design"], h): m for job in done for h, m in zip(job["hexes"], job["per_hex"], strict=True)}


def table(cases, store):
    """{phương án: {nhãn: Counter vùng}} và danh sách ca Không hợp vào rõ Hợp."""
    result, heavy = {}, {}
    for name, variant in VARIANTS.items():
        counts = collections.defaultdict(collections.Counter)
        heavy[name] = []
        for case in cases:
            per_hex = [store[case["design"], h] for h in variant.hexes(case["hex"]) if (case["design"], h) in store]
            if not per_hex:
                continue
            found = variant.zone(per_hex)
            counts[case["label"]][found] += 1
            if case["label"] == "khong_hop" and found == rule_v2.ACCEPT:
                heavy[name].append(case.get("case_id", case["design"][:16]))
        result[name] = counts
    return result, heavy


def print_table(title, cases, store):
    result, heavy = table(cases, store)
    print(f"\n## {title} ({len(cases)} ca)\n")
    print("| Phương án | Hợp: rõ Hợp / GPT / rõ KH | Cân nhắc: rõ Hợp / GPT / rõ KH | Không hợp: rõ Hợp / GPT / rõ KH "
          "| Code tự quyết | Lỗi nặng |")
    print("|---|---|---|---|---|---|")
    for name, counts in result.items():
        cells = [" / ".join(str(counts[label][z]) for z in (rule_v2.ACCEPT, rule_v2.ASK, rule_v2.REJECT))
                 for label in ("hop", "can_nhac", "khong_hop")]
        decided = sum(counts[label][z] for label in counts for z in (rule_v2.ACCEPT, rule_v2.REJECT))
        total = sum(sum(c.values()) for c in counts.values())
        print(f"| {name} | {' | '.join(cells)} | {decided}/{total} | {len(heavy[name])} "
              f"{', '.join(heavy[name])} |")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("target", nargs="?", choices=("trace",))
    args = parser.parse_args()
    history = history_cases()
    cases = history + (trace_cases() if args.target else [])
    store = measure_all(cases)
    print_table("Dữ liệu tìm luật, hex chuẩn", history, store)
    if args.target:
        print_table("trace-v0.3 (bộ test: dùng để chọn phương án thì không còn là bộ kiểm độc lập)",
                    trace_cases(), store)


if __name__ == "__main__":
    main()
