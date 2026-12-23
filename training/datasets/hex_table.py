"""Tra mã hex và tone màu áo theo kiểu áo, từ các bảng màu chuẩn của từng hãng (standard_colors.py).

Nhận mã kiểu áo (G5000, G18500, ...) hoặc tên loại áo của dữ liệu huấn luyện (Hoodie, Youth, ...).

Màu không có trong bảng chuẩn của loại áo thì không có hex: hexes() trả [], tone() trả "".
Tone không có trong file gốc: tính từ hex (standard_colors.tone_of), chưa được người duyệt, không dùng để quyết nhãn.
"""

import functools

try:
    from training.datasets import standard_colors
except ModuleNotFoundError:  # script chạy theo đường dẫn file, import theo tên file
    import standard_colors


@functools.lru_cache(maxsize=None)
def _table(sources):
    return standard_colors.load(sources)


@functools.lru_cache(maxsize=None)
def _hexes(sources, product_style):
    return standard_colors.for_product(_table(sources), product_style)


@functools.lru_cache(maxsize=None)
def _tones(sources, product_style):
    return standard_colors.tones_for_product(_table(sources), product_style)


def load(product_style, sources=None):
    """{tên màu: [hex]} chuẩn của loại áo."""
    return dict(_hexes(tuple(sources or standard_colors.sources()), product_style))


def load_tones(product_style, sources=None):
    """{tên màu: tone màu áo (light / dark / all)} của loại áo, tính từ hex."""
    return dict(_tones(tuple(sources or standard_colors.sources()), product_style))


def scope(sources=None):
    """{(mã kiểu áo, màu)}: mọi cặp agent nhận, là các cặp đang dùng (dang-dung.csv). Truyền sources thì lấy hết bảng đó."""
    if sources is None:
        return {(row["style_code"], row["color_name"]) for row in standard_colors.in_use_rows()}
    table = _table(tuple(sources))
    return {(code, name) for code, colors in table.items() for name in colors}


def hexes(product_style, name):
    """[hex] của một màu thuộc loại áo; [] nếu bảng chuẩn không có."""
    return load(product_style).get(name, [])


def tone(product_style, name):
    """Tone của một màu thuộc loại áo; "" nếu bảng chuẩn không có."""
    return load_tones(product_style).get(name, "")
