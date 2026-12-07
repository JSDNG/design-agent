"""Đọc phạm vi (loại áo, màu) từ docs/data/mau-ban-chay-theo-loai-ao.md."""

import re
from pathlib import Path

PATH = Path(__file__).resolve().parents[2] / "docs/data/mau-ban-chay-theo-loai-ao.md"


def load_scope(path=PATH):
    """{(loại áo, màu)} trong bảng màu bán chạy."""
    scope, group = set(), None
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            group = line[3:].split(" — ")[0]
        elif match := re.match(r"\| \d+ \| ([^|]+?) \|", line):
            scope.add((group, match.group(1)))
    return scope
