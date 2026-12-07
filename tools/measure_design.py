"""Nhập tay một design: đo và áp luật nháp (Bước A). Ngưỡng chưa duyệt.

Chạy từ gốc repo:
    python -m tools.measure_design --design a.png --style Hoodie --color BLACK --color WHITE
"""

import argparse
import hashlib
import json
from pathlib import Path

from agents.color_classifier import decision
from tools.contrast_analysis import metrics
from tools.image_analysis import load_design
from training.datasets import hex_table, popular_scope

OUT_DIR = Path(__file__).resolve().parents[1] / "data/evaluation/manual"


def run(design, style, colors, scope, references):
    names = [color.upper().strip() for color in colors]
    for name in names:
        if (style, name) not in scope:
            raise ValueError(f"{name} không có trong bảng bán chạy của {style}")
        if not references.get(name):
            raise ValueError(f"{name} chưa có mã hex")
    digest = hashlib.sha256(Path(design).read_bytes()).hexdigest()
    rgba = load_design.load_rgba(design)
    rules = decision.load_rules()
    return {
        "design_id": digest[:16],
        "design_sha256": digest,
        "metrics_version": metrics.METRICS_VERSION,
        "product_style": style,
        "design": metrics.describe(rgba),
        "colors": [{"name": name, "hexes": [metrics.on_shirt(rgba, value) for value in references[name]],
                    "result": decision.classify(rgba, name, references[name], rules)}
                   for name in names],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--design", required=True, type=Path, help="PNG đem in")
    parser.add_argument("--style", required=True, help="Sweatshirt | Comfort Colors Tee | Hoodie | T-Shirt | Youth")
    parser.add_argument("--color", required=True, action="append", help="tên màu, lặp lại được")
    parser.add_argument("--side", default="front", choices=("front", "back"))
    parser.add_argument("--print-method", choices=("DTG", "DTF"))
    parser.add_argument("--tone", choices=("light", "dark", "all"))
    parser.add_argument("--mockup", type=Path)
    parser.add_argument("--verdict", choices=("hop", "can_nhac", "khong_hop"), help="đánh giá của người thử")
    parser.add_argument("--note", help="lý do ngắn của người thử")
    args = parser.parse_args()

    try:
        result = run(args.design, args.style, args.color, popular_scope.load_scope(), hex_table.load())
    except (ValueError, OSError) as error:
        parser.error(str(error))
    # Thông tin người nhập chỉ để đối chiếu, không tham gia phép đo.
    result["input"] = {"side": args.side, "print_method": args.print_method, "design_tone": args.tone,
                       "mockup": args.mockup.name if args.mockup else None}
    result["human"] = {"verdict": args.verdict, "note": args.note}

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = OUT_DIR / f"{result['design_id']}-{args.style.replace(' ', '_')}.json"
    text = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    out.write_text(text, encoding="utf-8")
    print(text + f"Đã lưu: {out}")


if __name__ == "__main__":
    main()
