"""Tải một ảnh mockup cho mỗi design trong danh sách ca và ghép thành tấm để xem in tay áo.

Chạy từ gốc repo: python -m training.datasets.fetch_mockups
Ảnh: data/mockups/design/<design_key>.jpg. Tấm xem: data/mockups/sheets/, thứ tự ghi ở index.csv. Không in URL.
"""

import collections
import csv
import io
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

from training.datasets import base_source as base
from training.datasets import build_case_list

ROOT = Path(__file__).resolve().parents[2]
MOCKUPS = ROOT / "data/mockups/design"
SHEETS = ROOT / "data/mockups/sheets"
MAX_BYTES = 20_000_000
SIDE = 900
COLUMNS = ROWS = 6
CELL = 320
# Loại áo hay có in tay áo xếp trước.
STYLE_ORDER = ("Hoodie", "Sweatshirt", "Youth", "Comfort Colors Tee", "T-Shirt")


def download(item):
    key, urls = item
    target = MOCKUPS / f"{key}.jpg"
    if target.exists():
        return "đã có"
    for url in urls[:4]:
        if urllib.parse.urlparse(url).scheme != "https":
            continue
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "design-agent"})
            with urllib.request.urlopen(request, timeout=60) as response:
                image = Image.open(io.BytesIO(response.read(MAX_BYTES))).convert("RGB")
        except Exception:  # ảnh của sàn: lỗi mạng hoặc định dạng thì thử ảnh khác
            continue
        image.thumbnail((SIDE, SIDE))
        image.save(target, quality=88)
        return "tải mới"
    return "không có ảnh"


def mockup_urls(rows):
    """{design_key file đầu tiên: [URL mockup, nhiều đơn trước]}."""
    found = collections.defaultdict(list)
    for row in sorted(rows, key=lambda r: -int(r["qty_ff"])):
        main = next((row[c] for c in ("design_front", "design_back") if base.has_value(row[c])), None)
        if main and base.has_value(row["sample_mockup"]):
            found[build_case_list.design_key(main)].append(row["sample_mockup"])
    return found


def make_sheets(keys):
    SHEETS.mkdir(parents=True, exist_ok=True)
    size = COLUMNS * ROWS
    with (SHEETS / "index.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["number", "design_key"])
        writer.writerows(enumerate(keys, start=1))
    for start in range(0, len(keys), size):
        sheet = Image.new("RGB", (COLUMNS * CELL, ROWS * CELL), "white")
        draw = ImageDraw.Draw(sheet)
        for index, key in enumerate(keys[start:start + size]):
            x, y = index % COLUMNS * CELL, index // COLUMNS * CELL
            sheet.paste(ImageOps.contain(Image.open(MOCKUPS / f"{key}.jpg"), (CELL - 4, CELL - 4)), (x + 2, y + 2))
            draw.rectangle((x, y, x + 36, y + 14), fill="black")
            draw.text((x + 3, y + 2), str(start + index + 1), fill="yellow")
        sheet.save(SHEETS / f"{start // size + 1:03d}.jpg", quality=85)


def main():
    MOCKUPS.mkdir(parents=True, exist_ok=True)
    styles = collections.defaultdict(set)
    cases = build_case_list.read_cases()
    for case in cases:
        styles[build_case_list.design_key(case["design_front"] or case["design_back"])].add(case["product_style"])

    urls = mockup_urls(base.load_rows())
    reviewed = build_case_list.mockup_results(cases)[1]
    todo = [key for key in styles if key not in reviewed]
    with ThreadPoolExecutor(max_workers=8) as pool:
        result = collections.Counter(pool.map(download, [(key, urls.get(key, [])) for key in todo]))

    rank = {style: number for number, style in enumerate(STYLE_ORDER)}
    ready = sorted((k for k in todo if (MOCKUPS / f"{k}.jpg").exists()),
                   key=lambda k: (min(rank.get(s, len(rank)) for s in styles[k]), k))
    make_sheets(ready)
    hoodies = sum("Hoodie" in styles[k] for k in ready)
    print(f"design={len(styles)} đã xem={len(reviewed & styles.keys())} {dict(result)} "
          f"tấm chờ xem={len(list(SHEETS.glob('[0-9]*.jpg')))} hoodie chờ xem={hoodies}")


if __name__ == "__main__":
    main()
