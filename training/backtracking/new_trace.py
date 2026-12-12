"""Bộ test mới trace-v0.5: design chưa từng dùng, màu theo bảng màu chuẩn, người chấm mù theo định nghĩa đã chốt.

Chạy từ gốc repo:
    python -m training.backtracking.new_trace page    # chọn cặp, dựng ảnh và trang chấm data/evaluation/cham_trace_v0.5/

"Chưa từng dùng": design không có trong dữ liệu tìm luật, các bộ trace, trang chấm, kết quả đo nào trong data/evaluation/
và ca chấm tay. Mỗi design một cặp. Cặp chọn theo phần in gần màu áo (gần màu ΔE < 20 hoặc gần cùng độ sáng
|ΔL*| < 15, lấy số lớn hơn) để có nhiều ca dễ chìm: nhóm "nguy" (≥ 50%), "giua" (20–50%), "ro" (< 5%). Trang chấm
không hiện số đo, nhóm hay câu trả lời của ai khác. Số đo chỉ dùng để chọn, không ghi vào pairs.jsonl.
"""

import argparse
import csv
import glob
import hashlib
import json
import re
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from tools.contrast_analysis import exposed
from tools.image_analysis import load_design
from training.backtracking import rating_pairs
from training.datasets import design_store, standard_colors

ROOT = Path(__file__).resolve().parents[2]
VERSION = "trace-v0.5"
FOLDER = ROOT / "data/evaluation/cham_trace_v0.5"
GROUPS = {"nguy": (0.5, 1.01), "giua": (0.2, 0.5), "ro": (0.0, 0.05)}
QUOTA = {"nguy": 55, "giua": 30, "ro": 15}
MAX_PER_HEX = 3
MEASURE_SIDE = 512  # chỉ để chọn cặp, không phải số đo của agent
CLOSE_DELTA_E, CLOSE_LIGHTNESS = 20, 15


def _order(text):
    return hashlib.sha256(text.encode()).hexdigest()


def group_of(close):
    return next((name for name, (low, high) in GROUPS.items() if low <= close < high), None)


def select(candidates, quota, max_per_hex=MAX_PER_HEX):
    """Đủ số mỗi nhóm, mỗi design một lần, mỗi hex tối đa max_per_hex lần; thứ tự cố định theo mã băm, pair_id t5-NNN."""
    ordered = sorted(candidates, key=lambda c: _order(f"{c['design_id']}|{c['color_hex']}"))
    picked, used, per_hex = [], set(), {}
    for name, need in quota.items():
        taken = 0
        for item in ordered:
            if taken == need:
                break
            if (item["design_id"] in used or per_hex.get(item["color_hex"], 0) >= max_per_hex
                    or group_of(item["close"]) != name):
                continue
            picked.append(item)
            used.add(item["design_id"])
            per_hex[item["color_hex"]] = per_hex.get(item["color_hex"], 0) + 1
            taken += 1
    picked.sort(key=lambda c: _order(f"t5|{c['design_id']}|{c['color_hex']}"))
    return [{key: value for key, value in c.items() if key not in ("close", "group")} | {"pair_id": f"t5-{n:03d}"}
            for n, c in enumerate(picked, start=1)]


def used_designs():
    """16 ký tự đầu mã băm của mọi design đã xuất hiện ở dữ liệu đánh giá, ca chấm tay và dữ liệu tìm luật."""
    from training.backtracking import rule_v4_2

    files = [path for pattern in ("**/*.jsonl", "**/*.json", "**/*.csv")
             for path in glob.glob(str(ROOT / "data/evaluation" / pattern), recursive=True)]
    files.append(str(ROOT / "data/processed/hand_labelled_samples.jsonl"))
    found = set()
    for path in files:
        text = Path(path).read_text(encoding="utf-8", errors="ignore")
        found |= {sha[:16] for sha in re.findall(r"[0-9a-f]{64}", text)}
        found |= set(re.findall(r'"design_id": "([0-9a-f]{16})"', text))
    return found | {case["design"][:16] for case in rule_v4_2.load_cases()}


def free_designs():
    used = used_designs()
    with (ROOT / "data/processed/design_sources.csv").open(encoding="utf-8") as handle:
        shas = [row["sha256"] for row in csv.DictReader(handle)]
    return sorted({sha for sha in shas if sha[:16] not in used})


def colours():
    """Mỗi hex chuẩn một lần, kèm mã kiểu áo và tên màu đầu tiên có hex đó."""
    seen = {}
    for code, names in standard_colors.load().items():
        for name, value in names.items():
            seen.setdefault(value, (code, name))
    return [(value, code, name) for value, (code, name) in seen.items()]


def _measure(job):
    sha, palette = job
    local_path = f"data/designs/{sha}.png"
    try:
        rgba = load_design.load_rgba(design_store.ensure(ROOT / local_path), max_side=MEASURE_SIDE)
    except ValueError:
        return []  # không tải được design: bỏ qua
    return [{"design_id": sha[:16], "local_path": local_path, "product_style": code, "color_name": name,
             "color_hex": value,
             "close": max(exposed.submerged_share(rgba, value, CLOSE_DELTA_E),
                          exposed.submerged_share(rgba, value, CLOSE_LIGHTNESS, "lightness"))}
            for value, code, name in palette]


def page(folder=FOLDER):
    if (folder / "pairs.jsonl").exists():
        raise SystemExit(f"Đã có {folder}; không tạo lại để câu trả lời không lệch cặp.")
    designs, palette = free_designs(), colours()
    with ProcessPoolExecutor() as pool:
        candidates = [c for found in pool.map(_measure, [(sha, palette) for sha in designs]) for c in found]
    pairs = select(candidates, QUOTA)
    (folder / "images").mkdir(parents=True, exist_ok=True)
    for pair in pairs:
        rating_pairs.render_image(pair, folder)
    (folder / "pairs.jsonl").write_text("".join(json.dumps(p, ensure_ascii=False) + "\n" for p in pairs),
                                        encoding="utf-8")
    (folder / "index.html").write_text(rating_pairs.render_page(pairs, "cham_trace_v0_5"), encoding="utf-8")
    measured = len({c["design_id"] for c in candidates})
    print(f"design chưa dùng {len(designs)}, đo được {measured}, hex {len(palette)}, cặp {len(pairs)} → "
          f"{folder / 'index.html'}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("page",))
    parser.parse_args()
    page()


if __name__ == "__main__":
    main()
