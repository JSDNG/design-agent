"""Quét thư mục bảng màu chuẩn: thả file FlashPOD vào `data/bang-mau-chuan/` rồi chạy (từ gốc repo):

    python -m training.datasets.scan_standard_colors                      # quét, dựng, in việc tiếp theo
    python -m training.datasets.scan_standard_colors --set Gildan dang_training
    python -m training.datasets.scan_standard_colors --set Gildan da_training --note "agent v0.2.0, trace-v0.3"

Mỗi file *.csv trong thư mục là bảng chuẩn của một hãng; tên hãng lấy theo phần sau dấu " - " cuối của tên file
(vd. "FlashPOD_Variant ID - Variant ID - Gildan.csv" → Gildan). Lệnh quét:
- dựng bản rút gọn `docs/data/bang-mau-chuan/<hãng>.csv` và ghi sổ `docs/data/bang-mau-chuan/trang-thai.json`;
- file mới hoặc file gốc đổi (mã băm khác) → trạng thái moi: phải training (dựng ca, chấm kiểm chứng) lại;
- file đọc không được (mã màu lạ, hex sai, một kiểu áo × màu hai hex) → loi, kèm câu lỗi; hãng khác vẫn dựng.
  Mã màu viết tắt thì thêm vào "aliases" của hãng trong trang-thai.json rồi quét lại;
- hãng có trong sổ mà máy không có file gốc thì giữ nguyên (máy khác vẫn dùng được bản rút gọn);
- một mã kiểu áo nằm ở hai hãng thì dừng, không ghi gì.
Trạng thái dang_training / da_training do người đặt bằng --set khi làm xong từng bước.
"""

import argparse
import csv
import datetime
import hashlib
import json
import re
from pathlib import Path

try:
    from training.datasets import standard_colors
    from training.datasets.color_names import NAMES
except ModuleNotFoundError:  # script chạy theo đường dẫn file, import theo tên file
    import standard_colors
    from color_names import NAMES

NEXT_STEP = {
    "loi": "sửa lỗi: thêm mã viết tắt vào aliases của hãng trong trang-thai.json "
           "hoặc tên màu vào color_names.py, rồi quét lại",
    "moi": "dựng ca và chấm kiểm chứng (docs/phases/training-lai-theo-bang-mau-chuan.md), "
           "rồi --set <hãng> dang_training",
    "dang_training": "chấm kiểm chứng đạt thì --set <hãng> da_training",
    "da_training": "không cần làm gì",
}


def brand_of(filename):
    """Tên hãng theo tên file: phần sau dấu " - " cuối, bỏ đuôi .csv."""
    return Path(filename).stem.rsplit(" - ", 1)[-1].strip()


def slug(brand):
    return re.sub(r"[^a-z0-9]+", "-", brand.lower()).strip("-")


def _read(path, aliases, known_names):
    with Path(path).open(encoding="utf-8-sig") as handle:
        return standard_colors.parse_raw(list(csv.reader(handle)), tuple(aliases.items()), known_names)


def scan(raw_dir, folder, status, known_names=NAMES, today=None):
    """Quét raw_dir, ghi bản rút gọn vào folder; trả sổ trạng thái mới (không sửa sổ cũ, không ghi sổ)."""
    today = today or datetime.date.today().isoformat()
    status = {brand: dict(entry) for brand, entry in status.items()}
    built = {}
    for path in sorted(Path(raw_dir).glob("*.csv")):
        brand = brand_of(path.name)
        entry = status.setdefault(brand, {})
        aliases = entry.get("aliases", {})
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        changed = entry.get("raw_sha256") != digest or entry.get("status") in (None, "loi")
        entry.update(raw_file=path.name, snapshot=f"{slug(brand)}.csv", raw_sha256=digest, aliases=aliases)
        try:
            records = _read(path, aliases, known_names)
        except ValueError as error:
            entry.update(status="loi", status_date=today, error=str(error))
            continue
        entry.update(error=None, rows=len(records),
                     style_codes=sorted({r["style_code"] for r in records}),
                     colors=len({r["color_name"] for r in records}))
        if changed:
            entry.update(status="moi", status_date=today, note="file gốc mới hoặc đã đổi")
        built[brand] = records
    _check_style_codes(status)
    for brand, records in built.items():
        standard_colors.write_snapshot(records, Path(folder) / status[brand]["snapshot"])
    return status


def _check_style_codes(status):
    owner = {}
    for brand, entry in status.items():
        if entry.get("status") == "loi":
            continue
        for code in entry.get("style_codes", []):
            if owner.setdefault(code, brand) != brand:
                raise ValueError(f"Mã kiểu áo {code} có ở cả {owner[code]} và {brand}")


def set_status(status, brand, value, note, today=None):
    """Đặt trạng thái của một hãng (trả sổ mới)."""
    if value not in standard_colors.STATUSES or value == "loi":
        raise ValueError(f"Trạng thái {value!r} không hợp lệ. Chọn: moi, dang_training, da_training")
    if brand not in status:
        raise ValueError(f"Không có hãng {brand} trong sổ. Có: {', '.join(status)}")
    if status[brand].get("status") == "loi":
        raise ValueError(f"{brand} đang lỗi, sửa rồi quét lại trước")
    status = {name: dict(entry) for name, entry in status.items()}
    status[brand].update(status=value, status_date=today or datetime.date.today().isoformat(), note=note)
    return status


def write_status(status, path=standard_colors.STATUS_PATH):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(status, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def report(status, raw_dir):
    present = {brand_of(path.name) for path in Path(raw_dir).glob("*.csv")}
    for brand, entry in status.items():
        state = entry.get("status", "?")
        size = f"{len(entry.get('style_codes', []))} kiểu áo, {entry.get('colors', 0)} màu"
        local = "" if brand in present else " (máy này không có file gốc, giữ bản rút gọn)"
        print(f"- {brand}: {state} ({entry.get('status_date', '')}), {size}{local}")
        if entry.get("error"):
            print(f"    lỗi: {entry['error']}")
        print(f"    tiếp: {NEXT_STEP.get(state, '')}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--set", nargs=2, metavar=("HÃNG", "TRẠNG_THÁI"), help="đặt trạng thái của một hãng")
    parser.add_argument("--note", default="", help="ghi chú kèm --set, vd. bản agent và bộ trace đã chấm")
    args = parser.parse_args(argv)
    status = standard_colors.load_status()
    if args.set:
        try:
            status = set_status(status, *args.set, args.note)
        except ValueError as error:
            parser.error(str(error))
    else:
        standard_colors.RAW_DIR.mkdir(parents=True, exist_ok=True)
        try:
            status = scan(standard_colors.RAW_DIR, standard_colors.FOLDER, status)
        except ValueError as error:
            parser.error(str(error))
    write_status(status)
    report(status, standard_colors.RAW_DIR)


if __name__ == "__main__":
    main()
