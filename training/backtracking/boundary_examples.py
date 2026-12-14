"""Ảnh mẫu cho hai ranh giới nhãn chưa rõ, để anh Tân chốt trước bộ test kế tiếp.

Chạy từ gốc repo:
    python -m training.backtracking.boundary_examples page      # ghi data/evaluation/ranh_gioi/
    python -m training.backtracking.boundary_examples summary   # sau khi có ranh_gioi/answers.csv

Trên trace-v0.5, người chấm tay và Fable lệch nhau chủ yếu ở hai kiểu ca (kappa 0,31, nhóm dễ chìm chỉ khớp 51%):
- nhat_tren_sang: chữ hoặc hình trắng, kem, hoạ tiết nhạt trên áo sáng; gần cùng độ sáng với áo nhưng có thể vẫn đọc được.
- hoa_tiet_tren_mau: hoạ tiết (da báo), tranh hoặc ảnh nhiều màu trên áo màu hoặc áo tối.
Ảnh lấy từ dữ liệu tìm luật, không design nào của bộ test (label_examples.candidates), không trùng design ảnh mẫu đã
duyệt (vi_du_nhan). Mỗi kiểu PER_KIND ảnh, trộn nhãn người hiện có (Hợp, Không hợp, Cân nhắc) để thấy ranh giới. Trang
không hiện nhãn cũ: người chốt chọn nhãn và ghi lý do; summary đối chiếu với nhãn cũ.
"""

import argparse
import collections
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / "data/evaluation/ranh_gioi"
PER_KIND = 5
KINDS = {
    "nhat_tren_sang": "Chữ hoặc hình trắng, kem, hoạ tiết nhạt trên áo sáng: gần cùng độ sáng với áo. Đọc được khi nhìn "
                      "lướt thì Hợp, hay vẫn là Không hợp?",
    "hoa_tiet_tren_mau": "Hoạ tiết, tranh hoặc ảnh nhiều màu trên áo màu hoặc áo tối, có mảng gần màu áo. Nhận ra ngay "
                         "thì Hợp, hay phần lẫn vào áo làm design Không hợp?",
}
# Ngưỡng chỉ để chọn ảnh mẫu, không phải luật.
LIGHT_SHIRT = 70          # L* của áo từ mốc này là áo sáng (như standard_colors.LIGHT_MIN)
PALE_CLOSE = 0.35         # phần in gần cùng độ sáng với áo (|ΔL*| < 15)
COLOURFUL = 0.35          # phần in có màu đậm (bão hoà)
COLOUR_CLOSE = (0.10, 0.60)  # phần in gần màu áo (ΔE < 20): có mảng lẫn nhưng không chìm hết
MAX_MOCKUP_DELTA = 5      # màu áo ca gốc lệch mockup quá mốc này thì bỏ (ảnh không đúng màu đã chấm)
LABEL_ORDER = ("khong_hop", "hop", "can_nhac")
NAMES = {"hop": "Hợp", "can_nhac": "Cân nhắc", "khong_hop": "Không hợp"}


def colourful_share(rgba, saturation=0.35, value=0.25):
    """Phần pixel in (alpha > 0) có màu đậm: bão hoà HSV ≥ saturation và độ sáng ≥ value."""
    printed = rgba[..., 3] > 0
    if not printed.any():
        return 0.0
    rgb = rgba[..., :3].astype(float) / 255
    high, low = rgb.max(axis=-1), rgb.min(axis=-1)
    sat = np.where(high > 0, (high - low) / np.where(high > 0, high, 1), 0)
    return float(((sat >= saturation) & (high >= value) & printed).sum() / printed.sum())


def kind_of(row):
    if row["shirt_lightness"] >= LIGHT_SHIRT and row["light_close"] >= PALE_CLOSE and row["de_close"] >= 0.10:
        return "nhat_tren_sang"
    low, high = COLOUR_CLOSE
    if row["shirt_lightness"] < LIGHT_SHIRT and row["colourful"] >= COLOURFUL and low <= row["de_close"] <= high:
        return "hoa_tiet_tren_mau"
    return None


def _order(text):
    return hashlib.sha256(f"ranh-gioi|{text}".encode()).hexdigest()


def pick(rows, per_kind=PER_KIND, max_per_color=2):
    """{kiểu: [ca]}: luân phiên nhãn người theo LABEL_ORDER, mỗi design một lần, mỗi màu tối đa max_per_color."""
    picked = {kind: [] for kind in KINDS}
    used = set()
    for kind in KINDS:
        pools = {label: sorted((r for r in rows if kind_of(r) == kind and r["label"] == label
                                and r["mockup_delta"] <= MAX_MOCKUP_DELTA), key=lambda r: _order(r["case_id"]))
                 for label in LABEL_ORDER}
        colors = collections.Counter()
        while len(picked[kind]) < per_kind and any(pools.values()):
            for label in LABEL_ORDER:
                if len(picked[kind]) >= per_kind:
                    break
                while pools[label]:
                    row = pools[label].pop(0)
                    if row["design"] in used or colors[row["color_name"]] >= max_per_color:
                        continue
                    picked[kind].append(row)
                    used.add(row["design"])
                    colors[row["color_name"]] += 1
                    break
    return picked


def _measure(job):
    from tools.color_analysis import garment_hex
    from tools.contrast_analysis import exposed
    from tools.image_analysis import load_design
    from training.datasets import design_store

    candidate = job
    rgba = load_design.load_rgba(design_store.ensure(ROOT / "data/designs" / f"{candidate['design']}.png"),
                                 max_side=512)
    return {**candidate, "shirt_lightness": garment_hex.lightness(candidate["hex"]),
            "light_close": exposed.submerged_share(rgba, candidate["hex"], 15, "lightness"),
            "de_close": exposed.submerged_share(rgba, candidate["hex"], 20), "colourful": colourful_share(rgba)}


def page(folder=FOLDER):
    from training.backtracking import label_examples, rating_pairs
    from training.datasets import design_store, standard_mockups

    if (folder / "pairs.jsonl").exists():
        raise SystemExit(f"Đã có {folder}; không tạo lại để câu trả lời không lệch ca.")
    shown = {json.loads(line)["case_id"] for line in (label_examples.FOLDER / "pairs.jsonl").read_text(
        encoding="utf-8").splitlines()}
    shown_designs = {c.design for c in label_examples.candidates() if c.case_id in shown}
    jobs = [{"case_id": c.case_id, "design": c.design, "label": c.label, "product_style": c.product_style,
             "color_name": c.color_name, "hex": c.hex, "mockup_delta": c.mockup_delta}
            for c in label_examples.candidates() if c.design not in shown_designs]
    with ProcessPoolExecutor() as pool:
        rows = list(pool.map(_measure, jobs))
    picked = pick(rows)
    table = standard_mockups.rows()
    pairs = []
    for kind, group in picked.items():
        for n, row in enumerate(group, start=1):
            pair_id = f"{kind}-{n}"
            standard_mockups.compose(design_store.ensure(ROOT / "data/designs" / f"{row['design']}.png"),
                                     row["color_name"], folder / "images" / f"{pair_id}.png", table=table)
            pairs.append({"pair_id": pair_id, "kind": kind, "case_id": row["case_id"], "label": row["label"],
                          "product_style": row["product_style"], "color_name": row["color_name"],
                          "hint": KINDS[kind]})
    (folder / "pairs.jsonl").write_text("".join(json.dumps(p, ensure_ascii=False) + "\n" for p in pairs),
                                        encoding="utf-8")
    (folder / "index.html").write_text(rating_pairs.render_page(pairs, "ranh_gioi"), encoding="utf-8")
    counts = {kind: dict(collections.Counter(r["label"] for r in group)) for kind, group in picked.items()}
    print(f"{len(pairs)} ảnh {counts} → {folder / 'index.html'}")


def summarize(pairs, answers):
    """Dòng báo cáo: mỗi ảnh nhãn người chốt so với nhãn cũ, theo kiểu."""
    lines = []
    for kind in KINDS:
        group = [p for p in pairs if p["kind"] == kind]
        same = sum(answers.get(p["pair_id"]) == p["label"] for p in group if p["pair_id"] in answers)
        lines.append(f"{kind}: chốt {sum(p['pair_id'] in answers for p in group)}/{len(group)}, giống nhãn cũ {same}")
        for p in group:
            if p["pair_id"] in answers:
                lines.append(f"  {p['pair_id']} {p['case_id']} {p['color_name']}: cũ {NAMES[p['label']]}, "
                             f"chốt {NAMES[answers[p['pair_id']]]}")
    return lines


def summary(folder=FOLDER):
    from training.backtracking import analyze_ratings

    pairs = [json.loads(line) for line in (folder / "pairs.jsonl").read_text(encoding="utf-8").splitlines()]
    answers = analyze_ratings.parse_answers((folder / "answers.csv").read_text(encoding="utf-8"))
    print("\n".join(summarize(pairs, answers)))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("page", "summary"))
    {"page": page, "summary": summary}[parser.parse_args().command]()


if __name__ == "__main__":
    main()
