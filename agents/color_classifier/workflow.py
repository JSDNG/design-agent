"""Một lượt kiểm tra design × màu áo: đo, áp luật, ca khó gửi GPT, ghi nhật ký.

Dùng chung cho lệnh nhập tay (tools/measure_design.py) và API chạy thử (app/api). Không ghi database.
"""

import datetime
import hashlib
import json
import time
from pathlib import Path

from agents.color_classifier import decision, mockup, vision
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


NO_MOCKUP_NOTE = "Chưa có mockup trơn cho màu này nên chưa gửi GPT"


def previews(design, result, mockups, out_dir=OUT_DIR):
    """Ảnh design trên mockup trơn của từng màu áo, để người xem và để gửi GPT.

    mockups: {màu: Mockup} của kiểu áo (gồm cả mockup dùng chung của kiểu áo khác cùng màu vải). Màu không có mockup
    thì không có trong kết quả: không dựng ảnh ghép phẳng thay (bỏ 15/12/2026)."""
    out_dir = Path(out_dir)
    (out_dir / "images").mkdir(parents=True, exist_ok=True)
    mockups = mockups or {}
    images = {}
    for color in result["colors"]:
        name = color["name"]
        if name in mockups:
            pair_id = f"{result['design_id']}-{result['product_style']}-{name.replace(' ', '_')}"
            images[name] = mockup.compose(Path(design).resolve(), mockups[name], out_dir / "images" / f"{pair_id}.png")
    return images


def add_vision(result, images, ask, model=None, clock=time.monotonic):
    """Gửi GPT (lời dặn p7) các màu còn là ca khó có ảnh mockup; màu đã gửi ghi thêm bản lời dặn, model (nếu biết) và
    thời gian chờ GPT. Ca khó chưa có mockup thì giữ needs_vision và ghi NO_MOCKUP_NOTE."""
    for color in result["colors"]:
        if color["result"]["status"] != "needs_vision":
            continue
        image = images.get(color["name"])
        if image is None:
            color["result"]["note"] = NO_MOCKUP_NOTE
            continue
        result_rules = decision.rules_for(color["result"]["rule_version"])
        start = clock()
        color["result"] = vision.review(color["result"], image, ask, result_rules)
        color["gpt"] = {"prompt_version": vision.PROMPT_VERSION, "model": model,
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
