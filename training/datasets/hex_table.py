"""Bảng hex màu áo đang dùng tạm: bảng "Mã hex và nguồn" trong docs/data/yeu-cau-bang-mau-hex.md (hex xưởng).

Bảng không ghi hex theo kiểu áo, nên một tên màu dùng chung mọi hex của nó.
"""

import re
from pathlib import Path

PATH = Path(__file__).resolve().parents[2] / "docs/data/yeu-cau-bang-mau-hex.md"


def parse_references(text):
    """{tên màu: [hex]} từ bảng 2 cột; màu ghi null có danh sách rỗng."""
    references = {}
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.startswith("|") and len(cells) == 2 and re.fullmatch(r"[A-Z][A-Z ]+", cells[0]):
            references[cells[0]] = re.findall(r"#[0-9a-f]{6}", cells[1])
    return references


def load(path=PATH):
    return parse_references(path.read_text(encoding="utf-8"))
