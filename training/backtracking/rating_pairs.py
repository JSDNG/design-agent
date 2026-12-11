"""Tạo cặp design × màu áo để người chấm Hợp / Cân nhắc / Không hợp (nhãn nháp, không thay dữ liệu thật).

Chạy từ gốc repo:
    python -m training.backtracking.rating_pairs                                  # đợt 1
    python -m training.backtracking.rating_pairs --batch 2 --repeat p068 p063     # đợt sau, trộn cặp cũ
Mở index.html trong thư mục đợt. Số đo chỉ nằm trong pairs.jsonl, không đưa vào trang.
"""

import argparse
import collections
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image

from tools.color_analysis import garment_hex
from tools.contrast_analysis import metrics
from tools.image_analysis import load_design
from training.backtracking.analyze_ratings import parse_answers
from training.datasets import hex_table, popular_scope
from training.datasets import design_store

ROOT = Path(__file__).resolve().parents[2]
SAMPLES = ROOT / "data/processed/historical_samples.jsonl"
FOLDER = ROOT / "data/evaluation/rating"
TEMPLATE = Path(__file__).with_name("rating_pairs.html")

# Các khoảng vùng chìm (ΔE < 20) chỉ để lấy mẫu đa dạng, không phải ngưỡng kết luận.
BIN_THRESHOLD = "20"
BINS = {"high": (0.5, 1.01), "mid": (0.2, 0.5), "low": (0.0, 0.05)}
QUOTA = {"high": 40, "mid": 24, "low": 16}
# Đợt sau: cặp mới cộng cặp cũ chấm lại để đo độ ổn định.
NEXT_QUOTA = {"high": 30, "mid": 22, "low": 12}
REPEATS = 16
IMAGE_SIDE = 640
MARGIN = 40


def bin_of(candidate):
    ratio = candidate["metrics"]["submerged"][BIN_THRESHOLD]
    return next((name for name, (low, high) in BINS.items() if low <= ratio < high), None)


def _order(candidate):
    return hashlib.sha256(f"{candidate['design_id']}|{candidate['color_name']}".encode()).hexdigest()


def select(candidates, quota):
    """Đủ số lượng mỗi khoảng, mỗi design một lần, ưu tiên (kiểu áo, màu) ít được chọn."""
    pools = collections.defaultdict(list)
    for item in sorted(candidates, key=_order):
        pools[bin_of(item)].append(item)

    picked, used, colors = [], set(), collections.Counter()
    remaining = dict(quota)
    while any(remaining.values()):
        for name in sorted(remaining):
            if not remaining[name]:
                continue
            pool = [c for c in pools[name] if c["design_id"] not in used]
            if not pool:
                remaining[name] = 0
                continue
            best = min(pool, key=lambda c: colors[c["product_style"], c["color_name"]])
            picked.append(best)
            used.add(best["design_id"])
            colors[best["product_style"], best["color_name"]] += 1
            remaining[name] -= 1
    # Trộn lại để thứ tự không lộ khoảng.
    return sorted(picked, key=lambda c: _order(c)[::-1])


def batch_folder(batch):
    return FOLDER if batch == 1 else FOLDER / f"batch-{batch}"


def exclude(candidates, previous):
    seen = {(p["design_id"], p["color_name"]) for p in previous}
    return [c for c in candidates if (c["design_id"], c["color_name"]) not in seen]


def pick_repeats(previous, answers, requested, total):
    """Cặp được yêu cầu trước, rồi luân phiên Hợp / Không hợp đã chấm."""
    by_id = {p["pair_id"]: p for p in previous}
    picked = [by_id[pair_id] for pair_id in requested]
    pools = [[p for p in sorted(previous, key=_order) if answers.get(p["pair_id"]) == verdict and p not in picked]
             for verdict in ("hop", "khong_hop")]
    turn = 0
    while len(picked) < total and any(pools):
        if pools[turn % 2]:
            picked.append(pools[turn % 2].pop(0))
        turn += 1
    return picked


def load_pairs(folder):
    return [json.loads(line) for line in (folder / "pairs.jsonl").read_text(encoding="utf-8").splitlines()]


def render_page(pairs, batch):
    shown = [{"id": p["pair_id"], "style": p["product_style"], "color": p["color_name"]}
             | ({"hint": p["hint"]} if p.get("hint") else {}) for p in pairs]
    name = "rating_pairs.csv" if batch == 1 else f"rating_pairs_{batch}.csv"
    # Mỗi đợt một chỗ lưu riêng trong trình duyệt, để trang chấm lại cùng mã cặp không hiện sẵn câu trả lời cũ.
    store = "rating-pairs" if batch == 1 else f"rating-pairs-{batch}"
    page = TEMPLATE.read_text(encoding="utf-8").replace("__FILE__", name).replace("__STORE__", store)
    return page.replace("__DATA__", json.dumps(shown, ensure_ascii=False))


def measure_design(job):
    """Đo một design trên mọi màu chưa phải màu đã bán của ca gốc."""
    sample, colors = job
    rgba = load_design.load_rgba(design_store.ensure(ROOT / sample["files"][0]["local_path"]))
    return [{
        "design_id": sample["design_id"],
        "local_path": sample["files"][0]["local_path"],
        "product_style": sample["product_style"],
        "color_name": name,
        "color_hex": value,
        "metrics": metrics.on_shirt(rgba, value),
    } for name, value in colors]


def render_image(pair, folder):
    """Design đặt trên đúng màu áo dùng để đo."""
    source = design_store.ensure(ROOT / pair["local_path"])
    design = Image.fromarray(load_design.load_rgba(source, max_side=IMAGE_SIDE - 2 * MARGIN))
    design = design.crop(design.getchannel("A").getbbox())
    shirt = Image.new("RGBA", (IMAGE_SIDE, IMAGE_SIDE), pair["color_hex"])
    shirt.alpha_composite(design, ((IMAGE_SIDE - design.width) // 2, (IMAGE_SIDE - design.height) // 2))
    shirt.convert("RGB").save(folder / "images" / f"{pair['pair_id']}.png")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--batch", type=int, default=1)
    parser.add_argument("--repeat", nargs="*", default=[], help="pair_id đợt trước cần chấm lại")
    args = parser.parse_args()
    folder = batch_folder(args.batch)
    if (folder / "pairs.jsonl").exists():
        raise SystemExit(f"Đã có {folder / 'pairs.jsonl'}; không tạo lại để câu trả lời không lệch cặp.")

    previous, answers = [], {}
    for batch in range(1, args.batch):
        previous += load_pairs(batch_folder(batch))
        answers |= parse_answers((batch_folder(batch) / "answers.csv").read_text(encoding="utf-8"))

    samples = [json.loads(line) for line in SAMPLES.read_text(encoding="utf-8").splitlines()]
    scope = popular_scope.load_scope()
    jobs = [(sample, [(color, garment_hex.representative(hex_table.hexes(style, color))) for style, color in sorted(scope)
                      if style == sample["product_style"] and color != sample["color_name"]
                      and hex_table.hexes(style, color)])
            for sample in samples]

    with ProcessPoolExecutor() as pool:
        candidates = [c for found in pool.map(measure_design, jobs) for c in found]
        chosen = select(exclude(candidates, previous), QUOTA if args.batch == 1 else NEXT_QUOTA)
        if previous:
            repeats = pick_repeats(previous, answers, args.repeat, REPEATS)
            chosen += [{**p, "repeat_of": p["pair_id"]} for p in repeats]
            chosen.sort(key=lambda c: _order(c)[::-1])
        prefix = "p" if args.batch == 1 else f"b{args.batch}-"
        pairs = [{**pair, "pair_id": f"{prefix}{number:03d}"} for number, pair in enumerate(chosen, start=1)]
        (folder / "images").mkdir(parents=True, exist_ok=True)
        list(pool.map(render_image, pairs, [folder] * len(pairs)))

    (folder / "pairs.jsonl").write_text(
        "".join(json.dumps(p, ensure_ascii=False) + "\n" for p in pairs), encoding="utf-8")
    (folder / "index.html").write_text(render_page(pairs, args.batch), encoding="utf-8")
    repeated = sum("repeat_of" in p for p in pairs)
    print(f"pairs={len(pairs)} new={len(pairs) - repeated} repeated={repeated} page={folder / 'index.html'}")


if __name__ == "__main__":
    main()
