"""Gửi các ca khó của bộ trace cho GPT rồi đối chiếu nhãn.

Chạy từ gốc repo (sau run_tool_a):
    python -m evaluation.evaluators.run_tool_b                    # chỉ đếm, không gửi gì
    python -m evaluation.evaluators.run_tool_b --send --limit 5   # gửi ảnh design tới OpenAI
Chạy lại sẽ bỏ qua ca đã chấm xong với cùng bản lời dặn (lời dặn ảnh phẳng, vision.PROMPT_VERSIONS["flat"]); mỗi bản ghi results-<bản>.jsonl riêng.
Ảnh gửi đi là ảnh phẳng, chưa phải mockup.
Kết quả chấm theo định dạng cũ (trước hợp đồng dữ liệu) nằm ở results-v0.jsonl, không đọc lại.
Mỗi ca GPT chấm được nối thêm vào <bộ trace đang dùng>/runs.jsonl ngay sau khi chấm (kể cả ca lỗi).
"""

import argparse
import json
import time
from functools import partial

from agents.color_classifier import decision, vision
from evaluation.evaluators import trace_log
from evaluation.evaluators.run_tool_a import CURRENT, NAMES, ROOT, RUNS, TRACE, dataset_version, read_jsonl, summarize
from evaluation.evaluators.run_tool_a import OUT as TOOL_A
from providers import openai_api
from training.backtracking import rating_pairs

OUT = TRACE / "tool_b"
# Bản lời dặn kèm nhà cung cấp: kết quả p6 qua Codex (V2.1) ở results-p6.jsonl, qua API ở results-p6-api.jsonl.
RESULT_TAG = f"{vision.PROMPT_VERSIONS['flat']}-{openai_api.RESULT_TAG}"  # bộ test chấm trên ảnh ghép phẳng


def report_path(version, tag=openai_api.RESULT_TAG):
    """Bộ trước v0.4 dùng chung báo cáo cũ (bằng chứng của agent v0.1); từ v0.4 mỗi bộ một file để không ghi đè.

    Kết quả qua API thêm hậu tố tag, giữ nguyên báo cáo qua Codex.
    """
    if version in ("trace-v0.2", "trace-v0.3"):
        return ROOT / "docs/reports/p06-tool-b-trace.md"
    return ROOT / f"docs/reports/p06-tool-b-{version}{'-' + tag if tag else ''}.md"


REPORT = report_path(CURRENT)


def results_path(prompt_version):
    return OUT / f"results-{prompt_version}.jsonl"


def run_label(rule_version, prompt_version):
    return f"{rule_version}-{prompt_version}"


def pending(results, done):
    return [r for r in results if r["status"] == "needs_vision" and r["sample_id"] not in done]


def render_report(final, labels):
    table = summarize([r for r in final if r["decision_source"] == "gpt_vision"], labels)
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
    parser.add_argument("--send", action="store_true", help="gửi ảnh thật tới OpenAI API (cần OPENAI_API_KEY)")
    parser.add_argument("--limit", type=int, help="số ca tối đa lần này")
    parser.add_argument("--model")
    args = parser.parse_args()

    results = read_jsonl(TOOL_A / "results.jsonl")
    out = results_path(RESULT_TAG)
    done = {r["sample_id"]: r for r in read_jsonl(out) if r["status"] == "completed"} if out.exists() else {}
    todo = pending(results, done)[:args.limit]
    if not args.send:
        print(f"Cần gửi {len(todo)} ảnh. Thêm --send để gửi tới OpenAI.")
        return
    if not openai_api.available():
        parser.error(f"Chưa đặt {openai_api.KEY_ENV}")

    cases = {c["case_id"]: c for c in read_jsonl(TRACE / "cases.jsonl")}
    (TOOL_A / "images").mkdir(parents=True, exist_ok=True)
    model = args.model or openai_api.MODEL
    ask = partial(openai_api.ask, model=model)
    OUT.mkdir(parents=True, exist_ok=True)
    run_id = trace_log.new_run_id("tool_b", run_label(todo[0]["rule_version"] if todo else "none", RESULT_TAG))
    for number, result in enumerate(todo, start=1):
        case_id = result["sample_id"]
        image = TOOL_A / "images" / f"{case_id}.png"
        if not image.exists():
            rating_pairs.render_image({**cases[case_id], "pair_id": case_id}, TOOL_A)
        start = time.perf_counter()
        done[case_id] = vision.review(result, image, ask, decision.rules_for(result["rule_version"]))
        trace_log.append(RUNS, [trace_log.record(run_id, dataset_version(), done[case_id],
                                                 1000 * (time.perf_counter() - start), model_version=model)])
        # Ghi sau mỗi ca để không mất kết quả khi dừng giữa chừng.
        final = [done.get(r["sample_id"], r) for r in results]
        out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in final), encoding="utf-8")
        print(f"{number}/{len(todo)} {case_id} {done[case_id]['status']}")
        if number == 3 and all(done[r["sample_id"]]["status"] == "error" for r in todo[:3]):
            parser.error(f"3 ca đầu đều lỗi, dừng: {done[case_id]['note']}")

    labels = {row["case_id"]: row["label"] for row in read_jsonl(TRACE / "labels.jsonl")}
    REPORT.write_text(render_report([done.get(r["sample_id"], r) for r in results], labels), encoding="utf-8")


if __name__ == "__main__":
    main()
