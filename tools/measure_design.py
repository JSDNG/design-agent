"""Nhập tay một design: đo, áp luật nháp, ca khó thì gửi GPT nếu có --send. Ngưỡng chưa duyệt.

Chạy từ gốc repo:
    python -m tools.measure_design --case r00012                 # một dòng của ca_hop.csv, tải file lúc này
    python -m tools.measure_design --design a.png --style Hoodie --color BLACK --color WHITE
    python -m tools.measure_design --url "https://..." --style Hoodie --color BLACK   # tải về data/designs, không in link
    python -m tools.measure_design --design a.png --style Hoodie --color BLACK --send   # gửi ảnh tới OpenAI
"""

import argparse
import datetime
import hashlib
import json
import shutil
import time
from pathlib import Path

from agents.color_classifier import decision, vision
from providers import codex
from tools.color_analysis import garment_hex
from tools.contrast_analysis import metrics
from tools.image_analysis import load_design
from training.backtracking import rating_pairs
from training.datasets import build_case_list, design_store, hex_table, popular_scope

OUT_DIR = Path(__file__).resolve().parents[1] / "data/evaluation/manual"
# Mỗi lượt thử ghi nối một dòng; file <design>-<loại áo>.json chỉ giữ lượt gần nhất.
RUNS = OUT_DIR / "runs.jsonl"


def design_source(design, url, download=design_store.from_url):
    """(file design, nguồn "file" | "url"). Chỉ một trong hai; link không được giữ lại trong kết quả."""
    if design and url:
        raise ValueError("Chỉ dùng một trong --design hoặc --url")
    if url:
        return download(url), "url"
    return design, "file"


def run(design, style, colors, scope, references):
    names = [color.upper().strip() for color in colors]
    allowed = sorted(color for known, color in scope if known == style)
    if not allowed:
        raise ValueError(f"Không có loại áo {style}. Chọn: {', '.join(sorted({known for known, _ in scope}))}")
    for name in names:
        if name not in allowed:
            raise ValueError(f"{name} không có trong bảng bán chạy của {style}. Chọn: {', '.join(allowed)}")
        if not references.get(name):
            raise ValueError(f"{name} chưa có mã hex")
    digest = hashlib.sha256(Path(design).read_bytes()).hexdigest()
    rgba = load_design.load_rgba(design)
    rules = decision.load_rules()

    def classify(name):
        sample_id = f"{digest[:16]}-{style}-{name}".replace(" ", "_")
        identity = decision.identity(sample_id, digest[:16], digest, style, name)
        return decision.classify(rgba, identity, references[name], rules)

    return {
        "design_id": digest[:16],
        "design_sha256": digest,
        "metrics_version": metrics.METRICS_VERSION,
        "product_style": style,
        "design": metrics.describe(rgba),
        "colors": [{"name": name, "result": classify(name)} for name in names],
    }


def previews(design, result, references):
    """Ảnh design trên từng màu áo, để người thử xem và để gửi GPT khi không có mockup."""
    (OUT_DIR / "images").mkdir(parents=True, exist_ok=True)
    images = {}
    for color in result["colors"]:
        name = color["name"]
        pair_id = f"{result['design_id']}-{name.replace(' ', '_')}"
        rating_pairs.render_image({"local_path": Path(design).resolve(), "pair_id": pair_id,
                                   "color_hex": garment_hex.representative(references[name])}, OUT_DIR)
        images[name] = OUT_DIR / "images" / f"{pair_id}.png"
    return images


def add_vision(result, images, ask, clock=time.monotonic):
    """Gửi GPT các màu còn là ca khó; màu đã gửi ghi thêm bản lời dặn và thời gian chờ GPT."""
    for color in result["colors"]:
        if color["result"]["status"] != "needs_vision":
            continue
        result_rules = decision.rules_for(color["result"]["rule_version"])
        start = clock()
        color["result"] = vision.review(color["result"], images[color["name"]], ask, result_rules)
        color["gpt"] = {"prompt_version": vision.PROMPT_VERSION, "latency_ms": round(1000 * (clock() - start), 1)}


def record_run(result, path=RUNS, now=None):
    """Gắn thời điểm và mã lượt thử rồi ghi nối vào nhật ký; không ghi đè lượt cũ."""
    now = now or datetime.datetime.now(datetime.timezone.utc)
    stamp = now.strftime("%Y%m%dT%H%M%SZ")
    result["run_at"] = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    result["run_id"] = f"{stamp}-manual-{result['design_id']}"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(result, ensure_ascii=False) + "\n")
    return result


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
    parser.add_argument("--style", help="Sweatshirt | Comfort Colors Tee | Hoodie | T-Shirt | Youth")
    parser.add_argument("--color", action="append", help="tên màu, lặp lại được")
    parser.add_argument("--side", default="front", choices=("front", "back"))
    parser.add_argument("--print-method", choices=("DTG", "DTF"))
    parser.add_argument("--tone", choices=("light", "dark", "all"))
    parser.add_argument("--mockup", type=Path, help="ảnh mockup của đúng một màu; gửi GPT thay cho ảnh phẳng")
    parser.add_argument("--send", action="store_true", help="ca khó: gửi ảnh tới OpenAI qua Codex")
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
        args.design, args.style = paths[args.side], case["product_style"]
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
    if args.send and not shutil.which("codex"):
        parser.error("Chưa cài Codex CLI hoặc chưa có trong PATH")
    try:
        references = hex_table.load()
        result = run(args.design, args.style, args.color, popular_scope.load_scope(), references)
        images = previews(args.design, result, references)
    except (ValueError, OSError) as error:
        parser.error(str(error))
    # Thông tin người nhập chỉ để đối chiếu, không tham gia phép đo.
    result["input"] = {"source": source, "side": args.side, "print_method": args.print_method, "design_tone": args.tone,
                       "mockup": args.mockup.name if args.mockup else None}
    result["human"] = {"verdict": args.verdict, "note": args.note}

    if args.send:
        sent = {name: args.mockup for name in images} if args.mockup else images
        add_vision(result, sent, codex.ask)
    record_run(result)
    out = OUT_DIR / f"{result['design_id']}-{args.style.replace(' ', '_')}.json"
    text = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    out.write_text(text, encoding="utf-8")
    print(summary(result, images) + f"\nChi tiết (lượt này): {out}\nNhật ký mọi lượt: {RUNS}")


if __name__ == "__main__":
    main()
