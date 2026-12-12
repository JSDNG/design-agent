"""Chọn ca "Hợp" từ file gốc đơn đã fulfill, tải PNG và ghi manifest không chứa URL.

Chạy từ gốc repo: python3 training/datasets/build_hop_samples.py
"""

import collections
import hashlib
import http.client
import json
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import NamedTuple

sys.path.insert(0, str(Path(__file__).parent))  # các script cũ import theo tên file
import base_source as base  # noqa: E402
import build_popular_colors as popular
import hex_table
import popular_scope

ROOT = Path(__file__).resolve().parents[2]
DESIGNS = ROOT / "data/designs"
OUT = ROOT / "data/processed/historical_samples.jsonl"
MANIFEST = ROOT / "data/processed/manifest.json"

DATASET_VERSION = "hop-v3"
TARGET = 150
MAX_BYTES = 60_000_000
ALLOWED_HOSTS = {"zipimgs.com", "supoverdesign.nyc3.digitaloceanspaces.com"}
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
PNG_END = b"IEND\xaeB`\x82"
ATTEMPTS = 3


class Candidate(NamedTuple):
    url: str
    group: str
    color: str
    orders: int  # qty_ff: số đơn đã fulfill


def allowed_url(url, hosts=ALLOWED_HOSTS):
    parts = urllib.parse.urlparse(url)
    return parts.scheme == "https" and (parts.hostname or "").lower() in hosts


def select(candidates, target):
    """Chia đều theo kiểu áo, trong mỗi kiểu ưu tiên màu ít được chọn; mỗi design một ca."""
    pools = collections.defaultdict(list)
    for item in sorted(candidates, key=lambda c: hashlib.sha256(f"{c.url}|{c.color}".encode()).hexdigest()):
        pools[item.group].append(item)

    picked, used, colors = [], set(), collections.Counter()
    while len(picked) < target and pools:
        for group in sorted(pools):
            pool = [c for c in pools[group] if c.url not in used]
            if not pool:
                del pools[group]
                continue
            best = min(pool, key=lambda c: colors[group, c.color])
            picked.append(best)
            used.add(best.url)
            colors[group, best.color] += 1
            if len(picked) == target:
                break
    return picked


def is_complete_png(body):
    """Có chữ ký PNG và chunk kết thúc; bắt được file tải cụt."""
    return body.startswith(PNG_MAGIC) and body.endswith(PNG_END)


def load_candidates():
    normalize = popular.make_color_normalizer()
    scope = popular_scope.load_scope(popular.OUT_PATH)
    for (url, group, color), count in base.front_only_orders(base.load_rows(), normalize).items():
        if count >= base.MIN_SOLD and (group, color) in scope and allowed_url(url):
            yield Candidate(url, group, color, count)


def fetch(url, hosts=ALLOWED_HOSTS):
    """(nội dung, None) hoặc (None, lý do). Bị chuyển hướng ra máy chủ ngoài `hosts` thì từ chối."""
    try:
        request = urllib.request.Request(url, headers={"User-Agent": "design-agent"})
        with urllib.request.urlopen(request, timeout=90) as response:
            if not allowed_url(response.geturl(), hosts):
                return None, "redirect_host"
            body = response.read(MAX_BYTES + 1)
    except (OSError, http.client.HTTPException) as error:
        return None, type(error).__name__
    if len(body) > MAX_BYTES:
        return None, "too_large"
    return (body, None) if is_complete_png(body) else (None, "incomplete_or_not_png")


def download(item):
    """Trả về (item, sha256, None) hoặc (item, None, lý do). Không in URL."""
    for _ in range(ATTEMPTS):
        body, error = fetch(item.url)
        if body:
            digest = hashlib.sha256(body).hexdigest()
            (DESIGNS / f"{digest}.png").write_bytes(body)
            return item, digest, None
    return item, None, error


def main():
    DESIGNS.mkdir(parents=True, exist_ok=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    picked = select(load_candidates(), TARGET)
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(download, picked))

    samples, failures, seen = [], collections.Counter(), set()
    for item, digest, error in results:
        if error or (digest, item.color) in seen:
            failures[error or "duplicate_file"] += 1
            continue
        seen.add((digest, item.color))
        samples.append({
            "sample_id": f"{DATASET_VERSION}-{len(samples) + 1:04d}",
            "dataset_version": DATASET_VERSION,
            "design_id": digest[:16],
            "design_version": digest,
            "files": [{"side": "front", "local_path": f"data/designs/{digest}.png", "sha256": digest}],
            "design_tone": None,
            "print_method": None,
            "product_style": item.group,
            "color_name": item.color,
            "color_hex": hex_table.hexes(item.group, item.color),
            "order_count_distinct": item.orders,
            "label": "hop",
            "label_source": f"fulfilled_orders_ge_{base.MIN_SOLD}",
        })

    OUT.write_text("".join(json.dumps(s, ensure_ascii=False) + "\n" for s in samples), encoding="utf-8")
    manifest = {
        "dataset_version": DATASET_VERSION,
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source_sha256": hashlib.sha256(base.BASE_PATH.read_bytes()).hexdigest(),
        "samples": len(samples),
        "by_style": dict(collections.Counter(s["product_style"] for s in samples)),
        "colors": len({s["color_name"] for s in samples}),
        "hex_source": "factory_fp93_fp94_unverified",
        "excluded": dict(failures),
        "approval": None,
    }
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False))


if __name__ == "__main__":
    main()
