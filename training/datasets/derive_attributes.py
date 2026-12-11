"""Điền tone màu áo và kiểu in cho bộ ca đã đo (147 Hợp, 61 chấm tay). Quy tắc: docs/data/nguon-du-lieu.md.

Chạy từ gốc repo: python -m training.datasets.derive_attributes
- color_tone: tone màu áo tính từ hex chuẩn, theo loại áo × màu của ca (hex_table.tone).
- Kiểu in: mockup có in trên tay áo thì DTF; lấy từ cột mockup_check của ca_hop.csv. Còn lại là DTG
  (hệ thống chỉ đẩy DTG cho mặt trước và sau). Team mặc định dragon.
Phải chạy lại sau build_hop_samples.py hoặc export_hand_labels.py. Không in URL.
"""

import json
import sys
from pathlib import Path

from training.datasets import design_store

ROOT = Path(__file__).resolve().parents[2]
SAMPLES = ROOT / "data/processed/historical_samples.jsonl"
HAND = ROOT / "data/processed/hand_labelled_samples.jsonl"
TEAM = "dragon"


def apply(samples, tone, sleeves):
    """tone(loại áo, màu) → tone màu áo."""
    result = []
    for sample in samples:
        row = {**sample, "color_tone": tone(sample["product_style"], sample["color_name"]), "design_tone": None}
        row.pop("design_tone_source", None)
        row.pop("tone_file_name", None)
        sleeve = sample["design_id"] in sleeves
        row |= {"team": TEAM, "print_method": "DTF" if sleeve else "DTG",
                "print_method_source": "sleeve_mockup" if sleeve else "default_front_back"}
        result.append(row)
    return result


def write_jsonl(path, rows):
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def main():
    sys.path.insert(0, str(Path(__file__).parent))
    import hex_table

    from training.datasets import build_case_list  # import ở đây để tránh vòng

    samples = [json.loads(x) for x in SAMPLES.read_text(encoding="utf-8").splitlines()]
    sources = design_store.load_sources()
    urls = {s["design_id"]: sources[s["files"][0]["sha256"]] for s in samples}
    sleeve_keys = build_case_list.mockup_results(build_case_list.read_cases())[0]
    sleeves = {key for key, url in urls.items() if build_case_list.design_key(url) in sleeve_keys}

    updated = apply(samples, hex_table.tone, sleeves)
    write_jsonl(SAMPLES, updated)
    hand = apply([json.loads(x) for x in HAND.read_text(encoding="utf-8").splitlines()], hex_table.tone, sleeves)
    write_jsonl(HAND, hand)

    for name, rows in (("Hợp", updated), ("Không hợp", hand)):
        tone = {t: sum(r["color_tone"] == t for r in rows) for t in ("all", "dark", "light")}
        print(f"{name}: {len(rows)} ca | tone màu áo {tone} | DTF {sum(r['print_method'] == 'DTF' for r in rows)}")


if __name__ == "__main__":
    main()
