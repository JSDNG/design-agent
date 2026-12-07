"""Đọc file gốc "bảng màu bán chạy theo loại áo": đơn đã fulfill theo design x màu x loại áo."""

import collections
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE_PATH = ROOT / "data/bảng màu bán chạy theo loại áo.csv"
MIN_SOLD = 3


def load_rows(path=BASE_PATH):
    with path.open(encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def has_value(cell):
    return cell.strip() not in ("", "NULL")


def front_only_orders(rows, normalize):
    """{(url, loại áo, màu): số đơn} của design chỉ in mặt trước, gộp các cách viết tên màu."""
    orders = collections.Counter()
    for row in rows:
        if has_value(row["design_front"]) and not has_value(row["design_back"]):
            key = row["design_front"], row["shirt_type"], normalize(row["color_norm"])
            orders[key] += int(row["qty_ff"])
    return orders


def color_totals(rows, normalize, unmatched):
    totals = collections.defaultdict(collections.Counter)
    for row in rows:
        totals[row["shirt_type"]][normalize(row["color_norm"]) or unmatched] += int(row["qty_ff"])
    return totals
