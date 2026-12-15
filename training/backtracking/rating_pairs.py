"""Trang chấm cặp design × màu áo (Hợp / Cân nhắc / Không hợp) dùng chung cho các đợt chấm.

Ảnh của trang do lệnh của từng đợt dựng sẵn trong images/ (design trên mockup trơn); trang chỉ hiện mã cặp, kiểu áo,
màu và gợi ý nếu có, không hiện số đo. Lệnh dựng đợt chấm trên ảnh ghép phẳng đã bỏ khi agent chỉ còn dùng mockup trơn.
"""

import json
from pathlib import Path

TEMPLATE = Path(__file__).with_name("rating_pairs.html")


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
