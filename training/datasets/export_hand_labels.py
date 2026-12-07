"""Xuất các cặp chấm tay "Không hợp" thành data/processed/hand_labelled_samples.jsonl.

Chạy từ gốc repo: python -m training.datasets.export_hand_labels
Tách khỏi historical_samples.jsonl vì nguồn nhãn khác (chấm tay, không phải đơn hàng).
"""

import json
from pathlib import Path

from training.backtracking import analyze_ratings

OUT = Path(__file__).resolve().parents[2] / "data/processed/hand_labelled_samples.jsonl"


def to_samples(rated):
    rejected = [pair for pair, verdict in rated if verdict == "khong_hop"]
    return [{
        "sample_id": f"hand-v0-{number:04d}",
        "design_id": pair["design_id"],
        "files": [{"side": "front", "local_path": pair["local_path"]}],
        "product_style": pair["product_style"],
        "color_name": pair["color_name"],
        "color_hex": [pair["color_hex"]],
        "label": "khong_hop",
        "label_source": "hand_rated",
    } for number, pair in enumerate(rejected, start=1)]


def main():
    rated, _ = analyze_ratings.combine_batches(analyze_ratings.load_batches())
    samples = to_samples(rated)
    OUT.write_text("".join(json.dumps(s, ensure_ascii=False) + "\n" for s in samples), encoding="utf-8")
    print(f"samples={len(samples)} designs={len({s['design_id'] for s in samples})}")


if __name__ == "__main__":
    main()
