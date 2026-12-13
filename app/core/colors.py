"""Bảng màu chuẩn: mã kiểu áo → {màu: hex}, đọc từ `configs/colors/`.

`catalog.json` liệt kê từng hãng và file CSV của hãng (cột style_code, product_type, color_code, color_name, hex).
Thêm hãng: thêm file CSV cùng cột và một dòng trong catalog.json, không phải sửa code.
Màu không có trong bảng thì không có hex và không được chấm.
"""

import csv
import json
import re
from pathlib import Path

FOLDER = Path(__file__).resolve().parents[2] / "configs/colors"
POPULAR = FOLDER / "popular.json"
HEX = re.compile(r"#[0-9a-f]{6}")


def load(folder=FOLDER):
    """{mã kiểu áo: {tên màu: hex}} gộp mọi hãng. Một mã kiểu áo chỉ thuộc một hãng; hex phải dạng #rrggbb."""
    folder = Path(folder)
    entries = json.loads((folder / "catalog.json").read_text(encoding="utf-8"))
    table, owner = {}, {}
    for brand, entry in entries.items():
        with (folder / entry["file"]).open(encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                style, name, value = row["style_code"], row["color_name"], row["hex"].strip().lower()
                if owner.setdefault(style, brand) != brand:
                    raise ValueError(f"Mã kiểu áo {style} có ở cả {owner[style]} và {brand}")
                if not HEX.fullmatch(value):
                    raise ValueError(f"{brand} {style} {name}: hex không hợp lệ {value!r}")
                table.setdefault(style, {})[name] = value
    return table


def references(table, style):
    """{tên màu: [hex]} của một mã kiểu áo; {} nếu không có."""
    return {name: [value] for name, value in table.get(style, {}).items()}


def scope(table):
    """{(mã kiểu áo, màu)}: mọi cặp server nhận."""
    return {(style, name) for style, names in table.items() for name in names}


def load_popular(table, path=POPULAR):
    """{mã kiểu áo: [màu]} bán chạy, nhiều đơn trước, đọc từ popular.json (nguồn ghi trong file).

    Mọi kiểu áo và màu phải có trong bảng màu chuẩn `table`, không lặp, số đơn giảm dần: sai thì báo lỗi lúc khởi động.
    """
    entries = json.loads(Path(path).read_text(encoding="utf-8"))["styles"]
    popular = {}
    for style, rows in entries.items():
        if style not in table:
            raise ValueError(f"popular.json: kiểu áo {style} không có trong bảng màu chuẩn")
        names = [row["color"] for row in rows]
        for name in names:
            if name not in table[style]:
                raise ValueError(f"popular.json: {style} {name} không có trong bảng màu chuẩn")
            if names.count(name) > 1:
                raise ValueError(f"popular.json: {style} {name} lặp lại")
        orders = [row["orders"] for row in rows]
        if orders != sorted(orders, reverse=True):
            raise ValueError(f"popular.json: {style} phải xếp theo số đơn giảm dần")
        popular[style] = names
    return popular
