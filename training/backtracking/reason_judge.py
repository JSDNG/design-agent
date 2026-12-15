"""Hiệu chỉnh AI chấm câu lý do của agent (review 12/12 bước 3): trục "Đúng" tính bằng code; AI chỉ chấm câu lý do,
và chỉ được tin khi khớp người ≥ 85% trên ít nhất 30 ca.

Chạy từ gốc repo:
    python -m training.backtracking.reason_judge page                    # 30 ca, trang cho người chấm lý do Đúng / Sai
    python -m training.backtracking.reason_judge send --provider codex   # AI chấm cùng 30 ca (cần file lời dặn)
    python -m training.backtracking.reason_judge agree                   # sau khi có answers.csv của người
    python -m training.backtracking.reason_judge page --round 2          # đợt 2: 20 ca thật + 10 ca tráo lý do
    python -m training.backtracking.reason_judge send --round 2 --provider codex
    python -m training.backtracking.reason_judge agree --round 2 --provider codex

Ca lấy từ dữ liệu tìm luật (156 ca khó, câu trả lời p7 trên ảnh mockup ở data/evaluation/thu_loi_dan/), không từ bộ
test: nửa ca p7 chấm khớp nhãn người, nửa không khớp, để có cả lý do sai. Lý do "Đúng" khi nó nói đúng phần design bị
chìm hoặc kém nổi trên ảnh (đúng phần, đúng màu trên đúng màu áo) và không bịa phần không có; "Sai" khi nói sai phần,
sai màu, hoặc nêu thứ không thấy trên ảnh.

Đợt 2 (15/12/2026): ở đợt 1 người chấm cả 30 câu là Đúng, nên khớp 29/30 chưa cho thấy AI bắt được lý do sai. Đợt 2
lấy ca chưa dùng ở đợt 1: 20 ca thật, ưu tiên ca p7 hạ nhầm màu Hợp (lý do hay nói phần "chìm" mà vẫn rõ), rồi ca lệch
nhãn khác, rồi ca khớp; cộng 10 ca tráo: ảnh của một ca, nhãn và lý do của một ca khác trên màu áo khác (chắc chắn Sai).
Người chấm không biết ca nào bị tráo: trang chỉ có ảnh, màu, nhãn, lý do; khoá tráo nằm trong pairs.jsonl, không gửi
file này cho người chấm. Lời dặn cho AI chấm do phiên Fable soạn trong training/rules/cham-ly-do.md
(giao việc: training/rules/giao-viec-cham-ly-do.md); thiếu file thì send dừng trước khi gọi AI.
"""

import argparse
import hashlib
import json
import shutil
from concurrent.futures import ThreadPoolExecutor, as_completed
from functools import partial
from pathlib import Path

from providers import ai, openai_api
from training.backtracking import prompt_trial

ROOT = Path(__file__).resolve().parents[2]
SOURCE = prompt_trial.FOLDER  # data/evaluation/thu_loi_dan
ANSWERS = SOURCE / prompt_trial.results_name("p7")
IMAGES = SOURCE / prompt_trial.IMAGES
FOLDER = ROOT / "data/evaluation/cham_ly_do"
FOLDERS = {1: FOLDER, 2: ROOT / "data/evaluation/cham_ly_do_2"}
REAL, SWAPPED = 20, 10
RULES = ROOT / "training/rules/cham-ly-do.md"
TEMPLATE = Path(__file__).with_name("reason_judge.html")
TOTAL = 30
AGREEMENT_TARGET = 0.85
VERDICTS = ("dung", "sai")
NAMES = {"hop": "Hợp", "can_nhac": "Cân nhắc", "khong_hop": "Không hợp"}
SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["verdict", "note"],
    "properties": {"verdict": {"type": "string", "enum": list(VERDICTS)}, "note": {"type": "string"}},
}


def _order(case_id):
    return hashlib.sha256(f"ly-do|{case_id}".encode()).hexdigest()


def select(answers, labels, total=TOTAL):
    """total ca có lý do (nhãn khác Hợp, đã chấm xong): nửa p7 khớp nhãn người, nửa không; thiếu bên nào bù bên kia."""
    reasoned = sorted((a for a in answers if a["status"] == "completed" and a["label"] != "hop" and a["reasons"]
                       and a["case_id"] in labels), key=lambda a: _order(a["case_id"]))
    matching = [a for a in reasoned if a["label"] == labels[a["case_id"]]]
    other = [a for a in reasoned if a["label"] != labels[a["case_id"]]]
    half = total // 2
    picked = matching[:half] + other[:total - half]
    picked += [a for a in matching + other if a not in picked][:total - len(picked)]
    return sorted(picked, key=lambda a: _order(a["case_id"]))


def _usable(answer, labels):
    return answer["status"] == "completed" and answer["label"] != "hop" and answer["reasons"] and answer["case_id"] in labels


def select_with_swaps(answers, labels, cases, exclude, real=REAL, swapped=SWAPPED):
    """Đợt 2: real ca thật (p7 hạ nhầm Hợp trước, rồi lệch nhãn khác, rồi khớp) và swapped ca tráo lý do của ca khác
    trên màu áo khác; bỏ ca trong exclude. Mỗi ca: case_id, label, reasons, swapped_from (None nếu là ca thật)."""
    pool = sorted((a for a in answers if _usable(a, labels) and a["case_id"] not in exclude),
                  key=lambda a: _order(a["case_id"]))

    def priority(a):
        human = labels[a["case_id"]]
        return 0 if human == "hop" else 1 if a["label"] != human else 2

    chosen = sorted(pool, key=lambda a: (priority(a), _order(a["case_id"])))[:real]
    rest = [a for a in pool if a not in chosen][:swapped]
    picked = [{"case_id": a["case_id"], "label": a["label"], "reasons": a["reasons"], "swapped_from": None}
              for a in chosen]
    for n, target in enumerate(rest):
        others = rest[n + 1:] + rest[:n]
        donor = next((d for d in others if cases[d["case_id"]]["color_id"] != cases[target["case_id"]]["color_id"]), None)
        if donor is None:
            continue
        picked.append({"case_id": target["case_id"], "label": donor["label"], "reasons": donor["reasons"],
                       "swapped_from": donor["case_id"]})
    return sorted(picked, key=lambda p: _order(f"2|{p['case_id']}"))


def build_prompt(case, rules=RULES):
    if not Path(rules).exists():
        raise SystemExit(f"Chưa có {rules}: lời dặn AI chấm lý do do phiên Fable soạn "
                         "(training/rules/giao-viec-cham-ly-do.md)")
    reasons = "\n".join(f"- {reason}" for reason in case["reasons"])
    return prompt_trial.prompt_block(Path(rules)).format(
        color_id=case["color_id"], product_style=case["product_style"], label_name=NAMES[case["label"]],
        reasons=reasons)


def agreement(human, ai_verdicts, target=AGREEMENT_TARGET, minimum=TOTAL):
    shared = sorted(set(human) & set(ai_verdicts))
    same = sum(human[k] == ai_verdicts[k] for k in shared)
    rate = same / len(shared) if shared else 0
    return {"shared": len(shared), "same": same, "rate": rate,
            "disagree": [k for k in shared if human[k] != ai_verdicts[k]],
            "trusted": len(shared) >= minimum and rate >= target}


def _read(path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines()] if Path(path).exists() else []


def _write(path, rows):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def page(round_number=1):
    folder = FOLDERS[round_number]
    if (folder / "pairs.jsonl").exists():
        raise SystemExit(f"Đã có {folder}; không tạo lại để câu trả lời không lệch ca.")
    cases = {c["case_id"]: c for c in _read(SOURCE / "cases.jsonl")}
    labels = prompt_trial._labels()
    if round_number == 1:
        picked = [a | {"swapped_from": None} for a in select(_read(ANSWERS), labels)]
        prefix, store = "ld", "reason-judge"
    else:
        used = {p["case_id"] for p in _read(FOLDER / "pairs.jsonl")}
        picked = select_with_swaps(_read(ANSWERS), labels, cases, used)
        prefix, store = f"ld{round_number}", f"reason-judge-{round_number}"
    (folder / "images").mkdir(parents=True, exist_ok=True)
    pairs = []
    for n, item in enumerate(picked, start=1):
        pair_id = f"{prefix}-{n:03d}"
        case = cases[item["case_id"]]
        shutil.copyfile(IMAGES / f"{item['case_id']}.png", folder / "images" / f"{pair_id}.png")
        pairs.append({"pair_id": pair_id, "case_id": item["case_id"], "color_id": case["color_id"],
                      "product_style": case["product_style"], "label": item["label"], "reasons": item["reasons"],
                      **({"swapped_from": item["swapped_from"]} if item["swapped_from"] else {})})
    _write(folder / "pairs.jsonl", pairs)
    shown = [{"id": p["pair_id"], "color": p["color_id"], "label": NAMES[p["label"]], "reasons": p["reasons"]}
             for p in pairs]
    page_text = TEMPLATE.read_text(encoding="utf-8").replace('const STORE = "reason-judge";', f'const STORE = "{store}";')
    (folder / "index.html").write_text(page_text.replace("__DATA__", json.dumps(shown, ensure_ascii=False)),
                                       encoding="utf-8")
    swapped = sum("swapped_from" in p for p in pairs)
    print(f"{len(pairs)} ca ({len(pairs) - swapped} thật, {swapped} tráo) → {folder / 'index.html'}; "
          "chỉ gửi index.html và images/, không gửi pairs.jsonl")


def send(provider, workers, model=None, folder=FOLDER):
    pairs = _read(folder / "pairs.jsonl")
    if not pairs:
        raise SystemExit("Chưa có pairs.jsonl; chạy page trước")
    prompts = {p["pair_id"]: build_prompt(p) for p in pairs}  # thiếu lời dặn thì dừng trước khi gọi AI
    backend = ai.get(provider)
    if not backend.available():
        raise SystemExit(backend.UNAVAILABLE)
    ask = partial(backend.ask, model=model or openai_api.MODEL)
    out = folder / f"ai-{provider}.jsonl"
    done = {r["pair_id"]: r for r in _read(out) if r.get("verdict") in VERDICTS}

    def one(pair):
        try:
            answer = ask(folder / "images" / f"{pair['pair_id']}.png", prompts[pair["pair_id"]], SCHEMA)
            if answer.get("verdict") not in VERDICTS:
                raise ValueError(f"verdict={answer.get('verdict')!r}")
            return {"pair_id": pair["pair_id"], **answer}
        except Exception as error:  # noqa: BLE001 — ghi lỗi từng ca, chạy lại gửi lại ca lỗi
            return {"pair_id": pair["pair_id"], "verdict": None, "note": f"Lỗi: {error}"}

    todo = [p for p in pairs if p["pair_id"] not in done]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for number, future in enumerate(as_completed([pool.submit(one, p) for p in todo]), start=1):
            result = future.result()
            done[result["pair_id"]] = result
            _write(out, [done[p["pair_id"]] for p in pairs if p["pair_id"] in done])
            print(f"{number}/{len(todo)} {result['pair_id']} {result['verdict']}", flush=True)


def agree(provider, folder=FOLDER):
    from training.backtracking import label_examples

    human = {k: v["verdict"] for k, v in
             label_examples.parse_answers((folder / "answers.csv").read_text(encoding="utf-8")).items()}
    ai_verdicts = {r["pair_id"]: r["verdict"] for r in _read(folder / f"ai-{provider}.jsonl") if r["verdict"]}
    report = agreement(human, ai_verdicts)
    print(f"Người và AI cùng chấm {report['shared']} ca; khớp {report['same']} ({report['rate']:.0%}); mốc "
          f"≥ {AGREEMENT_TARGET:.0%} trên ≥ {TOTAL} ca: {'tin được' if report['trusted'] else 'chưa tin được'}")
    for pair_id in report["disagree"]:
        print(f"  lệch {pair_id}: người {human[pair_id]}, AI {ai_verdicts[pair_id]}")
    swapped = [p["pair_id"] for p in _read(folder / "pairs.jsonl") if p.get("swapped_from")]
    if swapped:
        print(f"Ca tráo lý do (chắc chắn Sai): người chấm Sai {sum(human.get(k) == 'sai' for k in swapped)}/"
              f"{len(swapped)}, AI chấm Sai {sum(ai_verdicts.get(k) == 'sai' for k in swapped)}/{len(swapped)}")
    print(f"Người chấm Sai {sum(v == 'sai' for v in human.values())}/{len(human)} ca")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("page", "send", "agree"))
    parser.add_argument("--provider", choices=sorted(ai.PROVIDERS), default=ai.provider_name())
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--model")
    parser.add_argument("--round", type=int, choices=sorted(FOLDERS), default=1, help="đợt chấm (2: có ca tráo lý do)")
    args = parser.parse_args()
    if args.command == "page":
        page(args.round)
    elif args.command == "send":
        send(args.provider, args.workers, args.model, FOLDERS[args.round])
    else:
        agree(args.provider, FOLDERS[args.round])


if __name__ == "__main__":
    main()
