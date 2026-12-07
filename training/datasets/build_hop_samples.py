"""Chọn ca "Hợp" từ mẫu đơn Supover, tải PNG và ghi manifest không chứa URL.

Chạy từ gốc repo: python3 training/datasets/build_hop_samples.py
"""

import collections
import csv
import hashlib
import json
import re
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import NamedTuple

import build_popular_colors as popular

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "data/raw/supover-hop-sample-20261207.csv"
DESIGNS = ROOT / "data/designs"
OUT = ROOT / "data/processed/historical_samples.jsonl"
MANIFEST = ROOT / "data/processed/manifest.json"

DATASET_VERSION = "hop-v0"
TARGET = 150
MAX_BYTES = 60_000_000
ALLOWED_HOSTS = {"zipimgs.com", "supoverdesign.nyc3.digitaloceanspaces.com"}
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


class Candidate(NamedTuple):
    url: str
    group: str
    color: str
    orders: int


def allowed_url(url):
    parts = urllib.parse.urlparse(url)
    return parts.scheme == "https" and parts.hostname in ALLOWED_HOSTS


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


def parse_hex_cell(cell):
    return [(value, {s.strip() for s in styles.split(",")})
            for value, styles in re.findall(r"(#[0-9a-f]{6}) \[FP-[^:\]]+: ([^\]]+)\]", cell)]


def hexes_for_group(references, group):
    """(hex, đúng_kiểu): hex của đúng kiểu áo; không xác định được thì giữ mọi hex."""
    wanted = popular.GROUP_STYLES.get(group, set())
    matched = [value for value, styles in references if styles & wanted]
    return (matched, True) if matched else ([value for value, _ in references], False)


def load_hex_references():
    references = {}
    for line in popular.HEX_PATH.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|", 3)]
        if len(cells) == 4 and parse_hex_cell(cells[3]):
            references[cells[0]] = parse_hex_cell(cells[3])
    return references


def load_candidates():
    normalize = popular.make_color_normalizer(popular.load_hex_table())
    scope = {m.group(1) for line in popular.OUT_PATH.read_text(encoding="utf-8").splitlines()
             if (m := re.match(r"\| \d+ \| ([^|]+?) \|", line))}
    with SOURCE.open(encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            color = normalize(row["mau"])
            group = popular.style_group(row["kieu_ao"], "NULL")
            if color in scope and group and group != popular.OTHER and allowed_url(row["design"]):
                yield Candidate(row["design"], group, color, int(row["so_don"]))


def download(item):
    """Trả về (item, sha256, None) hoặc (item, None, lý do). Không in URL."""
    try:
        request = urllib.request.Request(item.url, headers={"User-Agent": "design-agent"})
        with urllib.request.urlopen(request, timeout=90) as response:
            if not allowed_url(response.geturl()):
                return item, None, "redirect_host"
            body = response.read(MAX_BYTES + 1)
    except OSError as error:
        return item, None, type(error).__name__
    if len(body) > MAX_BYTES:
        return item, None, "too_large"
    if not body.startswith(PNG_MAGIC):
        return item, None, "not_png"
    digest = hashlib.sha256(body).hexdigest()
    (DESIGNS / f"{digest}.png").write_bytes(body)
    return item, digest, None


def main():
    DESIGNS.mkdir(parents=True, exist_ok=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    references = load_hex_references()
    picked = select(load_candidates(), TARGET)
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(download, picked))

    samples, failures, seen = [], collections.Counter(), set()
    for item, digest, error in results:
        if error or (digest, item.color) in seen:
            failures[error or "duplicate_file"] += 1
            continue
        seen.add((digest, item.color))
        hexes, exact = hexes_for_group(references[item.color], item.group)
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
            "color_hex": hexes,
            "hex_matches_style": exact,
            "order_count_distinct": item.orders,
            "label": "hop",
            "label_source": "supover_sales_ge_3",
        })

    OUT.write_text("".join(json.dumps(s, ensure_ascii=False) + "\n" for s in samples), encoding="utf-8")
    manifest = {
        "dataset_version": DATASET_VERSION,
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
        "samples": len(samples),
        "by_style": dict(collections.Counter(s["product_style"] for s in samples)),
        "colors": len({s["color_name"] for s in samples}),
        "excluded": dict(failures),
        "approval": None,
    }
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False))


if __name__ == "__main__":
    main()
