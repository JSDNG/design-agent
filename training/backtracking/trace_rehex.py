"""Tạo bộ trace mới từ bản đã khoá, theo bảng màu chuẩn: giữ case_id và đáp án, đổi sang mã kiểu áo và hex chuẩn.

Chạy từ gốc repo: python -m training.backtracking.trace_rehex
Đọc trace-v0.2 (data/evaluation/trace_v0/, không sửa), ghi trace-v0.3 (data/evaluation/trace_v0.3/).
Ca có màu không nằm trong bảng chuẩn thì bỏ, kèm nhãn của nó; danh sách ca bỏ ghi trong manifest.
Bản mới chưa khoá (frozen: null): khoá khi bắt đầu chấm mù.
"""

import collections
import hashlib
import json
from pathlib import Path

from training.datasets import standard_colors

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ("trace-v0.2", ROOT / "data/evaluation/trace_v0")
TARGET = ("trace-v0.3", ROOT / "data/evaluation/trace_v0.3")


def style_code(product_style, color, table):
    """Mã kiểu áo của ca. Loại áo nhiều mã (Youth): mã đầu tiên có màu, các mã có màu phải cùng hex. Không có → None."""
    codes = [code for code in standard_colors.style_codes(product_style, table) if color in table.get(code, {})]
    if not codes:
        return None
    hexes = {table[code][color] for code in codes}
    if len(hexes) > 1:
        raise ValueError(f"{product_style} {color}: các mã {codes} có hex khác nhau {sorted(hexes)}")
    return codes[0]


def rehex(cases, labels, table):
    """(ca mới, nhãn mới, case_id bị bỏ). Nhãn giữ nguyên."""
    kept, dropped = [], []
    for case in cases:
        code = style_code(case["product_style"], case["color_name"], table)
        if code is None:
            dropped.append(case["case_id"])
            continue
        kept.append({"case_id": case["case_id"], "design_id": case["design_id"], "local_path": case["local_path"],
                     "product_style": code, "product_name": case["product_style"],
                     "color_name": case["color_name"], "color_hex": table[code][case["color_name"]]})
    ids = {case["case_id"] for case in kept}
    return kept, [label for label in labels if label["case_id"] in ids], dropped


def manifest(version, previous, cases, labels, dropped, digests):
    return {
        "version": version,
        "cases": len(cases),
        "labels": dict(collections.Counter(label["label"] for label in labels)),
        "sha256": digests,
        "approval": None,
        "note": f"Từ {previous}: đổi sang mã kiểu áo và hex của bảng màu chuẩn, giữ case_id và đáp án; "
                f"bỏ {len(dropped)} ca có màu ngoài bảng chuẩn.",
        "dropped": dropped,
        "previous": previous,
        "frozen": None,
    }


def _read(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def _write(path, rows):
    text = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
    path.write_text(text, encoding="utf-8")
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def main():
    (previous, source), (version, target) = SOURCE, TARGET
    if (target / "manifest.json").exists():
        raise SystemExit(f"{target} đã có; bộ trace chỉ tạo một lần")
    cases, labels, dropped = rehex(_read(source / "cases.jsonl"), _read(source / "labels.jsonl"),
                                   standard_colors.load())
    target.mkdir(parents=True)
    digests = {"cases.jsonl": _write(target / "cases.jsonl", cases),
               "labels.jsonl": _write(target / "labels.jsonl", labels)}
    data = manifest(version, previous, cases, labels, dropped, digests)
    (target / "manifest.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{version}: {len(cases)} ca {data['labels']}, bỏ {len(dropped)} → {target.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
