"""Tải file design từ link: nhận mọi link https ra Internet, kiểm PNG đủ, lưu theo sha256.

Chặn địa chỉ nội bộ (localhost, 10.x, 192.168.x, 169.254.169.254…), kể cả khi bị chuyển hướng vào đó: không có chặn
này, ai có khoá API cũng sai được agent đọc dịch vụ nội bộ của máy chủ (SSRF).
Không ghi link xuống đĩa hay vào câu lỗi: link R2 của InkMotion có chữ ký và có hạn.
"""

import hashlib
import http.client
import ipaddress
import socket
import urllib.error
import urllib.parse
import urllib.request
from functools import partial
from pathlib import Path

MAX_BYTES = 60_000_000
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
PNG_END = b"IEND\xaeB`\x82"
# Tải ngay trong request gửi lượt phân loại: tối đa ATTEMPTS × TIMEOUT giây.
ATTEMPTS = 2  # máy chủ đôi khi trả file đứt giữa chừng
TIMEOUT = 30


class LinkRefused(ValueError):
    """Lỗi của request: link không phải https, trỏ vào mạng nội bộ, tên miền không có, hoặc file không phải PNG."""


class DownloadFailed(RuntimeError):
    """Link hợp lệ nhưng không tải được file PNG dùng được."""


class Retryable(DownloadFailed):
    """Lỗi có thể qua khi thử lại: mất kết nối, hết giờ, máy chủ lỗi 5xx, file bị cụt."""


def _addresses(host, resolve):
    try:
        return {ipaddress.ip_address(host)}
    except ValueError:
        pass
    try:
        return {ipaddress.ip_address(info[4][0]) for info in resolve(host, 443, type=socket.SOCK_STREAM)}
    except (socket.gaierror, UnicodeError) as error:
        raise LinkRefused("Không tìm thấy tên miền của link") from error


def check_url(url, resolve=socket.getaddrinfo):
    """LinkRefused (câu lỗi không chứa link) khi link không được tải."""
    parts = urllib.parse.urlparse(url)
    if parts.scheme != "https":
        raise LinkRefused("Link design phải là https")
    host = (parts.hostname or "").lower()
    if not host:
        raise LinkRefused("Link design thiếu tên máy chủ")
    if host == "localhost" or host.endswith(".localhost") or not all(ip.is_global for ip in _addresses(host, resolve)):
        raise LinkRefused("Link design trỏ vào mạng nội bộ, không được tải")


class SafeRedirect(urllib.request.HTTPRedirectHandler):
    """Kiểm lại từng địa chỉ chuyển hướng như link gốc."""

    def __init__(self, resolve=socket.getaddrinfo):
        self.resolve = resolve

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        check_url(newurl, self.resolve)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def is_complete_png(body):
    """Có chữ ký PNG và chunk kết thúc; bắt được file tải cụt."""
    return body.startswith(PNG_MAGIC) and body.endswith(PNG_END)


def reason(error):
    """Lý do ngắn, không chứa link."""
    if isinstance(error, urllib.error.HTTPError):
        return f"máy chủ trả {error.code}"
    if isinstance(error, TimeoutError) or isinstance(getattr(error, "reason", None), TimeoutError):
        return "hết giờ chờ máy chủ"
    return "không kết nối được máy chủ"


def fetch_url(url, resolve=socket.getaddrinfo):
    """Nội dung tải về; ném DownloadFailed / Retryable / LinkRefused (chuyển hướng vào mạng nội bộ)."""
    opener = urllib.request.build_opener(SafeRedirect(resolve))
    request = urllib.request.Request(url, headers={"User-Agent": "design-color-agent"})
    try:
        with opener.open(request, timeout=TIMEOUT) as response:
            body = response.read(MAX_BYTES + 1)
    except urllib.error.HTTPError as error:
        kind = Retryable if error.code >= 500 else DownloadFailed
        raise kind(reason(error)) from error
    except (OSError, http.client.HTTPException) as error:  # gồm URLError, hết giờ
        raise Retryable(reason(error)) from error
    if len(body) > MAX_BYTES:
        raise DownloadFailed(f"file lớn quá {MAX_BYTES // 1_000_000} MB")
    return body


def checked_png(body):
    """Nội dung nếu là PNG đủ. Không phải PNG là lỗi của request; PNG thiếu đuôi là tải cụt, thử lại được."""
    if not body.startswith(PNG_MAGIC):
        raise LinkRefused("Link không trỏ tới file PNG")
    if not is_complete_png(body):
        raise Retryable("file tải về bị cụt")
    return body


def save(url, folder, fetch=None, resolve=socket.getaddrinfo):
    """Tải về `folder/<sha256>.png` và trả đường dẫn. Lỗi tạm thời thì thử lại tối đa ATTEMPTS lần."""
    check_url(url, resolve)
    fetch = fetch or partial(fetch_url, resolve=resolve)
    for attempt in range(1, ATTEMPTS + 1):
        try:
            body = checked_png(fetch(url))
            break
        except DownloadFailed as error:
            if attempt == ATTEMPTS or not isinstance(error, Retryable):
                raise DownloadFailed(f"Tải design lỗi: {error}") from error
    path = Path(folder) / f"{hashlib.sha256(body).hexdigest()}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(body)
    return path
