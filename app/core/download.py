"""Tải file design từ link: chỉ https tới máy chủ cho phép (kể cả sau chuyển hướng), kiểm PNG đủ, lưu theo sha256.

Không ghi link xuống đĩa hay vào câu lỗi: link R2 của InkMotion có chữ ký và có hạn.
"""

import hashlib
import http.client
import urllib.parse
import urllib.request
from pathlib import Path

DEFAULT_HOSTS = frozenset({"zipimgs.com", "supoverdesign.nyc3.digitaloceanspaces.com"})  # máy chủ ảnh design của team
MAX_BYTES = 60_000_000
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
PNG_END = b"IEND\xaeB`\x82"
ATTEMPTS = 3  # máy chủ đôi khi trả file đứt giữa chừng
TIMEOUT = 90


def allowed(url, hosts):
    parts = urllib.parse.urlparse(url)
    return parts.scheme == "https" and (parts.hostname or "").lower() in hosts


def is_complete_png(body):
    """Có chữ ký PNG và chunk kết thúc; bắt được file tải cụt."""
    return body.startswith(PNG_MAGIC) and body.endswith(PNG_END)


def fetch(url, hosts):
    """(nội dung, None) hoặc (None, lý do ngắn)."""
    try:
        request = urllib.request.Request(url, headers={"User-Agent": "design-color-agent"})
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            if not allowed(response.geturl(), hosts):
                return None, "redirect_host"
            body = response.read(MAX_BYTES + 1)
    except (OSError, http.client.HTTPException) as error:
        return None, type(error).__name__
    if len(body) > MAX_BYTES:
        return None, "too_large"
    return (body, None) if is_complete_png(body) else (None, "incomplete_or_not_png")


def save(url, folder, hosts, fetch=fetch):
    """Tải về `folder/<sha256>.png` và trả đường dẫn. ValueError (không chứa link) khi bị từ chối hay tải lỗi."""
    if not allowed(url, hosts):
        raise ValueError(f"Link không được nhận: chỉ https từ {', '.join(sorted(hosts))}")
    for _ in range(ATTEMPTS):
        body, error = fetch(url, hosts)
        if not error:
            break
    else:
        raise ValueError(f"Tải design lỗi: {error}")
    path = Path(folder) / f"{hashlib.sha256(body).hexdigest()}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(body)
    return path
