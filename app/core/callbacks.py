"""Gọi lại hệ thống gửi khi lượt phân loại xong. Thân request ký HMAC-SHA256 bằng khoá chung để bên nhận kiểm."""

import hashlib
import hmac
import json
import logging
import time
import urllib.parse
import urllib.request

ATTEMPTS = 3
TIMEOUT = 10
SIGNATURE_HEADER = "X-Agent-Signature"
log = logging.getLogger("agent.callbacks")


def allowed(url, hosts):
    parts = urllib.parse.urlparse(url)
    return parts.scheme == "https" and (parts.hostname or "").lower() in hosts


def signature(body, secret):
    return "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()


def send(url, payload, secret, opener=urllib.request.urlopen, sleep=time.sleep):
    """POST payload; lỗi mạng hay mã khác 2xx thì thử lại. Trả True khi bên nhận nhận được."""
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(url, data=body, method="POST", headers={
        "Content-Type": "application/json", SIGNATURE_HEADER: signature(body, secret)})
    for attempt in range(1, ATTEMPTS + 1):
        try:
            with opener(request, timeout=TIMEOUT) as response:
                if 200 <= response.status < 300:
                    return True
                reason = f"mã {response.status}"
        except OSError as error:  # gồm URLError, HTTPError, hết giờ
            reason = type(error).__name__
        log.warning("Gọi lại thất bại lần %s/%s: %s", attempt, ATTEMPTS, reason)
        if attempt < ATTEMPTS:
            sleep(2 ** attempt)
    return False
