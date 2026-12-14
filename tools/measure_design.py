"""Nhập tay một design: đo, áp luật nháp, ca khó thì gửi GPT nếu có --send. Ngưỡng chưa duyệt.

Chạy từ gốc repo:
    python -m tools.measure_design --case r00012                 # một dòng của ca_hop.csv, tải file lúc này
    python -m tools.measure_design --design a.png --style G18500 --color BLACK --color WHITE
    python -m tools.measure_design --url "https://..." --style G18500 --color BLACK   # tải về data/designs, không in link
    python -m tools.measure_design --design a.png --style G18500 --color BLACK --send   # gửi ảnh tới OpenAI
"""

import argparse
import json
from pathlib import Path

from agents.color_classifier.workflow import OUT_DIR, RUNS, add_vision, previews, record_run
from agents.color_classifier.workflow import measure as run
from providers import openai_api
from training.datasets import build_case_list, design_store, hex_table, standard_colors


def design_source(design, url, download=design_store.from_url):
    """(file design, nguồn "file" | "url"). Chỉ một trong hai; link không được giữ lại trong kết quả."""
    if design and url:
        raise ValueError("Chỉ dùng một trong --design hoặc --url")
    if url:
        return download(url), "url"
    return design, "file"


def summary(result, images):
    names = {"hop": "Hợp", "can_nhac": "Cân nhắc", "khong_hop": "Không hợp"}
    sources = {"code": "code", "gpt_vision": "GPT"}
    lines = []
    for color in result["colors"]:
        r = color["result"]
        if r["status"] == "completed":
            head = f"{names[r['label']]} ({sources[r['decision_source']]}, {r['score']}/10)"
        else:
            head = "Ca khó, chưa gửi GPT" if r["status"] == "needs_vision" else "Lỗi, chưa có nhãn"
        m = r["metrics"]
        lines.append(f"{color['name']}: {head}")
        lines += [f"  - {reason}" for reason in r["reasons"] or ([r["note"]] if r.get("note") else [])]
        lines.append(f"  Số đo: sáng gần bằng áo {m['lightness_close_percent']:.0f}%, "
                     f"màu gần màu áo {m['submerged_area_percent']:.0f}%")
        if m["has_opaque_background"]:
            lines.append("  Lưu ý: design có vẻ là nền đặc (ô chữ nhật), kiểm tra lại file")
        lines.append(f"  Ảnh: {images[color['name']]}")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--case", help="case_id trong ca_hop.csv; tự tải file và lấy loại áo, màu")
    parser.add_argument("--design", type=Path, help="PNG đem in")
    parser.add_argument("--url", help="link PNG đem in (https, máy chủ ảnh design của team); tải về data/designs")
    parser.add_argument("--style", help="mã kiểu áo trong bảng màu chuẩn, vd. G5000, G18500, G5000L")
    parser.add_argument("--color", action="append", help="tên màu, lặp lại được")
    parser.add_argument("--side", default="front", choices=("front", "back"))
    parser.add_argument("--print-method", choices=("DTG", "DTF"))
    parser.add_argument("--tone", choices=("light", "dark", "all"))
    parser.add_argument("--mockup", type=Path, help="ảnh mockup của đúng một màu; gửi GPT thay cho ảnh phẳng")
    parser.add_argument("--send", action="store_true", help="ca khó: gửi ảnh tới OpenAI API (cần OPENAI_API_KEY)")
    parser.add_argument("--verdict", choices=("hop", "can_nhac", "khong_hop"), help="đánh giá của người thử")
    parser.add_argument("--note", help="lý do ngắn của người thử")
    args = parser.parse_args()
    if args.case and (args.design or args.url):
        parser.error("--case không dùng chung với --design hoặc --url")
    if args.case:
        try:
            case, paths = build_case_list.fetch_row(args.case)
        except (ValueError, OSError) as error:
            parser.error(str(error))
        if not paths:
            parser.error("Không tải được file design của dòng này")
        args.side = args.side if args.side in paths else next(iter(paths))
        args.design, args.style = paths[args.side], standard_colors.code_for(case["product_style"])
        if not args.style:
            parser.error(f"Loại áo {case['product_style']} của dòng này không ứng với đúng một mã kiểu áo")
        args.color = args.color or [case["color_name"]]
    source = "case" if args.case else "file"
    if not args.case:
        try:
            args.design, source = design_source(args.design, args.url)
        except (ValueError, OSError) as error:
            parser.error(str(error))
    if not (args.design and args.style and args.color):
        parser.error("Cần --case, hoặc đủ --design (hoặc --url), --style, --color")

    if args.mockup and not args.mockup.is_file():
        parser.error(f"Không thấy mockup: {args.mockup}")
    if args.mockup and len(args.color) > 1:
        parser.error("--mockup chỉ dùng khi nhập một màu")
    if args.send and not openai_api.available():
        parser.error(f"Chưa đặt {openai_api.KEY_ENV}")
    try:
        references = hex_table.load(args.style)
        result = run(args.design, args.style, args.color, hex_table.scope(), references)
        images = previews(args.design, result, references)
    except (ValueError, OSError) as error:
        parser.error(str(error))
    # Thông tin người nhập chỉ để đối chiếu, không tham gia phép đo.
    result["input"] = {"source": source, "side": args.side, "print_method": args.print_method, "design_tone": args.tone,
                       "mockup": args.mockup.name if args.mockup else None}
    result["human"] = {"verdict": args.verdict, "note": args.note}

    if args.send:
        sent = {name: args.mockup for name in images} if args.mockup else images
        add_vision(result, sent, openai_api.ask, image_kind="mockup" if args.mockup else "flat")
    record_run(result)
    out = OUT_DIR / f"{result['design_id']}-{args.style.replace(' ', '_')}.json"
    text = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    out.write_text(text, encoding="utf-8")
    print(summary(result, images) + f"\nChi tiết (lượt này): {out}\nNhật ký mọi lượt: {RUNS}")


if __name__ == "__main__":
    main()
