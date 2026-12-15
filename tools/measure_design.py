"""Nhập tay một design: đo, áp luật, ca khó thì gửi AI (GPT) xem nếu có --ai-review.

Chạy từ gốc repo:
    python -m tools.measure_design --design a.png --style-code G18500 --color BLACK --color WHITE
    python -m tools.measure_design --url "https://..." --style-code G18500 --color BLACK   # tải về data/designs, không in link
    python -m tools.measure_design --design a.png --style-code G18500 --color BLACK --ai-review   # gửi ảnh tới OpenAI
"""

import argparse
import json
from functools import partial
from pathlib import Path

from agents.color_classifier.workflow import OUT_DIR, RUNS, add_vision, previews, record_run
from agents.color_classifier.workflow import measure as run
from app.core import colors, download, mockups
from app.core.classifier import DESIGNS_DIR
from app.core.config import Settings
from providers import ai, openai_api


def _download(url):
    return download.save(url, DESIGNS_DIR)


def design_source(design, url, download=_download):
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
        lines.append(f"  Ảnh: {images.get(color['name'], 'chưa có mockup trơn cho màu này')}")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--design", type=Path, help="PNG đem in")
    parser.add_argument("--url", help="link PNG đem in (https, máy chủ ảnh design của team); tải về data/designs")
    parser.add_argument("--style-code", help="mã kiểu áo trong bảng màu chuẩn, vd. G5000, G18500, G5000L")
    parser.add_argument("--color", action="append", help="tên màu, lặp lại được")
    parser.add_argument("--side", default="front", choices=("front", "back"))
    parser.add_argument("--print-method", choices=("DTG", "DTF"))
    parser.add_argument("--tone", choices=("light", "dark", "all"))
    parser.add_argument("--ai-review", action="store_true", help="ca khó: gửi design trên mockup trơn cho AI xem theo AGENT_AI_PROVIDER (openai: cần OPENAI_API_KEY; codex: Codex CLI đã đăng nhập)")
    parser.add_argument("--verdict", choices=("hop", "can_nhac", "khong_hop"), help="đánh giá của người thử")
    parser.add_argument("--note", help="lý do ngắn của người thử")
    args = parser.parse_args()
    try:
        args.design, source = design_source(args.design, args.url)
    except (ValueError, OSError, download.DownloadFailed) as error:
        parser.error(str(error))
    if not (args.design and args.style_code and args.color):
        parser.error("Cần --design (hoặc --url), --style-code, --color")

    try:
        provider = ai.get(ai.provider_name())
    except ValueError as error:
        parser.error(str(error))
    if args.ai_review and not provider.available():
        parser.error(provider.UNAVAILABLE)
    try:
        table = colors.load()
        references = colors.references(table, args.style_code)
        result = run(args.design, args.style_code, args.color, colors.scope(table), references)
        standard = mockups.load(table, Settings.from_env().mockup_images).mockups
        images = previews(args.design, result, mockups.for_styles(standard, table).get(args.style_code))
    except (ValueError, OSError) as error:
        parser.error(str(error))
    # Thông tin người nhập chỉ để đối chiếu, không tham gia phép đo.
    result["input"] = {"source": source, "side": args.side, "print_method": args.print_method, "design_tone": args.tone}
    result["human"] = {"verdict": args.verdict, "note": args.note}

    if args.ai_review:
        model = openai_api.model_name()
        add_vision(result, images, partial(provider.ask, model=model), model=model)
    record_run(result)
    out = OUT_DIR / f"{result['design_id']}-{args.style_code.replace(' ', '_')}.json"
    text = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    out.write_text(text, encoding="utf-8")
    print(summary(result, images) + f"\nChi tiết (lượt này): {out}\nNhật ký mọi lượt: {RUNS}")


if __name__ == "__main__":
    main()
