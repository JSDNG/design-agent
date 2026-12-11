"""Bảng hex màu áo đang dùng tạm: bảng "Mã hex và nguồn" trong docs/data/yeu-cau-bang-mau-hex.md (hex xưởng).

Bảng không ghi hex theo kiểu áo, nên một tên màu dùng chung mọi hex của nó.
"""

import re
from pathlib import Path

PATH = Path(__file__).resolve().parents[2] / "docs/data/yeu-cau-bang-mau-hex.md"


def parse_references(text):
    """{tên màu: [hex]} từ bảng 3 cột (Màu, Hex, Tone); màu ghi null có danh sách rỗng."""
    references = {}
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.startswith("|") and len(cells) == 3 and re.fullmatch(r"[A-Z][A-Z ]+", cells[0]):
            references[cells[0]] = re.findall(r"#[0-9a-f]{6}", cells[1])
    return references


def parse_tones(text):
    """{tên màu: tone của màu áo (light / dark / all)} theo cột Tone."""
    tones = {}
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.startswith("|") and len(cells) == 3 and cells[2] in ("light", "dark", "all"):
            tones[cells[0]] = cells[2]
    return tones


def load(path=PATH):
    return parse_references(path.read_text(encoding="utf-8"))


def load_tones(path=PATH):
    return parse_tones(path.read_text(encoding="utf-8"))
