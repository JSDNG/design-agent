"""Cố định bộ trace và thử ngưỡng tìm trên phần dữ liệu không chung design với bộ đó.

Chạy từ gốc repo: python -m training.backtracking.trace_set
Bộ trace chỉ tạo một lần. cases.jsonl không chứa nhãn; nhãn ở labels.jsonl.
"""

import collections
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from tools.color_analysis import garment_hex
from tools.contrast_analysis import metrics
from training.backtracking import analyze_ratings as ratings

ROOT = Path(__file__).resolve().parents[2]
SAMPLES = ROOT / "data/processed/historical_samples.jsonl"
FOLDER = ROOT / "data/evaluation/trace_v0"
REPORT = ROOT / "docs/reports/p04-bo-trace-v0.md"

VERSION = "trace-v0"
# Thứ tự chọn: nhãn hiếm trước. Số lượng theo docs: 20 lưng chừng, 30 Không hợp, 50 Hợp.
QUOTA = {"can_nhac": 20, "khong_hop": 30, "hop": 50}
# Một vùng chỉ được gọi là "rõ" khi đúng ít nhất tỷ lệ này trên phần tìm ngưỡng (đề xuất, chưa duyệt).
ZONE_PRECISION = 0.85


def _order(case):
    return hashlib.sha256(f"{case['design_id']}|{case['color_name']}".encode()).hexdigest()


def select(cases, quota):
    """Ưu tiên design đã nằm trong bộ, để phần còn lại cho việc tìm ngưỡng nhiều nhất."""
    picked, designs = [], set()
    for label, count in quota.items():
        pool = sorted((c for c in cases if c["label"] == label), key=_order)
        for _ in range(min(count, len(pool))):
            best = min(pool, key=lambda c: c["design_id"] not in designs)
            pool.remove(best)
            picked.append(best)
            designs.add(best["design_id"])
    return picked


def without_designs(cases, held_out):
    designs = {c["design_id"] for c in held_out}
    return [c for c in cases if c["design_id"] not in designs]


def zone_cut(values, positive, above, precision):
    """Mốc cho vùng rộng nhất (>= mốc nếu above, ngược lại <=) mà tỷ lệ đúng >= precision."""
    pairs = sorted(zip(values, positive, strict=True), key=lambda p: p[0], reverse=above)
    best, hits = None, 0
    for index, (value, hit) in enumerate(pairs):
        hits += hit
        last_of_value = index + 1 == len(pairs) or pairs[index + 1][0] != value
        if last_of_value and hits / (index + 1) >= precision:
            best = value
    return best


def rated_cases():
    rated, _ = ratings.combine_batches(ratings.load_batches())
    # Hợp trong bộ trace lấy từ đơn thật, nên từ phần chấm tay chỉ đưa vào hai nhãn còn lại.
    return [{**pair, "label": verdict, "label_source": "hand_rated"} for pair, verdict in rated]


def sold_cases():
    cases = []
    for line in SAMPLES.read_text(encoding="utf-8").splitlines():
        sample = json.loads(line)
        cases.append({
            "design_id": sample["design_id"], "local_path": sample["files"][0]["local_path"],
            "product_style": sample["product_style"], "color_name": sample["color_name"],
            "color_hex": garment_hex.representative(sample["color_hex"]),
            "label": "hop", "label_source": sample["label_source"],
        })
    return cases


def load_or_create(hand):
    if (FOLDER / "cases.jsonl").exists():
        labels = {r["case_id"]: r for r in map(json.loads, (FOLDER / "labels.jsonl").read_text().splitlines())}
        return [{**c, **labels[c["case_id"]]}
                for c in map(json.loads, (FOLDER / "cases.jsonl").read_text(encoding="utf-8").splitlines())]
    picked = select([c for c in hand if c["label"] != "hop"] + sold_cases(), QUOTA)
    trace = [{**c, "case_id": f"{VERSION}-{n:03d}"} for n, c in enumerate(sorted(picked, key=_order), start=1)]
    FOLDER.mkdir(parents=True, exist_ok=True)
    files = {
        "cases.jsonl": ("case_id", "design_id", "local_path", "product_style", "color_name", "color_hex"),
        "labels.jsonl": ("case_id", "label", "label_source"),
    }
    checksums = {}
    for name, fields in files.items():
        text = "".join(json.dumps({f: c[f] for f in fields}, ensure_ascii=False) + "\n" for c in trace)
        (FOLDER / name).write_text(text, encoding="utf-8")
        checksums[name] = hashlib.sha256(text.encode()).hexdigest()
    manifest = {"version": VERSION, "cases": len(trace), "labels": dict(collections.Counter(c["label"] for c in trace)),
                "sha256": checksums, "approval": None}
    (FOLDER / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return trace


def measured(cases):
    with ProcessPoolExecutor() as pool:
        return [{**case, "metrics": m} for case, m in zip(cases, pool.map(ratings.measure, cases), strict=True)]


def render(trace, development, version):
    dev = [c for c in development if c["label"] != "can_nhac"]
    dev_bad = [c["label"] == "khong_hop" for c in dev]
    binary = [c for c in trace if c["label"] != "can_nhac"]
    def majority(flags):
        return max(sum(flags), len(flags) - sum(flags)) / len(flags)

    lines = [
        f"# P04 — Bộ trace {version} và ngưỡng thử (chưa duyệt)\n",
        f"{len(trace)} cặp cố định ở `data/evaluation/trace_v0/` (không commit): "
        + ", ".join(f"{label} {count}" for label, count in collections.Counter(c["label"] for c in trace).items())
        + ". Hợp lấy từ đơn đã bán; Không hợp và Cân nhắc là **chấm tay**, trên ảnh phẳng.\n",
        f"Ngưỡng tìm trên {len(development)} cặp chấm tay **không chung design** với bộ trace "
        f"(Hợp/Không hợp: {len(dev)}). Lệnh: `python -m training.backtracking.trace_set`.\n",
        "## Một số đo, mốc tìm ngoài bộ trace\n",
        f"Luôn đoán theo nhóm đông hơn đã đúng {majority(dev_bad):.0%} ngoài trace và "
        f"{majority([c['label'] == 'khong_hop' for c in binary]):.0%} trên trace. Cột cuối là số ca Không hợp bắt được.\n",
        "| Số đo | Mốc | Đúng ngoài trace | Đúng trên trace | Hợp (đã bán) đúng | Không hợp đúng |\n|---|---|---|---|---|---|",
    ]
    for name, feature in ratings.FEATURES.items():
        cut = ratings.best_cut([feature(c["metrics"]) for c in dev], dev_bad)
        right = [(c, (cut.sign * feature(c["metrics"]) > cut.sign * cut.value) == (c["label"] == "khong_hop"))
                 for c in binary]
        shares = []
        for label in ("hop", "khong_hop"):
            inside = [ok for c, ok in right if c["label"] == label]
            shares.append(f"{sum(inside)}/{len(inside)}")
        lines.append(f"| {name} | {'>' if cut.sign > 0 else '<'} {cut.value:.2f} | {cut.accuracy:.0%} | "
                     f"{sum(ok for _, ok in right) / len(right):.0%} | {shares[0]} | {shares[1]} |")

    reject = zone_cut([c["metrics"]["lightness_close"] for c in dev], dev_bad, True, ZONE_PRECISION)
    accept = zone_cut([c["metrics"]["submerged"]["20"] for c in dev], [not b for b in dev_bad], False, ZONE_PRECISION)

    def zone(m):
        if reject is not None and m["lightness_close"] >= reject:
            return "rõ Không hợp"
        return "rõ Hợp" if accept is not None and m["submerged"]["20"] <= accept else "ca khó"

    lines += [
        "\n## Ba vùng\n",
        f"Mốc tìm ngoài trace, yêu cầu đúng ≥ {ZONE_PRECISION:.0%}: rõ Không hợp khi gần cùng độ sáng ≥ "
        f"{'—' if reject is None else format(reject, '.0%')}; rõ Hợp khi vùng chìm ΔE < 20 ≤ "
        f"{'—' if accept is None else format(accept, '.0%')}.\n",
        "| Vùng | Số cặp trace | Hợp | Cân nhắc | Không hợp |\n|---|---|---|---|---|",
    ]
    for name in ("rõ Hợp", "ca khó", "rõ Không hợp"):
        inside = collections.Counter(c["label"] for c in trace if zone(c["metrics"]) == name)
        lines.append(f"| {name} | {sum(inside.values())} | {inside['hop']} | {inside['can_nhac']} | {inside['khong_hop']} |")
    return "\n".join(lines) + "\n"


def main():
    hand = rated_cases()
    trace = load_or_create(hand)
    development = without_designs(hand, trace)
    version = json.loads((FOLDER / "manifest.json").read_text(encoding="utf-8"))["version"]
    REPORT.write_text(render(measured(trace), measured(development), version), encoding="utf-8")
    print(f"trace={len(trace)} development={len(development)} metrics={metrics.METRICS_VERSION}")


if __name__ == "__main__":
    main()
