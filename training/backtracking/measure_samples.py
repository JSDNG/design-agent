"""Đo mọi ca trong historical_samples.jsonl và tóm tắt phân bố.

Chạy từ gốc repo: python -m training.backtracking.measure_samples
"""

import collections
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from tools.contrast_analysis import metrics
from tools.image_analysis import load_design
from training.datasets import design_store

ROOT = Path(__file__).resolve().parents[2]
SAMPLES = ROOT / "data/processed/historical_samples.jsonl"
OUT = ROOT / "data/processed/metrics_hop.jsonl"
REPORT = ROOT / "docs/reports/p03-so-do-ca-hop.md"

KEY = "10"  # mốc ΔE dùng cho các bảng chi tiết; không phải ngưỡng quyết định
SOLID_BBOX = 0.95
CHECK_LIMIT = 10


def measure(sample):
    rgba = load_design.load_rgba(design_store.ensure(ROOT / sample["files"][0]["local_path"]))
    return {
        "sample_id": sample["sample_id"],
        "product_style": sample["product_style"],
        "color_name": sample["color_name"],
        "label": sample["label"],
        "metrics_version": metrics.METRICS_VERSION,
        "design": metrics.describe(rgba),
        "hexes": [metrics.on_shirt(rgba, value) for value in sample["color_hex"]],
    }


def submerged_range(row, threshold):
    """(ít chìm nhất, chìm nhiều nhất) giữa các hex của màu; cách gộp chưa chốt (Q06)."""
    values = [h["submerged"][threshold] for h in row["hexes"]]
    return min(values), max(values)


def percentiles(values):
    return " | ".join(f"{100 * np.percentile(values, p):.0f}" for p in (25, 50, 75, 90))


def render(rows):
    lines = [
        "# P03 — Số đo trên ca Hợp (chưa nghiệm thu)\n",
        f"{len(rows)} ca, phiên bản đo `{metrics.METRICS_VERSION}`. Lệnh: `python -m training.backtracking.measure_samples`. "
        "Số đo từng ca: `data/processed/metrics_hop.jsonl` (không commit).\n",
        "**Vùng chìm** = % diện tích in có ΔE2000 so với màu áo dưới một mốc. Các mốc chỉ để khảo sát, "
        "**chưa phải ngưỡng**. Không có ca Không hợp nên chưa kết luận được ngưỡng.\n",
        "## Phân bố vùng chìm (% diện tích in)\n",
        "Màu có nhiều hex: tính cả hex thuận lợi nhất và bất lợi nhất.\n",
        "| Mốc ΔE | Hex | 25% số ca ≤ | 50% ≤ | 75% ≤ | 90% ≤ |\n|---|---|---|---|---|---|",
    ]
    for threshold in map(str, metrics.THRESHOLDS):
        for index, name in enumerate(("thuận lợi nhất", "bất lợi nhất")):
            values = [submerged_range(r, threshold)[index] for r in rows]
            lines.append(f"| < {threshold} | {name} | {percentiles(values)} |")

    lines += [f"\n## Theo loại áo (ΔE < {KEY}, hex thuận lợi nhất)\n",
              "| Loại áo | Số ca | 25% ≤ | 50% ≤ | 75% ≤ | 90% ≤ |\n|---|---|---|---|---|---|"]
    styles = collections.defaultdict(list)
    for row in rows:
        styles[row["product_style"]].append(submerged_range(row, KEY)[0])
    lines += [f"| {style} | {len(values)} | {percentiles(values)} |" for style, values in sorted(styles.items())]

    ranges = [submerged_range(r, KEY) for r in rows]
    unstable = sum(high - low >= 0.2 for low, high in ranges)
    solid = sum(r["design"]["opaque_bbox_ratio"] >= SOLID_BBOX for r in rows)
    lines += [
        "\n## Đáng chú ý\n",
        f"- Ca đã bán nhưng hơn nửa diện tích chìm (ΔE < {KEY}, mọi hex): {sum(low > 0.5 for low, _ in ranges)}.",
        f"- Ca mà chọn hex khác làm vùng chìm lệch từ 20 điểm phần trăm: {unstable}.",
        f"- Ca có phần đục phủ từ {SOLID_BBOX:.0%} khung bao design (dấu hiệu nền đặc, chưa chắc là lỗi): {solid}.",
        f"\n## {CHECK_LIMIT} ca chìm nhiều nhất, nên xem bằng mắt\n",
        f"| Ca | Loại áo | Màu | Vùng chìm ΔE < {KEY} (%) |\n|---|---|---|---|",
    ]
    for row in sorted(rows, key=lambda r: -submerged_range(r, KEY)[0])[:CHECK_LIMIT]:
        low, high = submerged_range(row, KEY)
        lines.append(f"| {row['sample_id']} | {row['product_style']} | {row['color_name']} | {100 * low:.0f}–{100 * high:.0f} |")
    return "\n".join(lines) + "\n"


def main():
    samples = [json.loads(line) for line in SAMPLES.read_text(encoding="utf-8").splitlines()]
    with ProcessPoolExecutor() as pool:
        rows = list(pool.map(measure, samples))
    OUT.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    REPORT.write_text(render(rows), encoding="utf-8")
    print(f"measured={len(rows)}")


if __name__ == "__main__":
    main()
