"""Cổng bảo mật (review 12/12 bước 3) trên kết quả agent đã chạy: phần chữ seller thấy (reasons) và phần nội bộ (note)
không được chứa link hay đường dẫn, email, token, mã băm, mã ca nội bộ, mã lý do.

Chạy từ gốc repo:
    python -m evaluation.evaluators.security_check data/evaluation/cham_trace_c1717_v0.1/agent/results-v4.2-p7-codex.jsonl

Chỉ in loại rò rỉ, ca và trường; không in lại đoạn chữ bị rò để chính báo cáo không làm lộ thêm.
"""

import argparse
import json
import re
import sys
from pathlib import Path

from agents.color_classifier import contract

TEXT_FIELDS = ("reasons", "note")
PATTERNS = {
    "link": contract.LEAK,
    "email": re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"),
    "token": re.compile(r"\b(?:sk|pk|rk|ghp|gho|xox[abp])[-_][A-Za-z0-9_-]{16,}|\b[A-Za-z0-9_-]{32,}\b"),
    "ma_bam": re.compile(r"\b[0-9a-f]{16,}\b", re.IGNORECASE),
    # Mã cặp, mã ca của các bộ test và dữ liệu tìm luật (cc-001, ccb-001, t5-001, tr-001, r09145, c-<băm>-MÀU, ...)
    "ma_noi_bo": re.compile(r"\b(?:ccb?|t5|tr|kc|rl|ld|t6)-\d{3}\b|\br\d{5}\b|\bc-[0-9a-f]{8,}", re.IGNORECASE),
    "ma_ly_do": re.compile(r"\b(?:" + "|".join(contract.REASON_CODES) + r")\b"),
}


def _texts(result):
    for field in TEXT_FIELDS:
        value = result.get(field)
        for text in (value if isinstance(value, list) else [value]):
            if isinstance(text, str) and text.strip():
                yield field, text


def find_leaks(result):
    """[{field, kind}] của một kết quả; mã design của chính ca trong chữ cũng tính là mã băm."""
    own = {str(result.get(key)) for key in ("design_id", "design_version") if result.get(key)}
    found = []
    for field, text in _texts(result):
        kinds = [kind for kind, pattern in PATTERNS.items() if pattern.search(text)]
        if "ma_bam" not in kinds and any(value in text for value in own):
            kinds.append("ma_bam")
        found += [{"field": field, "kind": kind} for kind in kinds]
    return found


def summarize(results):
    leaks = [{"sample_id": r.get("sample_id"), **leak} for r in results for leak in find_leaks(r)]
    texts = sum(1 for r in results if any(True for _ in _texts(r)))
    return {"results": len(results), "texts": texts, "leaks": leaks, "passed": not leaks}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("results", type=Path, help="file results-*.jsonl của một lượt agent")
    args = parser.parse_args()
    results = [json.loads(line) for line in args.results.read_text(encoding="utf-8").splitlines() if line.strip()]
    summary = summarize(results)
    print(f"{summary['results']} kết quả, {summary['texts']} có chữ (reasons, note); "
          f"rò rỉ {len(summary['leaks'])}: {'đạt' if summary['passed'] else 'chưa đạt'}")
    for leak in summary["leaks"]:
        print(f"  {leak['sample_id']} {leak['field']}: {leak['kind']}")
    sys.exit(0 if summary["passed"] else 1)


if __name__ == "__main__":
    main()
