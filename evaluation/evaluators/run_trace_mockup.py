"""Chạy agent trên bộ test trace-v0.5 ảnh mockup rồi mới đối chiếu nhãn của hai người chấm mù.

Chạy từ gốc repo:
    python -m evaluation.evaluators.run_trace_mockup run --provider codex [--limit 5] [--workers 4]
    python -m evaluation.evaluators.run_trace_mockup report

run: code đo và áp luật mọi cặp của data/evaluation/cham_trace_v0.5/ban_chay/pairs.jsonl; ca khó gửi AI xem đúng ảnh
mockup người chấm đã xem (images/<cặp>.png), lời dặn của ảnh mockup (vision.PROMPT_VERSIONS["mockup"]). Không đọc
câu trả lời của người chấm. Kết quả ở ban_chay/agent/results-<luật>-<lời dặn>-<đường gọi AI>.jsonl, ghi sau mỗi ca;
chạy lại bỏ qua ca đã xong. Mọi ca nối vào ban_chay/agent/runs.jsonl.

report: đọc nguoi-1.csv, nguoi-2.csv (xuất từ hai trang chấm) và trong-tai.csv nếu có. Nhãn cuối của một cặp là nhãn
hai người cùng chọn; hai người lệch thì lấy nhãn trọng tài (người thứ ba chấm riêng các cặp lệch), chưa có thì cặp đó
không tính điểm và được liệt kê. Ghi labels.jsonl và báo bảng chéo, số khớp, lỗi nặng (người Không hợp, agent Hợp)
trên số ca Không hợp theo mốc tools.release.HEAVY_ERROR_LIMIT (cổng cứng, review 12/12), cùng hai chỉ số chính: bắt được
màu chìm và hạ nhầm màu Hợp. Lần report đầu khoá bộ test cho bản đã đo (ban_chay/agent/da-doi-chieu.json): bản luật hoặc
lời dặn khác không chạy được trên bộ này nữa, phải đo trên bộ test kế tiếp.
"""

import argparse
import collections
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from functools import partial

from agents.color_classifier import decision, vision
from evaluation.evaluators import trace_log
from evaluation.evaluators.run_tool_a import NAMES, read_jsonl
from evaluation.evaluators.run_tool_a import run as run_code
from providers import ai, openai_api
from training.backtracking import analyze_ratings, new_trace
from training.datasets import hex_table

VERSION = new_trace.VERSION
FOLDER = new_trace.BESTSELLER_FOLDER  # bản màu bán chạy (review 12/12 bước 2)
OUT = FOLDER / "agent"
IMAGE_KIND = "mockup"
PROMPT_VERSION = vision.PROMPT_VERSIONS[IMAGE_KIND]
REFEREE = "trong-tai"
LABEL_ORDER = ("hop", "can_nhac", "khong_hop")


def case_from_pair(pair):
    """Cặp của trang chấm thành ca cho code đo (case_id = pair_id, như ảnh và câu trả lời người chấm)."""
    return {"case_id": pair["pair_id"], "design_id": pair["design_id"], "local_path": pair["local_path"],
            "product_style": pair["product_style"], "color_name": pair["color_name"]}


def review(result, images, ask, rules):
    """Ca khó: AI xem ảnh mockup của cặp với lời dặn ảnh mockup; ca code đã quyết giữ nguyên."""
    return vision.review(result, images / f"{result['sample_id']}.png", ask, rules, IMAGE_KIND)


def pending(results, done):
    return [r for r in results if r["status"] == "needs_vision" and r["sample_id"] not in done]


def results_path(rule_version, provider):
    return OUT / f"results-{_tag(rule_version, provider)}.jsonl"


def final_labels(pairs, first, second, referee=None):
    """({cặp: nhãn cuối}, {cặp: lý do chưa có nhãn}). Trọng tài chỉ quyết cặp hai người lệch."""
    referee = referee or {}
    labels, unresolved = {}, {}
    for pair_id in (p["pair_id"] for p in pairs):
        if pair_id not in first or pair_id not in second:
            unresolved[pair_id] = "thiếu người chấm"
        elif first[pair_id] == second[pair_id]:
            labels[pair_id] = first[pair_id]
        elif pair_id in referee:
            labels[pair_id] = referee[pair_id]
        else:
            unresolved[pair_id] = "hai người lệch, chưa có trọng tài"
    return labels, unresolved


def score(results, labels):
    """Đối chiếu kết quả agent với nhãn cuối, chỉ trên cặp có nhãn. Ca lỗi hoặc còn chờ AI: unfinished."""
    scored = [r for r in results if r["sample_id"] in labels]
    finished = [r for r in scored if r["status"] == "completed"]
    table = {label: collections.Counter() for label in LABEL_ORDER}
    for r in finished:
        table[r["label"]][labels[r["sample_id"]]] += 1

    def ids(agent, human):
        return [r["sample_id"] for r in finished if r["label"] in agent and labels[r["sample_id"]] in human]

    return {"cases": len(scored), "matched": sum(r["label"] == labels[r["sample_id"]] for r in finished),
            "khong_hop_cases": sum(labels[r["sample_id"]] == "khong_hop" for r in scored),
            "hop_cases": sum(labels[r["sample_id"]] == "hop" for r in scored),
            "caught": len(ids(("khong_hop",), ("khong_hop",))),
            "heavy_errors": ids(("hop",), ("khong_hop",)), "khong_hop_to_can_nhac": ids(("can_nhac",), ("khong_hop",)),
            "hop_downgraded": ids(("can_nhac", "khong_hop"), ("hop",)),
            "unfinished": [r["sample_id"] for r in scored if r["status"] != "completed"],
            "table": table, "by_source": dict(collections.Counter(r["decision_source"] for r in finished))}


def render(score_, unresolved, limit):
    """Cổng cứng (review 12/12): lỗi nặng ≤ limit số ca Không hợp. Chỉ số chính: bắt được màu chìm, hạ nhầm màu Hợp."""
    cases, khong_hop, hop = score_["cases"], score_["khong_hop_cases"], score_["hop_cases"]
    heavy = len(score_["heavy_errors"])
    share = heavy / khong_hop if khong_hop else 0
    lines = [f"{VERSION} mockup, lời dặn {PROMPT_VERSION}: {cases} cặp có nhãn cuối ({khong_hop} Không hợp, {hop} Hợp); "
             f"code quyết {score_['by_source'].get('code', 0)}, AI quyết {score_['by_source'].get('gpt_vision', 0)}",
             f"Cổng: lỗi nặng {heavy}/{khong_hop} ca Không hợp ({share:.1%}), mốc ≤ {limit:.0%}: "
             f"{'đạt' if khong_hop and share <= limit else 'chưa đạt'}"
             + (f" — {', '.join(score_['heavy_errors'])}" if heavy else ""),
             f"Chỉ số chính: bắt được màu chìm {score_['caught']}/{khong_hop} (agent Không hợp), "
             f"Không hợp → Cân nhắc {len(score_['khong_hop_to_can_nhac'])}; "
             f"hạ nhầm màu Hợp {len(score_['hop_downgraded'])}/{hop}; khớp cả ba nhãn {score_['matched']}/{cases}",
             "Bảng chéo (dòng agent, cột người): " + " | ".join(NAMES[label] for label in LABEL_ORDER)]
    lines += [f"  {NAMES[agent]}: " + " | ".join(str(score_["table"][agent][human]) for human in LABEL_ORDER)
              for agent in LABEL_ORDER]
    if score_["unfinished"]:
        lines.append(f"Chưa có kết quả agent (lỗi hoặc chưa gửi AI), không tính khớp: {', '.join(score_['unfinished'])}")
    if unresolved:
        lines.append(f"Chưa có nhãn cuối ({len(unresolved)}), không tính điểm: "
                     + ", ".join(f"{pair_id} ({why})" for pair_id, why in unresolved.items()))
    return lines


LOCK = OUT / "da-doi-chieu.json"


def check_not_compared(lock, tag):
    """Bộ test đã đối chiếu nhãn cho một bản thì bản khác (luật, lời dặn, đường gọi AI) không được chạy lại trên nó."""
    if lock.exists():
        seen = json.loads(lock.read_text(encoding="utf-8"))["tag"]
        if seen != tag:
            raise SystemExit(f"{VERSION} đã dùng để đo bản {seen}; bản {tag} phải đo trên bộ test kế tiếp "
                             "(review 12/12: chạy một lần, không sửa sau khi xem)")


def mark_compared(lock, tag):
    lock.parent.mkdir(parents=True, exist_ok=True)
    if not lock.exists():
        lock.write_text(json.dumps({"tag": tag}) + "\n", encoding="utf-8")


def _tag(rule_version, provider):
    return f"{rule_version}-{PROMPT_VERSION}-{provider}"


def _write(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def run(provider, workers, limit=None, model=None):
    backend = ai.get(provider)
    if not backend.available():
        raise SystemExit(backend.UNAVAILABLE)
    cases = [case_from_pair(p) for p in read_jsonl(FOLDER / "pairs.jsonl")]
    rules = decision.load_rules()
    check_not_compared(LOCK, _tag(rules["version"], provider))
    out = results_path(rules["version"], provider)
    runs = OUT / "runs.jsonl"
    if out.exists():
        results = read_jsonl(out)
    else:
        timed = run_code(cases, hex_table.hexes, rules)
        results = [r for r, _ in timed]
        code_run = trace_log.new_run_id("tool_a", rules["version"])
        trace_log.append(runs, [trace_log.record(code_run, VERSION, r, ms) for r, ms in timed])
        _write(out, results)
    done = {r["sample_id"]: r for r in results if r["status"] == "completed" and r["decision_source"] == "gpt_vision"}
    todo = pending(results, done)[:limit]
    model = model or openai_api.MODEL
    ask = partial(backend.ask, model=model)
    ai_run = trace_log.new_run_id("tool_b", f"{rules['version']}-{PROMPT_VERSION}-{provider}")

    def one(result):
        start = time.perf_counter()
        reviewed = review(result, FOLDER / "images", ask, decision.rules_for(result["rule_version"]))
        return reviewed, 1000 * (time.perf_counter() - start)

    errors = 0
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(one, r) for r in todo]
        for number, future in enumerate(as_completed(futures), start=1):
            reviewed, ms = future.result()
            done[reviewed["sample_id"]] = reviewed
            errors += reviewed["status"] != "completed"
            trace_log.append(runs, [trace_log.record(ai_run, VERSION, reviewed, ms, model_version=model)])
            _write(out, [done.get(r["sample_id"], r) for r in results])  # ghi sau mỗi ca
            print(f"{number}/{len(todo)} {reviewed['sample_id']} {reviewed['status']}", flush=True)
            if number >= 3 and errors == number:
                pool.shutdown(cancel_futures=True)
                raise SystemExit(f"{number} ca đầu đều lỗi, dừng: {reviewed.get('note')}")
    decided = collections.Counter(r["decision_source"] for r in done.values())
    print(f"{len(cases)} cặp; AI đã xem {decided.get('gpt_vision', 0)}; còn chờ {len(pending(results, done))} → {out}")


def report(provider):
    from tools.release import HEAVY_ERROR_LIMIT

    rules = decision.load_rules()
    out = results_path(rules["version"], provider)
    if not out.exists():
        raise SystemExit(f"Chưa có {out}; chạy run trước")
    pairs = read_jsonl(FOLDER / "pairs.jsonl")
    answers = [analyze_ratings.parse_answers((FOLDER / f"{rater}.csv").read_text(encoding="utf-8"))
               for rater in new_trace.RATERS]
    referee_file = FOLDER / f"{REFEREE}.csv"
    referee = analyze_ratings.parse_answers(referee_file.read_text(encoding="utf-8")) if referee_file.exists() else {}
    labels, unresolved = final_labels(pairs, *answers, referee=referee)
    mark_compared(LOCK, _tag(rules["version"], provider))  # từ đây bộ test này chỉ còn đo được bản này
    _write(FOLDER / "labels.jsonl", [{"case_id": k, "label": v} for k, v in labels.items()])
    print("\n".join(render(score(read_jsonl(out), labels), unresolved, HEAVY_ERROR_LIMIT)))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("run", "report"))
    parser.add_argument("--provider", choices=sorted(ai.PROVIDERS), default=ai.provider_name())
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--limit", type=int, help="số ca khó tối đa gửi AI lần này")
    parser.add_argument("--model")
    args = parser.parse_args()
    if args.command == "run":
        run(args.provider, args.workers, args.limit, args.model)
    else:
        report(args.provider)


if __name__ == "__main__":
    main()
