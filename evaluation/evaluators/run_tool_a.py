"""Chạy tool A trên bộ trace rồi mới đối chiếu nhãn.

Chạy từ gốc repo: python -m evaluation.evaluators.run_tool_a [--rules configs/rules-v4.2.json] [--trace trace-v0.4]
(mặc định: luật của decision.RULES_PATH, bộ trace CURRENT). Tool chỉ đọc cases.jsonl (không có nhãn) của bộ trace.
Kết quả: <bộ trace>/tool_a/ và báo cáo trong docs/reports/ (mỗi bộ trace từ v0.4 một file riêng).
tool_a/results.jsonl là lần chạy mới nhất; mọi lần chạy nối vào <bộ trace>/runs.jsonl.
"""

import argparse
import collections
import html
import json
import time
from pathlib import Path
from typing import NamedTuple

from agents.color_classifier import contract, decision
from evaluation.evaluators import trace_log
from tools.image_analysis import load_design
from training.datasets import design_store, hex_table, standard_mockups

ROOT = Path(__file__).resolve().parents[2]
# Thư mục của từng bộ trace. Bản đã khoá không sửa; bản mới tạo thư mục mới (training/backtracking/trace_rehex.py).
TRACES = {"trace-v0.2": ROOT / "data/evaluation/trace_v0", "trace-v0.3": ROOT / "data/evaluation/trace_v0.3",
          "trace-v0.4": ROOT / "data/evaluation/trace_v0.4"}
CURRENT = "trace-v0.4"
LEGACY_REPORT = ROOT / "docs/reports/p05-tool-a-trace.md"


class TracePaths(NamedTuple):
    trace: Path
    out: Path
    runs: Path
    report: Path


def paths(version):
    """Đường dẫn của một bộ trace. Bộ trước v0.4 dùng chung báo cáo cũ; từ v0.4 mỗi bộ một báo cáo để không ghi đè."""
    trace = TRACES[version]
    report = LEGACY_REPORT if version in ("trace-v0.2", "trace-v0.3") else ROOT / f"docs/reports/p05-tool-a-{version}.md"
    return TracePaths(trace, trace / "tool_a", trace / "runs.jsonl", report)


# Bộ trace hiện tại.
TRACE, OUT, RUNS, REPORT = paths(CURRENT)

NAMES = {"hop": "Hợp", "can_nhac": "Cân nhắc", "khong_hop": "Không hợp", None: "Ca khó"}


def read_jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def dataset_version(trace=TRACE):
    return json.loads((trace / "manifest.json").read_text(encoding="utf-8"))["version"]


def run(cases, hexes, rules):
    """[(kết quả, mili giây)] theo thứ tự ca. hexes(loại áo, màu) → [hex]."""
    results = []
    for case in cases:
        start = time.perf_counter()
        rgba = load_design.load_rgba(design_store.ensure(ROOT / case["local_path"]))
        name = case["color_name"]
        identity = decision.identity(case["case_id"], case["design_id"], Path(case["local_path"]).stem,
                                     case["product_style"], name)
        result = decision.classify(rgba, identity, hexes(case["product_style"], name), rules)
        results.append((result, 1000 * (time.perf_counter() - start)))
    return results


def summarize(results, labels):
    """{kết quả tool: Counter nhãn người}."""
    table = collections.defaultdict(collections.Counter)
    for result in results:
        table[result["label"]][labels[result["sample_id"]]] += 1
    return table


def render_report(results, labels, seconds, version=None):
    table = summarize(results, labels)
    total = len(results)
    complete = 0
    for result in results:
        contract.validate(result)
        complete += result["status"] == "completed"
    scores = [r["score"] for r in results if r["score"] is not None]
    lines = [
        "# P05 — Tool A trên bộ trace (chưa nghiệm thu)\n",
        f"Luật `{results[0]['rule_version']}`, đo `{results[0]['metrics']['algorithm_version']}`"
        + (f", bộ trace `{version}`" if version else "") + ". "
        "Lệnh: `python -m evaluation.evaluators.run_tool_a`. Mỗi màu chạy với hex của bảng màu chuẩn.\n",
        f"- Chạy {total}/{total} cặp không lỗi, {seconds / total:.2f} giây mỗi cặp. Mọi kết quả đúng hợp đồng dữ liệu; "
        f"{complete} cặp hoàn tất có nhãn và điểm (điểm từ {min(scores, default=0)} đến {max(scores, default=0)}, "
        "cách tính tạm).",
        f"- Cần gọi GPT: **{sum(table[None].values())}/{total}** cặp.\n",
        "| Tool quyết | Số cặp | Người: Hợp | Cân nhắc | Không hợp |\n|---|---|---|---|---|",
    ]
    for label in ("hop", "khong_hop", None):
        row = table[label]
        lines.append(f"| {NAMES[label]} | {sum(row.values())} | {row['hop']} | {row['can_nhac']} | {row['khong_hop']} |")
    wrong = [r for r in results if r["label"] and r["label"] != labels[r["sample_id"]]]
    lines += ["\n## Ca tool quyết khác người\n", "| Ca | Màu | Tool | Người |\n|---|---|---|---|"]
    lines += [f"| {r['sample_id']} | {r['color_id']} | {NAMES[r['label']]} | {NAMES[labels[r['sample_id']]]} |"
              for r in wrong]
    return "\n".join(lines) + "\n"


def render_page(results, labels):
    """Trang xem kết quả: ca quyết sai lên đầu, rồi ca quyết đúng, rồi ca khó."""
    def rank(r):
        return 2 if r["label"] is None else int(r["label"] == labels[r["sample_id"]])

    cards = []
    for result in sorted(results, key=rank):
        human = labels[result["sample_id"]]
        reason = (result["reasons"] or [result.get("note", "")])[0]
        score = "" if result["score"] is None else f" {result['score']}/10"
        css = ("hard", "wrong", "right")[0 if result["label"] is None else 1 + int(result["label"] == human)]
        cards.append(
            f'<article class="{css}"><img src="images/{result["sample_id"]}.png" loading="lazy" alt="chưa có mockup trơn">'
            f'<p><b>Tool: {NAMES[result["label"]]}{score}</b> · Người: {NAMES[human]}</p>'
            f'<p>{html.escape(reason)}</p>'
            f'<small>{result["sample_id"]} · {html.escape(result["color_id"])}</small></article>')
    style = ("body{margin:20px;font-family:system-ui;background:#f4f4f4}main{display:grid;gap:14px;"
             "grid-template-columns:repeat(auto-fill,minmax(280px,1fr))}article{background:#fff;padding:10px;border-radius:10px;"
             "border:3px solid #ddd}img{width:100%}.wrong{border-color:#c0392b}.right{border-color:#2e6b30}p{margin:6px 0}")
    head = f'<head><meta charset="utf-8"><title>Kết quả tool A</title><style>{style}</style></head>'
    return (f'<!doctype html><html lang="vi">{head}'
            f'<body><h1>Tool A trên {len(results)} cặp</h1><p>Viền đỏ: tool quyết khác người. Xanh: giống. Xám: ca khó.</p>'
            f'<main>{"".join(cards)}</main></body></html>')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--rules", type=Path, default=decision.RULES_PATH, help="file luật trong configs/")
    parser.add_argument("--trace", choices=sorted(TRACES), default=CURRENT, help="bộ trace")
    args = parser.parse_args()
    where = paths(args.trace)
    version = dataset_version(where.trace)
    if version != args.trace:
        raise SystemExit(f"{where.trace}/manifest.json ghi {version}, không phải {args.trace}")
    cases = read_jsonl(where.trace / "cases.jsonl")
    rules = decision.load_rules(args.rules)
    timed = run(cases, hex_table.hexes, rules)
    results = [result for result, _ in timed]
    seconds = sum(ms for _, ms in timed) / 1000
    run_id = trace_log.new_run_id("tool_a", rules["version"])
    trace_log.append(where.runs, [trace_log.record(run_id, version, r, ms) for r, ms in timed])

    (where.out / "images").mkdir(parents=True, exist_ok=True)
    (where.out / "results.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in results), encoding="utf-8")
    mockups = standard_mockups.rows()
    for case in cases:
        if case["color_name"] in mockups:  # chỉ ảnh mockup trơn; màu chưa có mockup thì trang không có ảnh
            standard_mockups.compose(design_store.ensure(ROOT / case["local_path"]), case["color_name"],
                                     where.out / "images" / f"{case['case_id']}.png", table=mockups)

    # Chỉ đọc nhãn sau khi tool đã chạy xong.
    labels = {row["case_id"]: row["label"] for row in read_jsonl(where.trace / "labels.jsonl")}
    where.report.write_text(render_report(results, labels, seconds, version), encoding="utf-8")
    (where.out / "index.html").write_text(render_page(results, labels), encoding="utf-8")
    print(f"run_id={run_id} trace={version} cases={len(results)} seconds={seconds:.1f} page={where.out / 'index.html'}")


if __name__ == "__main__":
    main()
