"""File design chỉ tải khi cần. Nhớ mỗi file (đặt tên theo sha256) tải từ link nào để tải lại được.

Bảng nguồn có link nên chỉ nằm trên máy (data/ không vào git). Không in URL.
"""

import csv
import hashlib
import sys
from functools import partial
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))  # các script cũ import theo tên file
import build_hop_samples as hop  # noqa: E402

SOURCES = Path(__file__).resolve().parents[2] / "data/processed/design_sources.csv"
DESIGNS = Path(__file__).resolve().parents[2] / "data/designs"
ATTEMPTS = 3


def load_sources(table=SOURCES):
    if not table.exists():
        return {}
    with table.open(encoding="utf-8") as handle:
        return {row["sha256"]: row["url"] for row in csv.DictReader(handle)}


def record(sha, url, table=SOURCES):
    known = load_sources(table) | {sha: url}
    table.parent.mkdir(parents=True, exist_ok=True)
    with table.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["sha256", "url"])
        writer.writerows(sorted(known.items()))


def _fetch_with_retry(url, fetch):
    for _ in range(ATTEMPTS):  # máy chủ đôi khi trả file đứt giữa chừng
        body, error = fetch(url)
        if not error:
            return body, None
    return None, error


def from_url(url, folder=DESIGNS, table=SOURCES, fetch=None, hosts=hop.ALLOWED_HOSTS, remember=True):
    """Tải một design từ link (chỉ https, máy chủ trong `hosts`), lưu theo sha256; `remember` thì nhớ nguồn để tải lại.

    Link có chữ ký, có hạn (vd. R2 của InkMotion) thì remember=False: không ghi link xuống đĩa.
    Lỗi không chứa link, để link không lọt ra màn hình hay log.
    """
    if not hop.allowed_url(url, hosts):
        raise ValueError(f"Link không được nhận: chỉ https từ {', '.join(sorted(hosts))}")
    fetch = fetch or partial(hop.fetch, hosts=hosts)
    body, error = _fetch_with_retry(url, fetch)
    if error:
        raise ValueError(f"Tải design lỗi: {error}")
    sha = hashlib.sha256(body).hexdigest()
    path = Path(folder) / f"{sha}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(body)
    if remember:
        record(sha, url, table)
    return path


def ensure(path, table=SOURCES, fetch=hop.fetch):
    """Trả về path; thiếu file thì tải từ nguồn đã ghi và kiểm đúng nội dung."""
    path = Path(path)
    if path.exists():
        return path
    url = load_sources(table).get(path.stem)
    if not url:
        raise ValueError(f"Không biết nguồn của file {path.name}")
    body, error = _fetch_with_retry(url, fetch)
    if error:
        raise ValueError(f"Tải {path.name} lỗi: {error}")
    if hashlib.sha256(body).hexdigest() != path.stem:
        raise ValueError(f"File nguồn của {path.name} đã đổi nội dung")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(body)
    return path
