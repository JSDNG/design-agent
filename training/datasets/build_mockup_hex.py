"""Tạo hex màu áo từ mockup trong file gốc và đối chiếu hex xưởng.

Chạy từ gốc repo:
    python -m training.datasets.build_mockup_hex fetch    # tải mockup ứng viên
    python -m training.datasets.build_mockup_hex report   # đo theo annotations.json

Giữa hai lệnh, AI/người xem ảnh và ghi data/mockups/annotations.json:
[{"shirt_type", "color", "image", "box": [x0, y0, x1, y1], "evidence": "label"|"visual"}]
"""

import collections
import csv
import hashlib
import http.client
import io
import json
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import NamedTuple

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(Path(__file__).resolve().parent)]

import base_source as base  # noqa: E402
import build_popular_colors as popular  # noqa: E402
import hex_table  # noqa: E402
from tools.color_analysis import garment_hex as gh  # noqa: E402

MOCKUPS = ROOT / "data/mockups"
OUT_MD = ROOT / "docs/data/hex-tu-mockup.md"
OUT_CSV = ROOT / "data/processed/hex_tu_mockup.csv"

ALLOWED_DOMAINS = ("ttcdn-us.com", "tiktokcdn-eu.com", "etsystatic.com", "zipimgs.com")
CANDIDATES_PER_PAIR = 4
MAX_BYTES = 15_000_000
MAX_SIDE = 800
LABELS = {"khop": "Khớp", "gan": "Gần", "lech": "Lệch",
          "khong_co_anh": "Không có ảnh", "khong_co_ref": "Không có hex xưởng"}


class PairResult(NamedTuple):
    measured: str | None
    reference: str | None
    delta_e: float | None
    status: str
    photos: int
    labelled: int
    needs_review: bool


def summarize_pair(measurements, references):
    """measurements: [(hex, 'label'|'visual')] của một cặp loại áo x màu."""
    if not measurements:
        return PairResult(None, None, None, "khong_co_anh", 0, 0, True)
    hexes = [value for value, _ in measurements]
    measured = gh.representative(hexes)
    labelled = sum(evidence == "label" for _, evidence in measurements)
    unstable = len(hexes) < 2 or gh.spread(hexes, measured) > gh.NEAR_MAX
    if not references:
        return PairResult(measured, None, None, "khong_co_ref", len(hexes), labelled, True)
    match = gh.compare(measured, references)
    return PairResult(measured, match.reference, match.delta_e, match.verdict,
                      len(hexes), labelled, unstable)


def allowed_url(url):
    parts = urllib.parse.urlparse(url)
    host = parts.hostname or ""
    return parts.scheme == "https" and any(host == d or host.endswith("." + d) for d in ALLOWED_DOMAINS)


def ranked_pairs(rows, normalize, scope):
    """[(loại áo, màu, số đơn)] theo thứ tự bán chạy trong từng loại áo."""
    totals = base.color_totals(rows, normalize, popular.UNMATCHED)
    return [(group, color, qty)
            for group in sorted(totals, key=lambda g: -sum(totals[g].values()))
            for color, qty in totals[group].most_common() if (group, color) in scope]


def load_inputs():
    import build_hop_samples as hop

    references = hex_table.load()
    normalize = popular.make_color_normalizer(references)
    rows = base.load_rows()
    return references, normalize, rows, ranked_pairs(rows, normalize, hop.load_scope())


def download(url):
    """Lưu ảnh thu nhỏ, trả về tên theo hash; None nếu lỗi. Không in URL."""
    try:
        request = urllib.request.Request(url, headers={"User-Agent": "design-agent"})
        with urllib.request.urlopen(request, timeout=30) as response:
            if not allowed_url(response.geturl()):
                return None
            body = response.read(MAX_BYTES + 1)
        if len(body) > MAX_BYTES:
            return None
        image = Image.open(io.BytesIO(body)).convert("RGB")
    except (OSError, http.client.HTTPException, Image.DecompressionBombError):
        return None
    image.thumbnail((MAX_SIDE, MAX_SIDE))
    name = hashlib.sha256(body).hexdigest()[:16]
    image.save(MOCKUPS / f"{name}.png")
    return name


def fetch():
    _, normalize, rows, pairs = load_inputs()
    urls = collections.defaultdict(list)
    for row in sorted(rows, key=lambda r: -int(r["qty_ff"])):
        if allowed_url(row["sample_mockup"]):
            urls[row["shirt_type"], normalize(row["color_norm"])].append(row["sample_mockup"])
    MOCKUPS.mkdir(parents=True, exist_ok=True)
    index = []
    with ThreadPoolExecutor(max_workers=8) as pool:
        for group, color, _ in sorted(pairs):
            candidates = list(dict.fromkeys(urls[group, color]))[:3 * CANDIDATES_PER_PAIR]
            names = [n for n in dict.fromkeys(pool.map(download, candidates)) if n]
            index.append({"shirt_type": group, "color": color, "images": names[:CANDIDATES_PER_PAIR]})
    (MOCKUPS / "index.json").write_text(json.dumps(index), encoding="utf-8")
    print(f"pairs={len(index)} images={sum(len(i['images']) for i in index)}")


def measure(annotations):
    measured = collections.defaultdict(list)
    for item in annotations:
        with Image.open(MOCKUPS / f"{item['image']}.png") as image:
            value = gh.patch_hex(np.asarray(image.convert("RGB")), item["box"])
        measured[item["shirt_type"], item["color"]].append((value, item["evidence"]))
    return measured


def render(results):
    counts = collections.Counter(r.status for *_, r in results)
    confident = [r for *_, r in results if r.measured and not r.needs_review]
    lines = [
        "# Hex màu áo đo từ mockup, đối chiếu hex xưởng\n",
        "> **Chưa nghiệm thu.** Tạo bằng `training/datasets/build_mockup_hex.py`. AI chọn vùng vải, "
        "code lấy trung vị pixel. Hex từ ảnh chịu ảnh hưởng ánh sáng, không thay hex nhà phôi.\n",
        f"Khớp: ΔE2000 ≤ {gh.MATCH_MAX:g}. Gần: ≤ {gh.NEAR_MAX:g}. Lệch: lớn hơn. "
        "Ngưỡng chưa được duyệt. So với hex xưởng gần nhất của tên màu (mọi style).\n",
        "Cột Ảnh: số ảnh dùng được (trong đó số ảnh có chữ ghi tên màu). "
        f"\"Xem lại\": chỉ có 1 ảnh, các ảnh chênh nhau quá ΔE {gh.NEAR_MAX:g}, hoặc thiếu dữ liệu.\n",
        "## Tổng hợp\n",
        f"- Số cặp loại áo × màu: {len(results)}.",
        *(f"- {LABELS[status]}: {counts[status]}." for status in LABELS if counts[status]),
        f"- Cặp có từ 2 ảnh đồng nhất: {len(confident)}, trong đó "
        f"{sum(r.status == 'khop' for r in confident)} khớp, {sum(r.status == 'gan' for r in confident)} gần, "
        f"{sum(r.status == 'lech' for r in confident)} lệch.",
    ]
    current = None
    for group, color, qty, r in results:
        if group != current:
            current = group
            lines.append(f"\n## {group}\n\n| Màu | Số đơn | Hex từ ảnh | Hex xưởng gần nhất | ΔE | "
                         "Kết quả | Ảnh | Xem lại |\n|---|---|---|---|---|---|---|---|")
        delta = "—" if r.delta_e is None else f"{r.delta_e:.1f}"
        lines.append(f"| {color} | {qty:,} | {r.measured or '—'} | {r.reference or '—'} | {delta} | "
                     f"{LABELS[r.status]} | {r.photos} ({r.labelled}) | {'có' if r.needs_review else ''} |")
    return "\n".join(lines) + "\n"


def report():
    references, _, _, pairs = load_inputs()
    measured = measure(json.loads((MOCKUPS / "annotations.json").read_text(encoding="utf-8")))
    results = [(g, c, q, summarize_pair(measured.get((g, c), []), references.get(c, [])))
               for g, c, q in pairs]
    OUT_MD.write_text(render(results), encoding="utf-8")
    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with OUT_CSV.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["shirt_type", "color", "qty_ff", *PairResult._fields])
        writer.writerows([g, c, q, *r] for g, c, q, r in results)
    print(collections.Counter(r.status for *_, r in results))


if __name__ == "__main__":
    {"fetch": fetch, "report": report}[sys.argv[1]]()
