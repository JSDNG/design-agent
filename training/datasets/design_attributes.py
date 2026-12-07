"""Điền tay tone designer khai và kiểu in cho từng design trong bộ ca lịch sử.

Chạy từ gốc repo:
    python -m training.datasets.design_attributes page              # tạo trang data/annotations/index.html
    python -m training.datasets.design_attributes apply <file.csv>  # ghép file trang đã xuất vào bộ dữ liệu
"""

import argparse
import csv
import io
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image

from tools.image_analysis import load_design

ROOT = Path(__file__).resolve().parents[2]
SAMPLES = ROOT / "data/processed/historical_samples.jsonl"
FOLDER = ROOT / "data/annotations"
SAVED = FOLDER / "design_attributes.csv"
# Tone do AI ước lượng, giữ riêng để phân biệt với giá trị người điền.
ESTIMATES = FOLDER / "design_tone_ai.csv"
TEMPLATE = Path(__file__).with_name("design_attributes.html")

# Theo docs/02-data-contracts.md
CHOICES = {"design_tone": ("light", "dark", "all"), "print_method": ("DTG", "DTF")}
COLUMNS = ["design_id", *CHOICES]
THUMB_SIDE = 480


def parse_csv(text):
    """{design_id: {design_tone, print_method}}; ô trống là None."""
    reader = csv.DictReader(io.StringIO(text.lstrip("﻿")))
    if reader.fieldnames != COLUMNS:
        raise ValueError(f"File cần đúng các cột: {', '.join(COLUMNS)}")
    values = {}
    for row in reader:
        entry = {field: (row[field] or "").strip() or None for field in CHOICES}
        for field, value in entry.items():
            if value is not None and value not in CHOICES[field]:
                raise ValueError(f"{row['design_id']}: {field}={value!r}, chỉ nhận {', '.join(CHOICES[field])}")
        values[row["design_id"]] = entry
    return values


def to_csv(values):
    out = io.StringIO()
    writer = csv.DictWriter(out, COLUMNS, lineterminator="\n")
    writer.writeheader()
    writer.writerows({"design_id": key, **entry} for key, entry in sorted(values.items()))
    return out.getvalue()


def combine(saved, new):
    """Giá trị mới ghi đè; ô trống trong file mới không xoá câu trả lời cũ."""
    result = dict(saved)
    for key, entry in new.items():
        old = saved.get(key, {})
        result[key] = {field: entry[field] or old.get(field) for field in CHOICES}
    return result


def merge(samples, values, estimates=None):
    merged = []
    for sample in samples:
        key = sample["design_id"]
        row = {**sample, **{f: v for f, v in values.get(key, {}).items() if v}}
        if row["design_tone"]:
            estimate = (estimates or {}).get(key, {}).get("design_tone")
            row["design_tone_source"] = "ai_estimate" if row["design_tone"] == estimate else "manual"
        merged.append(row)
    return merged


def load_saved(path=SAVED):
    return parse_csv(path.read_text(encoding="utf-8")) if path.exists() else {}


def render_page(design_ids, saved):
    data = {"designs": design_ids, "saved": saved, "choices": CHOICES, "columns": COLUMNS}
    return TEMPLATE.read_text(encoding="utf-8").replace("__DATA__", json.dumps(data, ensure_ascii=False))


def load_samples():
    return [json.loads(line) for line in SAMPLES.read_text(encoding="utf-8").splitlines()]


def make_thumbnail(sample):
    target = FOLDER / "thumbs" / f"{sample['design_id']}.png"
    if target.exists():
        return
    rgba = load_design.load_rgba(ROOT / sample["files"][0]["local_path"], max_side=THUMB_SIDE)
    image = Image.fromarray(rgba)
    image.crop(image.getchannel("A").getbbox()).save(target)


def build_page():
    designs = {sample["design_id"]: sample for sample in load_samples()}
    (FOLDER / "thumbs").mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor() as pool:
        list(pool.map(make_thumbnail, designs.values()))
    (FOLDER / "index.html").write_text(render_page(list(designs), load_saved()), encoding="utf-8")
    print(f"designs={len(designs)} page={FOLDER / 'index.html'}")


def apply_file(path):
    new = parse_csv(path.read_text(encoding="utf-8"))
    samples = load_samples()
    unknown = set(new) - {sample["design_id"] for sample in samples}
    if len(unknown) == len(new):
        raise ValueError("Không design_id nào trong file khớp bộ dữ liệu")
    values = combine(load_saved(), new)
    FOLDER.mkdir(parents=True, exist_ok=True)
    SAVED.write_text(to_csv(values), encoding="utf-8")
    merged = merge(samples, values, load_saved(ESTIMATES))
    SAMPLES.write_text("".join(json.dumps(s, ensure_ascii=False) + "\n" for s in merged), encoding="utf-8")
    filled = {field: sum(s[field] is not None for s in merged) for field in CHOICES}
    print(f"samples={len(merged)} filled={filled} ignored={len(unknown)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("page")
    commands.add_parser("apply").add_argument("file", type=Path)
    args = parser.parse_args()
    try:
        build_page() if args.command == "page" else apply_file(args.file)
    except (ValueError, OSError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
