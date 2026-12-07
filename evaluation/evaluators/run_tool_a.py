"""Chạy tool A trên bộ trace rồi mới đối chiếu nhãn.

Chạy từ gốc repo: python -m evaluation.evaluators.run_tool_a
Tool chỉ đọc cases.jsonl (không có nhãn). Kết quả: data/evaluation/trace_v0/tool_a/ và docs/reports/p05-tool-a-trace.md.
"""

import collections
import html
import json
import time
from pathlib import Path

from agents.color_classifier import decision
from tools.image_analysis import load_design
from training.backtracking import rating_pairs
from training.datasets import design_store, hex_table

ROOT = Path(__file__).resolve().parents[2]
TRACE = ROOT / "data/evaluation/trace_v0"
OUT = TRACE / "tool_a"
REPORT = ROOT / "docs/reports/p05-tool-a-trace.md"

NAMES = {"hop": "Hợp", "can_nhac": "Cân nhắc", "khong_hop": "Không hợp", None: "Ca khó"}
REQUIRED = ("color_name", "label", "status", "source", "score", "reason_codes", "reasons", "metrics", "rules_version")


def read_jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def run(cases, references, rules):
    results = []
    for case in cases:
        rgba = load_design.load_rgba(design_store.ensure(ROOT / case["local_path"]))
        name = case["color_name"]
        results.append({"case_id": case["case_id"], **decision.classify(rgba, name, references[name], rules)})
    return results


def summarize(results, labels):
    """{kết quả tool: Counter nhãn người}."""
    table = collections.defaultdict(collections.Counter)
    for result in results:
        table[result["label"]][labels[result["case_id"]]] += 1
    return table


def render_report(results, labels, seconds):
    table = summarize(results, labels)
    total = len(results)
    complete = sum(all(field in r for field in REQUIRED) for r in results)
    lines = [
        "# P05 — Tool A trên bộ trace (chưa nghiệm thu)\n",
        f"Luật `{results[0]['rules_version']}`, đo `{results[0]['metrics_version']}`. "
        "Lệnh: `python -m evaluation.evaluators.run_tool_a`. Mỗi màu chạy với mọi hex trong bảng hex tạm.\n",
        f"- Chạy {total}/{total} cặp không lỗi, {seconds / total:.2f} giây mỗi cặp. Đủ trường: {complete}/{total}; "
        "`score` còn trống vì chưa có cách tính.",
        f"- Cần gọi GPT: **{sum(table[None].values())}/{total}** cặp.\n",
        "| Tool quyết | Số cặp | Người: Hợp | Cân nhắc | Không hợp |\n|---|---|---|---|---|",
    ]
    for label in ("hop", "khong_hop", None):
        row = table[label]
        lines.append(f"| {NAMES[label]} | {sum(row.values())} | {row['hop']} | {row['can_nhac']} | {row['khong_hop']} |")
    wrong = [r for r in results if r["label"] and r["label"] != labels[r["case_id"]]]
    lines += ["\n## Ca tool quyết khác người\n", "| Ca | Màu | Tool | Người |\n|---|---|---|---|"]
    lines += [f"| {r['case_id']} | {r['color_name']} | {NAMES[r['label']]} | {NAMES[labels[r['case_id']]]} |" for r in wrong]
    return "\n".join(lines) + "\n"


def render_page(results, labels):
    """Trang xem kết quả: ca quyết sai lên đầu, rồi ca quyết đúng, rồi ca khó."""
    def rank(r):
        return 2 if r["label"] is None else int(r["label"] == labels[r["case_id"]])

    cards = []
    for result in sorted(results, key=rank):
        human = labels[result["case_id"]]
        css = ("hard", "wrong", "right")[0 if result["label"] is None else 1 + int(result["label"] == human)]
        cards.append(
            f'<article class="{css}"><img src="images/{result["case_id"]}.png" loading="lazy" alt="">'
            f'<p><b>Tool: {NAMES[result["label"]]}</b> · Người: {NAMES[human]}</p>'
            f'<p>{html.escape(result["reasons"][0])}</p>'
            f'<small>{result["case_id"]} · {html.escape(result["color_name"])}</small></article>')
    style = ("body{margin:20px;font-family:system-ui;background:#f4f4f4}main{display:grid;gap:14px;"
             "grid-template-columns:repeat(auto-fill,minmax(280px,1fr))}article{background:#fff;padding:10px;border-radius:10px;"
             "border:3px solid #ddd}img{width:100%}.wrong{border-color:#c0392b}.right{border-color:#2e6b30}p{margin:6px 0}")
    head = f'<head><meta charset="utf-8"><title>Kết quả tool A</title><style>{style}</style></head>'
    return (f'<!doctype html><html lang="vi">{head}'
            f'<body><h1>Tool A trên {len(results)} cặp</h1><p>Viền đỏ: tool quyết khác người. Xanh: giống. Xám: ca khó.</p>'
            f'<main>{"".join(cards)}</main></body></html>')


def main():
    cases = read_jsonl(TRACE / "cases.jsonl")
    start = time.perf_counter()
    results = run(cases, hex_table.load(), decision.load_rules())
    seconds = time.perf_counter() - start

    (OUT / "images").mkdir(parents=True, exist_ok=True)
    (OUT / "results.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in results), encoding="utf-8")
    for case in cases:
        rating_pairs.render_image({**case, "pair_id": case["case_id"]}, OUT)

    # Chỉ đọc nhãn sau khi tool đã chạy xong.
    labels = {row["case_id"]: row["label"] for row in read_jsonl(TRACE / "labels.jsonl")}
    REPORT.write_text(render_report(results, labels, seconds), encoding="utf-8")
    (OUT / "index.html").write_text(render_page(results, labels), encoding="utf-8")
    print(f"cases={len(results)} seconds={seconds:.1f} page={OUT / 'index.html'}")


if __name__ == "__main__":
    main()
