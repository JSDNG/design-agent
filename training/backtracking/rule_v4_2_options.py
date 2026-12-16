"""So sánh phương án sửa luật v4.1 sau ca trace-v0-024 (bước B3), trên hex của bảng màu chuẩn. Không chọn phương án.

Chạy từ gốc repo:
    python -m training.backtracking.rule_v4_2_options          # bảng trên dữ liệu tìm luật (ca lịch sử)
    python -m training.backtracking.rule_v4_2_options trace    # thêm bảng trên trace-v0.3 (bộ test, xem cảnh báo)
    python -m training.backtracking.rule_v4_2_options lightness   # đo chênh độ sáng trên dữ liệu tìm luật, in phân bố

Ca 024 (Hoodie MILITARY GREEN, đáp án Không hợp) lọt vào rõ Hợp qua dòng 2b khi màu chỉ còn một hex chuẩn.
- Hướng A: siết dòng 2b. A1 thêm mốc phần in ΔE < 30; A2 hạ mốc phần in ΔE < 20.
- Hướng B: biên quanh hex chuẩn: đo thêm hex lệch độ sáng L* ±m (hex phụ cũ cách hex chuẩn trung vị ΔE 5,1,
  chủ yếu lệch độ sáng); một dòng phải đúng với mọi hex như trước.
Dữ liệu tìm luật: danh sách ca của v3 (đã loại design của bộ trace), đổi sang hex chuẩn; ca màu ngoài bảng chuẩn bỏ.
Số đo lưu ở data/evaluation/rule_v4_2/measures.json. Mốc trong các phương án là điểm thử, chưa dò, chưa duyệt.

Độ sáng (lightness): ΔE tính cả khác màu, nên phần in khác màu mà gần cùng độ sáng với áo (sáng trên sáng, tối trên
tối) vẫn bị coi là nổi. Đo thêm, trên hex chuẩn, phần in có |ΔL*| dưới 5/10/15/20 (l5…l20) và phần thuộc mảng gần
cùng độ sáng lộ ra nền áo (le10…le20), lưu ở data/evaluation/rule_v4_2/lightness.json; dùng chung cho mọi màu.
"""

import argparse
import collections
import json
from pathlib import Path
from typing import Callable, NamedTuple

import numpy as np
from skimage.color import lab2rgb, rgb2lab

from training.backtracking import rule_v2, rule_v4, rule_v4_1
from training.datasets import hex_table, standard_colors

ROOT = Path(__file__).resolve().parents[2]
STORE = ROOT / "data/evaluation/rule_v4_2/measures.json"
LIGHTNESS_STORE = ROOT / "data/evaluation/rule_v4_2/lightness.json"
LIGHTNESS_AT = {"l5": 5, "l10": 10, "l15": 15, "l20": 20}
LIGHTNESS_EXPOSED_AT = {"le10": 10, "le15": 15, "le20": 20}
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


# Kiểu áo mà ca cũ chỉ vào dữ liệu tìm luật v4.2 khi đã chấm lại: ca Comfort Colors có nhãn theo định nghĩa cũ (trước
# 11/12). Chưa chấm lại thì giữ ngoài; ca đã chấm lại (relabel_c1717, 16/12/2026) vào với nhãn mới.
HELD_OUT_STYLES = frozenset({"C1717"})


def history_cases(relabeled=None):
    """Ca lịch sử của v3 với hex chuẩn: [{label, design, product_style, color_name, hex}]. Ca kiểu áo HELD_OUT_STYLES
    chỉ giữ khi mã ca có trong relabeled (mặc định: các ca relabel_c1717 đã chấm lại); nhãn mới do load_cases áp."""
    if relabeled is None:
        from training.backtracking import relabel_c1717

        relabeled = set(relabel_c1717.load_overrides())
    cases = []
    for line in CASES.read_text(encoding="utf-8").splitlines():
        case = json.loads(line)
        if HELD_OUT_STYLES & set(standard_colors.style_codes(case["product_style"])) \
                and case.get("case_id") not in relabeled:
            continue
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


def _measure_lightness(job):
    from tools.contrast_analysis import exposed
    from tools.image_analysis import load_design
    from training.datasets import design_store

    sha, hexes = job
    try:
        rgba = load_design.load_rgba(design_store.ensure(rule_v4.DESIGNS / f"{sha}.png"))
    except ValueError:
        return sha, None
    found = {}
    for value in hexes:
        found[value] = {k: exposed.submerged_share(rgba, value, t, "lightness") for k, t in LIGHTNESS_AT.items()}
        found[value] |= {k: exposed.exposed_share(rgba, value, t, "lightness") for k, t in LIGHTNESS_EXPOSED_AT.items()}
    return sha, found


def measure_lightness(cases, store=LIGHTNESS_STORE):
    """{(design, hex): số đo độ sáng} trên hex chuẩn; chỉ đo phần thiếu."""
    from concurrent.futures import ProcessPoolExecutor

    done = json.loads(store.read_text(encoding="utf-8")) if store.exists() else {}
    jobs = collections.defaultdict(set)
    for case in cases:
        if case["hex"] not in done.get(case["design"], {}):
            jobs[case["design"]].add(case["hex"])
    todo = [(sha, sorted(hexes)) for sha, hexes in jobs.items()]
    if todo:
        with ProcessPoolExecutor(6) as pool:
            for sha, found in pool.map(_measure_lightness, todo, chunksize=4):
                if found is not None:
                    done.setdefault(sha, {}).update(found)
        store.parent.mkdir(parents=True, exist_ok=True)
        store.write_text(json.dumps(done), encoding="utf-8")
    return {(sha, value): m for sha, by_hex in done.items() for value, m in by_hex.items()}


def quantiles(rows, key):
    """{nhãn: {n, p25, p50, p75}} của một số đo."""
    import statistics

    out = {}
    for label in ("hop", "can_nhac", "khong_hop"):
        values = sorted(r["m"][key] for r in rows if r["label"] == label)
        if values:
            q = statistics.quantiles(values, n=4, method="inclusive") if len(values) > 1 else values * 3
            out[label] = {"n": len(values), "p25": round(q[0], 4), "p50": round(q[1], 4), "p75": round(q[2], 4)}
    return out


def print_lightness(cases, store):
    rows = [{"label": c["label"], "m": store[c["design"], c["hex"]]} for c in cases if (c["design"], c["hex"]) in store]
    print(f"\n## Phân bố số đo độ sáng theo nhãn, dữ liệu tìm luật ({len(rows)} ca; p25 / p50 / p75)\n")
    print("| Số đo | Hợp | Cân nhắc | Không hợp |\n|---|---|---|---|")
    for key in (*LIGHTNESS_AT, *LIGHTNESS_EXPOSED_AT):
        found = quantiles(rows, key)
        cells = [" / ".join(f"{found[l][p]:.2f}" for p in ("p25", "p50", "p75")) if l in found else "—"
                 for l in ("hop", "can_nhac", "khong_hop")]
        print(f"| {key} | {' | '.join(cells)} |")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("target", nargs="?", choices=("trace", "lightness"))
    args = parser.parse_args()
    history = history_cases()
    if args.target == "lightness":
        print_lightness(history, measure_lightness(history))
        return
    cases = history + (trace_cases() if args.target == "trace" else [])
    store = measure_all(cases)
    print_table("Dữ liệu tìm luật, hex chuẩn", history, store)
    if args.target == "trace":
        print_table("trace-v0.3 (bộ test: dùng để chọn phương án thì không còn là bộ kiểm độc lập)",
                    trace_cases(), store)


if __name__ == "__main__":
    main()
