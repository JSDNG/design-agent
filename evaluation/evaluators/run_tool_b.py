"""Gửi các ca khó của bộ trace cho GPT rồi đối chiếu nhãn.

Chạy từ gốc repo (sau run_tool_a):
    python -m evaluation.evaluators.run_tool_b                    # chỉ đếm, không gửi gì
    python -m evaluation.evaluators.run_tool_b --send --limit 5   # gửi ảnh design tới OpenAI
Chạy lại sẽ bỏ qua ca đã chấm xong. Ảnh gửi đi là ảnh phẳng, chưa phải mockup.
"""

import argparse
import json
import shutil
from functools import partial

from agents.color_classifier import vision
from evaluation.evaluators.run_tool_a import NAMES, OUT as TOOL_A, ROOT, TRACE, read_jsonl, summarize
from providers import codex
from training.backtracking import rating_pairs

OUT = TRACE / "tool_b"
REPORT = ROOT / "docs/reports/p06-tool-b-trace.md"


def pending(results, done):
    return [r for r in results if r["status"] == "needs_vision" and r["case_id"] not in done]


def render_report(final, labels):
    table = summarize([r for r in final if r["source"] == "gpt_vision"], labels)
    errors = sum(r["status"] == "error" for r in final)
    waiting = sum(r["status"] == "needs_vision" for r in final)
    lines = [
        "# P06 — Tool B trên bộ trace (chưa nghiệm thu)\n",
        "Lệnh: `python -m evaluation.evaluators.run_tool_b --send`. GPT xem **ảnh phẳng**, chưa phải mockup.\n",
        f"- GPT đã chấm {sum(sum(row.values()) for row in table.values())}; lỗi {errors}; chưa gửi {waiting}.\n",
        "| GPT chấm | Số cặp | Người: Hợp | Cân nhắc | Không hợp |\n|---|---|---|---|---|",
    ]
    for label in vision.LABELS:
        row = table[label]
        lines.append(f"| {NAMES[label]} | {sum(row.values())} | {row['hop']} | {row['can_nhac']} | {row['khong_hop']} |")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--send", action="store_true", help="gửi ảnh thật tới OpenAI qua Codex")
    parser.add_argument("--limit", type=int, help="số ca tối đa lần này")
    parser.add_argument("--model")
    args = parser.parse_args()

    results = read_jsonl(TOOL_A / "results.jsonl")
    out = OUT / "results.jsonl"
    done = {r["case_id"]: r for r in read_jsonl(out) if r["status"] == "decided"} if out.exists() else {}
    todo = pending(results, done)[:args.limit]
    if not args.send:
        print(f"Cần gửi {len(todo)} ảnh. Thêm --send để gửi tới OpenAI.")
        return
    if not shutil.which("codex"):
        parser.error("Chưa cài Codex CLI hoặc chưa có trong PATH")

    cases = {c["case_id"]: c for c in read_jsonl(TRACE / "cases.jsonl")}
    (TOOL_A / "images").mkdir(parents=True, exist_ok=True)
    ask = partial(codex.ask, model=args.model)
    OUT.mkdir(parents=True, exist_ok=True)
    for number, result in enumerate(todo, start=1):
        case_id = result["case_id"]
        image = TOOL_A / "images" / f"{case_id}.png"
        if not image.exists():
            rating_pairs.render_image({**cases[case_id], "pair_id": case_id}, TOOL_A)
        done[case_id] = vision.review(result, image, cases[case_id]["product_style"], ask)
        # Ghi sau mỗi ca để không mất kết quả khi dừng giữa chừng.
        final = [done.get(r["case_id"], r) for r in results]
        out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in final), encoding="utf-8")
        print(f"{number}/{len(todo)} {case_id} {done[case_id]['status']}")
        if number == 3 and all(done[r["case_id"]]["status"] == "error" for r in todo[:3]):
            parser.error(f"3 ca đầu đều lỗi, dừng: {done[case_id]['reasons'][0]}")

    labels = {row["case_id"]: row["label"] for row in read_jsonl(TRACE / "labels.jsonl")}
    REPORT.write_text(render_report([done.get(r["case_id"], r) for r in results], labels), encoding="utf-8")


if __name__ == "__main__":
    main()
