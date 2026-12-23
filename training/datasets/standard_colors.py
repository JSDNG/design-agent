"""Bảng màu chuẩn: mã hex theo kiểu áo, mỗi hãng một bảng, đọc theo sổ trạng thái.

Thả file FlashPOD của hãng vào `data/bang-mau-chuan/` (không commit) rồi quét (scan_standard_colors.py):
lệnh quét sinh `docs/data/bang-mau-chuan/<hãng>.csv` (kiểu áo, mã màu, tên màu, hex; bỏ Variant ID, không thêm
gì ngoài file gốc) và sổ `trang-thai.json`. Module này chỉ đọc hai thứ đó, nên máy không có file gốc vẫn tra được.
"""

import collections
import csv
import json
import re
from pathlib import Path
from typing import NamedTuple

try:
    from training.datasets.color_names import NAMES
except ModuleNotFoundError:  # script chạy theo đường dẫn file, import theo tên file
    from color_names import NAMES

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data/bang-mau-chuan"  # thả file FlashPOD gốc vào đây
FOLDER = ROOT / "docs/data/bang-mau-chuan"  # bản rút gọn của từng hãng và sổ trạng thái, do lệnh quét sinh
STATUS_PATH = FOLDER / "trang-thai.json"
IN_USE_PATH = FOLDER / "dang-dung.csv"  # cặp kiểu áo × màu đang bán: phạm vi agent nhận
COLUMNS = ["style_code", "product_type", "color_code", "color_name", "hex"]  # cột của một file hãng
# loi: file gốc có dòng đọc không được, chưa dùng. moi: file mới hoặc vừa đổi, chưa training.
# dang_training: đang dựng ca, chấm kiểm chứng. da_training: kiểm chứng đạt, được xuất cùng agent.
STATUSES = ("loi", "moi", "dang_training", "da_training")


class Source(NamedTuple):
    """Bảng chuẩn (bản rút gọn) của một hãng."""
    brand: str
    snapshot: Path
    status: str = "moi"

# Agent nhận mã kiểu áo (G5000, G18500, ...). Tên loại áo của dữ liệu huấn luyện (file đơn) → mã kiểu áo.
# Chỉ cần cho dữ liệu cũ; thêm hãng thì thêm tên loại áo của hãng đó nếu file đơn có (vd. "Comfort Colors Tee": ("C1717",)).
PRODUCT_STYLES = {
    "T-Shirt": ("G5000",),
    "Sweatshirt": ("G18000",),
    "Hoodie": ("G18500",),
    "Youth": ("G5000B", "G18000B", "G18500B"),  # file bán chạy gộp mọi áo trẻ em vào một loại
    "Long Sleeve": ("G2400",),
    "Tank Top": ("G2200",),
    "Comfort Colors Tee": ("C1717",),
}
HEX = re.compile(r"#[0-9a-f]{6}")
# Tone màu áo KHÔNG có trong file gốc: code tính từ độ sáng L* của hex chuẩn. Từ LIGHT_MIN là light,
# tới DARK_MAX là dark, ở giữa là all. Quy tắc do AI chọn, chưa được người duyệt; không dùng để quyết nhãn.
LIGHT_MIN, DARK_MAX = 70, 50
# Chọn tay, thắng quy tắc L*: SPORT GREY (L* ≈ 63) vẫn tính là áo sáng.
TONE_OVERRIDES = {"SPORT GREY": "light"}


def _squash(text):
    return re.sub("[^A-Z]", "", text.upper())


def color_name(code, known_names=NAMES, aliases=None):
    """Tên màu chuẩn của mã màu FlashPOD (vd. ASHGREY_GD → ASH GREY). Không khớp tên nào thì báo lỗi."""
    key = _squash(re.sub(r"_[A-Z]+$", "", code.strip()))
    aliases = dict(aliases or ())
    if key in aliases:
        return aliases[key]
    by_key = {_squash(name): name for name in known_names}
    if key not in by_key:
        raise ValueError(f"Mã màu {code} không khớp tên màu nào; thêm vào aliases của hãng trong "
                         f"trang-thai.json hoặc color_names.NAMES")
    return by_key[key]


def tone_of(name, value):
    """Tone màu áo tính từ hex: light / dark / all."""
    from tools.color_analysis.garment_hex import lightness

    if name in TONE_OVERRIDES:
        return TONE_OVERRIDES[name]
    level = lightness(value)
    return "light" if level >= LIGHT_MIN else "dark" if level <= DARK_MAX else "all"


def parse_raw(rows, aliases=(), known_names=NAMES):
    """Các dòng của một file gốc (list cột) → [bản ghi COLUMNS]. Bỏ phần trên dòng tiêu đề và dòng trống."""
    start = next(i for i, row in enumerate(rows) if row and row[0].strip() == "Style Code") + 1
    records, seen = [], {}
    for row in rows[start:]:
        if not any(cell.strip() for cell in row):
            continue
        style, product, code, value = (cell.strip() for cell in row[:4])
        value = value.lower()
        if not HEX.fullmatch(value):
            raise ValueError(f"{style} {code}: hex không hợp lệ {value!r}")
        name = color_name(code, known_names, aliases)
        if seen.setdefault((style, name), value) != value:
            raise ValueError(f"{style} {name}: hai hex khác nhau {seen[(style, name)]} và {value}")
        records.append({"style_code": style, "product_type": product, "color_code": code,
                        "color_name": name, "hex": value})
    return records


def write_snapshot(records, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(records)


def load_status(path=STATUS_PATH):
    """Sổ trạng thái: {hãng: {raw_file, snapshot, raw_sha256, status, aliases, ...}}. Chưa quét lần nào → {}."""
    path = Path(path)
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def sources(status=None, folder=FOLDER):
    """Các bảng chuẩn dùng được (mọi hãng trừ loi), theo thứ tự trong sổ."""
    status = load_status() if status is None else status
    return tuple(Source(brand, Path(folder) / entry["snapshot"], entry["status"])
                 for brand, entry in status.items() if entry.get("status") != "loi" and entry.get("snapshot"))


def untrained(status=None):
    """Các hãng chưa da_training: chưa được xuất cùng agent."""
    status = load_status() if status is None else status
    return [brand for brand, entry in status.items() if entry.get("status") != "da_training"]


def read_rows(sources_=None):
    """Các dòng của mọi bảng chuẩn, theo thứ tự trong sổ rồi thứ tự trong file; mỗi dòng có thêm cột brand.
    Một mã kiểu áo chỉ được thuộc một hãng."""
    owner, rows = {}, []
    for source in sources() if sources_ is None else sources_:
        with Path(source.snapshot).open(encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                brand = owner.setdefault(row["style_code"], source.brand)
                if brand != source.brand:
                    raise ValueError(f"Mã kiểu áo {row['style_code']} có ở cả {brand} và {source.brand}")
                rows.append({"brand": source.brand, **row})
    return rows


def in_use(path=IN_USE_PATH):
    """{(mã kiểu áo, tên màu)} đang bán. Bảng chuẩn còn giữ màu đã ngừng dùng để tra hex cho ca đã chấm."""
    with Path(path).open(encoding="utf-8") as handle:
        return {(row["style_code"], row["color_name"]) for row in csv.DictReader(handle)}


def in_use_rows(sources_=None, path=IN_USE_PATH):
    """Các dòng bảng chuẩn đang dùng. Cặp đang dùng mà bảng chuẩn không có hex thì báo lỗi."""
    wanted = in_use(path)
    rows = [row for row in read_rows(sources_) if (row["style_code"], row["color_name"]) in wanted]
    missing = wanted - {(row["style_code"], row["color_name"]) for row in rows}
    if missing:
        raise ValueError(f"dang-dung.csv có cặp không có trong bảng chuẩn: {sorted(missing)}")
    return rows


def load(sources_=None):
    """{mã kiểu áo: {tên màu: hex}} gộp từ mọi bảng chuẩn."""
    table = collections.defaultdict(dict)
    for row in read_rows(sources_):
        table[row["style_code"]][row["color_name"]] = row["hex"]
    return dict(table)


def style_codes(product_style, table=None):
    """Mã kiểu áo ứng với loại áo: chính nó nếu là mã kiểu áo, theo PRODUCT_STYLES nếu là tên loại áo, () nếu không có."""
    known = {code for codes in PRODUCT_STYLES.values() for code in codes} | set(table or ())
    return (product_style,) if product_style in known else PRODUCT_STYLES.get(product_style, ())


def code_for(product_style):
    """Đúng một mã kiểu áo của loại áo, hoặc None nếu không có hay có nhiều (vd. Youth)."""
    if product_style in PRODUCT_STYLES:
        codes = PRODUCT_STYLES[product_style]
        return codes[0] if len(codes) == 1 else None
    known = {r["style_code"] for r in read_rows()}
    return product_style if product_style in known else None


def styles_with(table, product_style, name):
    """Các mã kiểu áo của loại áo có màu này trong bảng chuẩn."""
    return [code for code in style_codes(product_style, table) if name in table.get(code, {})]


def for_product(table, product_style):
    """{tên màu: [hex]} của mã kiểu áo, hoặc của loại áo (gộp mọi mã kiểu áo của loại đó). Không có → {}."""
    hexes = collections.defaultdict(set)
    for code in style_codes(product_style, table):
        for name, value in table.get(code, {}).items():
            hexes[name].add(value)
    return {name: sorted(values) for name, values in hexes.items()}


def tones_for_product(table, product_style):
    """{tên màu: tone tính từ hex} của loại áo. Các hex của màu lệch tone nhau thì là all."""
    tones = {}
    for name, values in for_product(table, product_style).items():
        found = {tone_of(name, value) for value in values}
        tones[name] = found.pop() if len(found) == 1 else "all"
    return tones
