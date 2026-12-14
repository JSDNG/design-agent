"""Một lượt kiểm tra design × màu áo: đo, áp luật, ca khó gửi GPT, ghi nhật ký.

Dùng chung cho lệnh nhập tay (tools/measure_design.py) và API chạy thử (app/api). Không ghi database.
"""

import datetime
import hashlib
import json
import time
from pathlib import Path

from agents.color_classifier import decision, mockup, preview, vision
from tools.color_analysis import garment_hex
from tools.contrast_analysis import metrics
from tools.image_analysis import load_design

OUT_DIR = Path(__file__).resolve().parents[2] / "data/runs"
# Mỗi lượt ghi nối một dòng; không ghi đè lượt cũ.
RUNS = OUT_DIR / "runs.jsonl"


def measure(design, style, colors, scope, references):
    """Đo và áp luật cho từng màu. Kiểu áo, màu phải có trong phạm vi (scope) và có mã hex."""
    names = [color.upper().strip() for color in colors]
    allowed = sorted(color for known, color in scope if known == style)
    if not allowed:
        raise ValueError(f"Không có kiểu áo {style} trong bảng màu chuẩn. Chọn: {', '.join(sorted({known for known, _ in scope}))}")
    for name in names:
        if name not in allowed:
            raise ValueError(f"{name} không có trong bảng màu chuẩn của {style}. Chọn: {', '.join(allowed)}")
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


MOCKUP_SUFFIX = "-mockup"  # ảnh design trên mockup chuẩn; không có hậu tố là ảnh ghép phẳng


def previews(design, result, references, out_dir=OUT_DIR, mockups=None):
    """Ảnh design trên từng màu áo, để người xem và để gửi GPT.

    mockups: {màu: Mockup} của kiểu áo. Màu có mockup chuẩn thì đặt design vào vùng in của mockup (tên file thêm
    MOCKUP_SUFFIX); màu chưa có thì đặt giữa ô vuông màu áo (ảnh ghép phẳng).
    """
    out_dir = Path(out_dir)
    (out_dir / "images").mkdir(parents=True, exist_ok=True)
    mockups = mockups or {}
    images = {}
    for color in result["colors"]:
        name = color["name"]
        pair_id = f"{result['design_id']}-{name.replace(' ', '_')}"
        if name in mockups:
            images[name] = mockup.compose(Path(design).resolve(), mockups[name],
                                          out_dir / "images" / f"{pair_id}{MOCKUP_SUFFIX}.png")
        else:
            images[name] = preview.compose(Path(design).resolve(), garment_hex.representative(references[name]),
                                           out_dir / "images" / f"{pair_id}.png")
    return images


def image_kind(image):
    """"mockup" nếu ảnh dựng trên mockup chuẩn (previews), còn lại "flat"."""
    return "mockup" if Path(image).stem.endswith(MOCKUP_SUFFIX) else "flat"


def image_kinds(images):
    return {name: image_kind(image) for name, image in images.items()}


def add_vision(result, images, ask, model=None, clock=time.monotonic):
    """Gửi GPT các màu còn là ca khó; màu đã gửi ghi thêm bản lời dặn, model (nếu biết), loại ảnh đã xem (mockup hoặc
    flat) và thời gian chờ GPT."""
    for color in result["colors"]:
        if color["result"]["status"] != "needs_vision":
            continue
        result_rules = decision.rules_for(color["result"]["rule_version"])
        image = images[color["name"]]
        start = clock()
        kind = image_kind(image)  # mockup: lời dặn p7; ảnh ghép phẳng: p6
        color["result"] = vision.review(color["result"], image, ask, result_rules, kind)
        color["gpt"] = {"prompt_version": vision.PROMPT_VERSIONS[kind], "model": model, "image": kind,
                        "latency_ms": round(1000 * (clock() - start), 1)}


def record_run(result, path=RUNS, now=None, channel="manual"):
    """Gắn thời điểm và mã lượt (theo kênh: manual | api) rồi ghi nối vào nhật ký."""
    now = now or datetime.datetime.now(datetime.timezone.utc)
    stamp = now.strftime("%Y%m%dT%H%M%SZ")
    result["run_at"] = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    result["run_id"] = f"{stamp}-{channel}-{result['design_id']}"
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(result, ensure_ascii=False) + "\n")
    return result
