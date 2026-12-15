"""Thử lời dặn GPT trên dữ liệu tìm luật, trước khi duyệt và đưa vào agent (bước B4 của kế hoạch training lại).

Chạy từ gốc repo:
    python -m training.backtracking.prompt_trial select            # chọn ca luật v4.2 gửi GPT, dựng ảnh mockup (không gửi gì)
    python -m training.backtracking.prompt_trial send --prompt p7 --provider codex [--workers 4] [--limit 5] [--run 2]
    python -m training.backtracking.prompt_trial report            # bảng nhãn người × GPT cho mỗi bản, trang ca lệch

GPT xem design trên mockup trơn G5000 cùng tên màu, như agent; không còn ảnh ghép phẳng nên các lời dặn viết cho ảnh
phẳng (p4, p5, p6) đã bỏ, kết quả cũ của chúng vẫn nằm trong thư mục. Kết quả ghi results-<bản>-mockup.jsonl (lần chạy
sau: -runN). --provider: openai (OPENAI_API_KEY) hoặc codex (codex exec, tài khoản ChatGPT đã đăng nhập); bỏ trống
theo AGENT_AI_PROVIDER.

Không đụng bộ test. Bản mới đọc nguyên văn khối lời dặn từ file md của nó (p7: loi-dan-gpt-p7.md). Ca được chọn đúng như
agent làm: tool A (decision.classify) với luật v4.2 trên hex chuẩn; ca nào luật không tự quyết thì gửi GPT. GPT không
thấy nhãn; nhãn người chỉ đọc ở bước report. Kết quả ghi sau mỗi ca, chạy lại thì bỏ qua ca đã chấm xong (ca lỗi được
gửi lại).
"""

import argparse
import collections
import html
import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from functools import partial
from pathlib import Path

from agents.color_classifier import contract, decision, vision
from providers import ai, openai_api
from tools.contrast_analysis import exposed
from tools.image_analysis import load_design
from training.datasets import design_store

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / "data/evaluation/thu_loi_dan"
RULES = ROOT / "configs/rules-v4.2.json"
LIGHTNESS_DELTA = 15  # phần in có |ΔL*| < 15 (l15 của luật v4.2), điền vào lời dặn
IMAGES = "images-mockup"  # thư mục ảnh trong FOLDER: design trên mockup trơn
MAX_RUNS = 5  # số lần chạy lại tối đa cùng một lời dặn (đo độ ổn định)
NAMES = {"hop": "Hợp", "can_nhac": "Cân nhắc", "khong_hop": "Không hợp", None: "Lỗi"}


P7_SOURCE = ROOT / "training/rules/loi-dan-gpt-p7.md"


def prompt_block(path):
    """Khối ```text đầu tiên dưới mục "## Lời dặn" của file lời dặn (nguyên văn, chưa điền)."""
    text = Path(path).read_text(encoding="utf-8")
    section = text.split("\n## Lời dặn\n", 1)[1]
    return section.split("```text\n", 1)[1].split("\n```", 1)[0] + "\n"


def build_prompt_p7(code_result, lightness_percent, source=P7_SOURCE):
    """Lời dặn p7 (Fable soạn 13/12/2026, duyệt 14/12/2026), đọc nguyên văn từ training/rules/loi-dan-gpt-p7.md.

    Agent chép nguyên văn khối này ở vision.PROMPT_TEMPLATE (test kiểm hai bản trùng nhau)."""
    bands = contract.SCORE_BANDS
    return prompt_block(source).format(
        color_id=code_result["color_id"], product_style=code_result["product_style"],
        hop_low=bands["hop"][0], hop_high=bands["hop"][1],
        can_nhac_low=bands["can_nhac"][0], can_nhac_high=bands["can_nhac"][1],
        khong_hop_low=bands["khong_hop"][0], khong_hop_high=bands["khong_hop"][1],
        max_reasons=contract.MAX_REASONS,
        submerged_percent=f"{code_result['metrics']['submerged_area_percent']:.0f}",
        lightness_close_percent=f"{lightness_percent:.0f}")


PROMPTS = {"p7": build_prompt_p7}


def answer_to_result(code_result, ask, prompt_version, lightness_percent, rules, image=None):
    """Như vision.review, nhưng với lời dặn chọn được. Lỗi GPT hay câu trả lời sai: status error, không nhãn."""
    prompt = PROMPTS[prompt_version](code_result, lightness_percent)
    base = {**code_result, "prompt_version": prompt_version}
    try:
        answer = vision.validate(ask(image, prompt, vision.SCHEMA))
    except (vision.ProviderError, ValueError) as error:
        return {**base, "status": "error", "label": None, "note": f"Chưa chấm được: {error}"}
    result = {**base, **answer, "status": "completed", "decision_source": "gpt_vision"}
    result.pop("note", None)
    return vision.guard(result, rules)


def summarize(results, labels):
    """Bảng nhãn GPT × nhãn người và các danh sách ca cần xem."""
    table = collections.defaultdict(collections.Counter)
    found = {"serious": [], "khong_hop_to_can_nhac": [], "hop_downgraded": [], "errors": []}
    for result in results:
        case_id, human = result["case_id"], labels[result["case_id"]]
        if result["status"] != "completed":
            found["errors"].append(case_id)
            continue
        table[result["label"]][human] += 1
        if human == "khong_hop" and result["label"] == "hop":
            found["serious"].append(case_id)
        elif human == "khong_hop" and result["label"] == "can_nhac":
            found["khong_hop_to_can_nhac"].append(case_id)
        elif human == "hop" and result["label"] != "hop":
            found["hop_downgraded"].append(case_id)
    return {"table": table, **found}


def _read(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []


def _write(path, rows):
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def _measure(case, rules):
    rgba = load_design.load_rgba(design_store.ensure(ROOT / f"data/designs/{case['design']}.png"))
    identity = decision.identity(case["case_id"], case["design"][:16], case["design"], case["product_style"],
                                 case["color_name"])
    result = decision.classify(rgba, identity, [case["hex"]], rules)
    lightness = 100 * exposed.submerged_share(rgba, case["hex"], LIGHTNESS_DELTA, "lightness")
    return {**result, "case_id": case["case_id"], "hex": case["hex"], "design": case["design"],
            "lightness15_percent": round(lightness, 2)}


def select(folder=FOLDER):
    """Ca luật v4.2 không tự quyết trong dữ liệu tìm luật; dựng ảnh trên mockup trơn. Không đọc nhãn ở đây."""
    from training.backtracking import rule_v4_2

    rules = decision.load_rules(RULES)
    cases = rule_v4_2.load_cases()
    with ThreadPoolExecutor(max_workers=4) as pool:
        measured = list(pool.map(partial(_measure, rules=rules), cases))
    hard = [m for m in measured if m["status"] == "needs_vision"]
    _write(folder / "cases.jsonl", hard)
    mockups(folder)
    decided = collections.Counter(m["label"] for m in measured if m["status"] == "completed")
    print(f"{len(cases)} ca: luật tự quyết {dict(decided)}, gửi GPT {len(hard)} → {folder / 'cases.jsonl'}")


def results_name(prompt_version, run=1):
    """Lần chạy 1: results-<bản>-mockup.jsonl; lần sau thêm -runN để đo độ ổn định mà không ghi đè."""
    stem = f"results-{prompt_version}-mockup"
    return f"{stem}.jsonl" if run == 1 else f"{stem}-run{run}.jsonl"


def flips(first, second):
    """Ca chấm xong ở cả hai lần mà nhãn khác nhau: {case_id: (nhãn lần đầu, nhãn lần sau)}."""
    def labels(results):
        return {r["case_id"]: r["label"] for r in results if r["status"] == "completed"}

    a, b = labels(first), labels(second)
    return {case_id: (a[case_id], b[case_id]) for case_id in a if case_id in b and a[case_id] != b[case_id]}


def mockups(folder=FOLDER):
    """Ảnh mỗi ca trên mockup chuẩn G5000 cùng tên màu (bảng chuẩn: cùng tên màu cùng hex ở mọi kiểu áo)."""
    from training.datasets import hex_table, standard_mockups

    cases = _read(folder / "cases.jsonl")
    table = standard_mockups.rows()
    missing = [c["case_id"] for c in cases if c["color_id"] not in table
               or hex_table.hexes(standard_mockups.STYLE, c["color_id"]) != [c["hex"]]]
    if missing:
        raise SystemExit(f"Ca không có mockup cùng hex: {', '.join(missing)}")
    for case in cases:
        standard_mockups.compose(design_store.ensure(ROOT / f"data/designs/{case['design']}.png"), case["color_id"],
                                 folder / IMAGES / f"{case['case_id']}.png", table=table)
    print(f"{len(cases)} ảnh mockup → {folder / IMAGES}")


def send(prompt_version, workers, limit=None, model=None, folder=FOLDER, provider=None, run=1):
    backend = ai.get(provider or ai.provider_name())
    if not backend.available():
        raise SystemExit(backend.UNAVAILABLE)
    cases = _read(folder / "cases.jsonl")
    if not cases:
        raise SystemExit("Chưa có cases.jsonl; chạy select trước")
    images = folder / IMAGES
    if not all((images / f"{c['case_id']}.png").exists() for c in cases):
        raise SystemExit(f"Thiếu ảnh trong {images}; chạy select trước")
    out = folder / results_name(prompt_version, run)
    done = {r["case_id"]: r for r in _read(out) if r["status"] == "completed"}
    todo = [c for c in cases if c["case_id"] not in done][:limit]
    rules = decision.load_rules(RULES)
    ask = partial(backend.ask, model=model or openai_api.MODEL)

    def one(case):
        image = images / f"{case['case_id']}.png"
        return answer_to_result(case, ask, prompt_version, case["lightness15_percent"], rules, image)

    errors = 0
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(one, case): case["case_id"] for case in todo}
        for number, future in enumerate(as_completed(futures), start=1):
            result = future.result()
            done[result["case_id"]] = result
            errors += result["status"] != "completed"
            _write(out, [done[c["case_id"]] for c in cases if c["case_id"] in done])  # ghi sau mỗi ca
            print(f"{prompt_version} {number}/{len(todo)} {result['case_id']} {result['status']} {result.get('label')}",
                  flush=True)
            if number >= 3 and errors == number:
                pool.shutdown(cancel_futures=True)
                raise SystemExit(f"{number} ca đầu đều lỗi, dừng: {result.get('note')}")


def _labels():
    from training.backtracking import rule_v4_2

    return {c["case_id"]: c["label"] for c in rule_v4_2.load_cases()}


def report(folder=FOLDER):
    labels = _labels()
    cases = {c["case_id"]: c for c in _read(folder / "cases.jsonl")}
    humans = collections.Counter(labels[c] for c in cases)
    lines = [f"Ca gửi GPT: {len(cases)} (người: {dict(humans)})"]
    by_version = {}
    for version, run in ((v, n) for v in PROMPTS for n in range(1, MAX_RUNS + 1)):
        results = _read(folder / results_name(version, run))
        if not results:
            continue
        name = version
        if run > 1:
            first = _read(folder / results_name(version))
            changed = flips(first, results)
            name = f"{name} lần {run}"
            lines.append(f"\n{name}: đổi nhãn so với lần 1: {len(changed)} ca"
                         + "".join(f"\n  {c}: {NAMES[a]} → {NAMES[b]} (người {NAMES[labels[c]]})"
                                   for c, (a, b) in sorted(changed.items())))
        version = name
        by_version[version] = {r["case_id"]: r for r in results}
        s = summarize(results, labels)
        lines.append(f"\n{version}: chấm {len(results) - len(s['errors'])}/{len(cases)}, lỗi {len(s['errors'])}")
        for label in ("hop", "can_nhac", "khong_hop"):
            row = s["table"][label]
            lines.append(f"  GPT {NAMES[label]:<9} | người Hợp {row['hop']:>3} | Cân nhắc {row['can_nhac']:>3} | "
                         f"Không hợp {row['khong_hop']:>3}")
        lines.append(f"  lỗi nặng (Không hợp → Hợp): {len(s['serious'])}; Không hợp → Cân nhắc: "
                     f"{len(s['khong_hop_to_can_nhac'])}; Hợp bị hạ: {len(s['hop_downgraded'])}/{humans['hop']}")
    print("\n".join(lines))
    (folder / "index.html").write_text(render_page(cases, labels, by_version), encoding="utf-8")
    print(f"trang: {folder / 'index.html'}")


def _answer_line(version, answer):
    score = "" if answer.get("score") is None else f" {answer['score']}/10"
    reason = " / ".join(answer.get("reasons") or [answer.get("note", "")])
    return f"<p><b>{version}: {NAMES[answer.get('label')]}{score}</b> {html.escape(reason)}</p>"


def render_page(cases, labels, by_version):
    """Ca có ít nhất một bản GPT chấm khác người; lỗi nặng lên đầu."""
    def rank(case_id):
        verdicts = [r.get("label") for r in (v.get(case_id) for v in by_version.values()) if r]
        return (0 if labels[case_id] == "khong_hop" and "hop" in verdicts else 1, case_id)

    cards = []
    for case_id in sorted(cases, key=rank):
        answers = {v: rows.get(case_id) for v, rows in by_version.items()}
        if all(a is None or a.get("label") == labels[case_id] for a in answers.values()):
            continue
        case = cases[case_id]
        parts = "".join(_answer_line(version, answer) for version, answer in answers.items() if answer)
        cards.append(f'<article><img src="{IMAGES}/{case_id}.png" loading="lazy" alt="">'
                     f'<p><b>Người: {NAMES[labels[case_id]]}</b> · {html.escape(case["product_style"])} · '
                     f'{html.escape(case["color_id"])}</p>{parts}<small>{case_id}</small></article>')
    style = ("body{margin:20px;font-family:system-ui;background:#f4f4f4}main{display:grid;gap:14px;"
             "grid-template-columns:repeat(auto-fill,minmax(300px,1fr))}article{background:#fff;padding:10px;"
             "border-radius:10px}img{width:100%}p{margin:6px 0;font-size:14px}")
    return (f'<!doctype html><html lang="vi"><head><meta charset="utf-8"><title>Thử lời dặn GPT</title>'
            f'<style>{style}</style></head><body><h1>Ca GPT chấm khác người ({len(cards)})</h1>'
            f'<p>Dữ liệu tìm luật, ca luật v4.2 gửi GPT. Lỗi nặng (người Không hợp, GPT Hợp) lên đầu.</p>'
            f'<main>{"".join(cards)}</main></body></html>')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("select", "send", "report"))
    parser.add_argument("--prompt", choices=sorted(PROMPTS), default="p7")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--model")
    parser.add_argument("--provider", choices=sorted(ai.PROVIDERS))
    parser.add_argument("--run", type=int, default=1, choices=range(1, MAX_RUNS + 1),
                        help="lần chạy; lần 2 trở đi ghi file riêng để đo độ ổn định")
    args = parser.parse_args()
    if args.command == "select":
        select()
    elif args.command == "send":
        send(args.prompt, args.workers, args.limit, args.model, provider=args.provider, run=args.run)
    else:
        report()


if __name__ == "__main__":
    main()
