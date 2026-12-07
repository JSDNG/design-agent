"""So số đo với câu trả lời chấm tay và viết docs/reports/p04-nguong-nhap.md.

Chạy từ gốc repo: python -m training.backtracking.analyze_ratings
Đầu vào: pairs.jsonl và answers.csv của từng đợt trong data/evaluation/rating/, data/processed/metrics_hop.jsonl.
Cặp chấm lại: lấy nhãn của đợt mới nhất.
"""

import collections
import csv
import io
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import NamedTuple

import numpy as np

from tools.contrast_analysis import metrics
from tools.image_analysis import load_design
from training.datasets import design_store

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / "data/evaluation/rating"
HOP_METRICS = ROOT / "data/processed/metrics_hop.jsonl"
REPORT = ROOT / "docs/reports/p04-nguong-nhap.md"

VERDICTS = ("hop", "can_nhac", "khong_hop")
FEATURES = {
    "Gần cùng độ sáng (% diện tích)": lambda m: m["lightness_close"],
    "Chìm ΔE < 5": lambda m: m["submerged"]["5"],
    "Chìm ΔE < 10": lambda m: m["submerged"]["10"],
    "Chìm ΔE < 20": lambda m: m["submerged"]["20"],
    "ΔE p10": lambda m: m["delta_e"]["p10"],
    "ΔE p50": lambda m: m["delta_e"]["p50"],
    "ΔE p90": lambda m: m["delta_e"]["p90"],
}
# Hai vùng "rõ" thử nghiệm, chọn sau khi xem số liệu; chưa duyệt.
REJECT_LIGHTNESS = 0.7
PASS_SUBMERGED = 0.02


class Cut(NamedTuple):
    accuracy: float
    value: float
    sign: int  # 1: dương khi lớn hơn mốc; -1: dương khi nhỏ hơn


def parse_answers(text):
    """{pair_id: verdict}, bỏ cặp chưa chấm."""
    answers = {}
    for row in csv.DictReader(io.StringIO(text.lstrip("﻿"))):
        if not row["verdict"]:
            continue
        if row["verdict"] not in VERDICTS:
            raise ValueError(f"{row['pair_id']}: verdict={row['verdict']!r}")
        answers[row["pair_id"]] = row["verdict"]
    return answers


def combine_batches(batches):
    """[(cặp, nhãn)] theo từng đợt -> (nhãn mới nhất mỗi cặp, [(nhãn cũ, nhãn mới)] của cặp chấm lại)."""
    latest, repeats = {}, []
    for batch in batches:
        for pair, verdict in batch:
            key = (pair["local_path"], pair["color_hex"])
            if key in latest:
                repeats.append((latest[key][1], verdict))
            latest[key] = (pair, verdict)
    return list(latest.values()), repeats


def load_batches():
    folders = [FOLDER, *sorted(FOLDER.glob("batch-*"), key=lambda p: int(p.name.split("-")[1]))]
    batches = []
    for folder in folders:
        if not (folder / "answers.csv").exists():
            continue
        answers = parse_answers((folder / "answers.csv").read_text(encoding="utf-8"))
        pairs = [json.loads(line) for line in (folder / "pairs.jsonl").read_text(encoding="utf-8").splitlines()]
        batches.append([(pair, answers[pair["pair_id"]]) for pair in pairs if pair["pair_id"] in answers])
    return batches


def best_cut(values, positive):
    values, positive = np.asarray(values, float), np.asarray(positive)
    unique = np.unique(values)
    best = Cut(0.0, 0.0, 1)
    for value in (unique[1:] + unique[:-1]) / 2:
        for sign in (1, -1):
            accuracy = float(np.mean((sign * values > sign * value) == positive))
            if accuracy > best.accuracy:
                best = Cut(accuracy, float(value), sign)
    return best


def leave_one_out(values, positive):
    """Tỷ lệ đúng khi mốc được tìm mà không nhìn ca đang đoán."""
    values, positive = np.asarray(values, float), np.asarray(positive)
    correct = []
    for index in range(len(values)):
        rest = np.arange(len(values)) != index
        cut = best_cut(values[rest], positive[rest])
        correct.append((cut.sign * values[index] > cut.sign * cut.value) == positive[index])
    return float(np.mean(correct))


def zone(m):
    if m["lightness_close"] >= REJECT_LIGHTNESS:
        return "rõ Không hợp"
    return "rõ Hợp" if m["submerged"]["20"] <= PASS_SUBMERGED else "ca khó"


def measure(pair):
    return metrics.on_shirt(load_design.load_rgba(design_store.ensure(ROOT / pair["local_path"])), pair["color_hex"])


def render(rows, sold, repeats):
    counts = collections.Counter(verdict for _, verdict in rows)
    binary = [(m, v == "khong_hop") for m, v in rows if v != "can_nhac"]
    positive = [p for _, p in binary]
    lines = [
        "# P04 — Ngưỡng nháp từ chấm tay (chưa duyệt)\n",
        f"{len(rows)} cặp chấm tay: Hợp {counts['hop']}, Cân nhắc {counts['can_nhac']}, "
        f"Không hợp {counts['khong_hop']}. Phiên bản đo `{metrics.METRICS_VERSION}`. "
        "Lệnh: `python -m training.backtracking.analyze_ratings`.\n",
        "## Một số đo đơn lẻ tách Hợp / Không hợp được bao nhiêu\n",
        f"Bỏ ca Cân nhắc, còn {len(binary)} ca. Luôn đoán theo nhóm đông hơn đã đúng "
        f"{100 * max(np.mean(positive), 1 - np.mean(positive)):.0f}%.\n",
        "| Số đo | Không hợp khi | Đúng trên dữ liệu | Đúng khi bỏ-một-ra |\n|---|---|---|---|",
    ]
    if repeats:
        same = sum(old == new for old, new in repeats)
        lines.insert(2, f"**Độ ổn định:** chấm lại {len(repeats)} cặp, giống lần trước {same} ({same / len(repeats):.0%}). "
                        "Mẫu chấm lại gồm cả các cặp đã bị nghi là chấm lệch.\n")
    scored = []
    for name, feature in FEATURES.items():
        values = [feature(m) for m, _ in binary]
        cut = best_cut(values, positive)
        scored.append((leave_one_out(values, positive), name, cut))
    for loo, name, cut in sorted(scored, key=lambda s: -s[0]):
        lines.append(f"| {name} | {'>' if cut.sign > 0 else '<'} {cut.value:.2f} | "
                     f"{100 * cut.accuracy:.0f}% | {100 * loo:.0f}% |")

    lines += [
        "\n## Thử chia ba vùng\n",
        f"Rõ Không hợp: gần cùng độ sáng ≥ {REJECT_LIGHTNESS:.0%}. Rõ Hợp: vùng chìm ΔE < 20 ≤ {PASS_SUBMERGED:.0%}. "
        "Còn lại là ca khó (gửi GPT). Hai mốc chọn sau khi xem số liệu nên kết quả dưới đây lạc quan.\n",
        "| Vùng | Số cặp | Hợp | Cân nhắc | Không hợp | Ca đã bán rơi vào vùng |\n|---|---|---|---|---|---|",
    ]
    for name in ("rõ Hợp", "ca khó", "rõ Không hợp"):
        inside = collections.Counter(v for m, v in rows if zone(m) == name)
        # Ca đã bán: tính theo hex thuận lợi nhất của màu.
        sold_here = sum(zone(min(hexes, key=lambda m: m["lightness_close"])) == name for hexes in sold)
        lines.append(f"| {name} | {sum(inside.values())} | {inside['hop']} | {inside['can_nhac']} | "
                     f"{inside['khong_hop']} | {sold_here}/{len(sold)} |")
    return "\n".join(lines) + "\n"


def main():
    rows, repeats = combine_batches(load_batches())
    with ProcessPoolExecutor() as pool:
        measured = list(pool.map(measure, [pair for pair, _ in rows]))
    sold = [json.loads(line)["hexes"] for line in HOP_METRICS.read_text(encoding="utf-8").splitlines()]
    labelled = [(m, verdict) for m, (_, verdict) in zip(measured, rows, strict=True)]
    REPORT.write_text(render(labelled, sold, repeats), encoding="utf-8")
    print(f"rated={len(rows)} repeated={len(repeats)}")


if __name__ == "__main__":
    main()
