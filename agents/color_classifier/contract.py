"""Hợp đồng kết quả của agent (docs/02-data-contracts.md) và điểm 0–10 tạm. Chỉ kiểm tra, không ghi gì.

Một kết quả là ClassificationResult kèm trạng thái kỹ thuật `status`. Chỉ `completed` có nhãn và điểm;
`needs_vision` / `pending` / `error` để trống nhãn, điểm, mã lý do (không gán nhãn giả khi thiếu dữ liệu).
"""

import math
import re

LABELS = ("hop", "can_nhac", "khong_hop")
STATUSES = ("completed", "needs_vision", "pending", "error")
SOURCES = ("code", "gpt_vision")
# Danh sách chuẩn trong yêu cầu gốc, mục 3.
REASON_CODES = ("chim_net_chinh", "chim_vien_manh", "nen_dac_lo_o_vuong", "tuong_phan_thap_vung_lon",
                "mau_gan_trung_mau_ao", "chi_tiet_manh_mat_khi_in")
MAX_REASONS = 3
MAX_REASON_LENGTH = 160
# Điểm 0–10 = độ rõ của design trên màu áo. Khoảng theo nhãn là đề xuất tạm, chờ Tan duyệt.
SCORE_BANDS = {"khong_hop": (0, 3), "can_nhac": (4, 6), "hop": (7, 10)}
IDENTITY = ("sample_id", "design_id", "design_version", "product_style", "color_id")
FIELDS = (*IDENTITY, "status", "label", "score", "reason_codes", "reasons", "metrics", "decision_source", "rule_version")
# Seller thấy gì (review 12/12/2026, người duyệt 13/12/2026): bản chưa qua mốc nghiệm thu chạy ngầm. Chỉ màu code đo
# chìm rõ (Không hợp do code tự quyết; 17/17 đúng trên trace-v0.4) được cảnh báo; nhãn Hợp, Cân nhắc và mọi nhãn của
# GPT chỉ lưu để đối chiếu, không hiện. Muốn hiện thêm phải ra bản mới qua mốc (tools/release.acceptance_failures).
SELLER_VIEWS = ("canh_bao", "khong_hien")
LEAK = re.compile(r"https?://|www\.|[\\/]\w+[\\/]")


def seller_view(result):
    """"canh_bao" khi code tự quyết Không hợp; còn lại "khong_hien" (kể cả lỗi, chờ GPT, nhãn của GPT)."""
    warned = (result.get("status") == "completed" and result.get("label") == "khong_hop"
              and result.get("decision_source") == "code")
    return "canh_bao" if warned else "khong_hien"


def score_matches(label, score):
    low, high = SCORE_BANDS[label]
    return low <= score <= high


def code_score(label, share, reject_at, accept_at):
    """Điểm cho ca code tự quyết, trong khoảng của nhãn, một chữ số thập phân.

    khong_hop: share là tỷ lệ phần in gần cùng độ sáng với áo (từ reject_at đến 1) → 3 xuống 0.
    hop: share là tỷ lệ phần in gần màu áo (từ 0 đến accept_at) → 10 xuống 7.
    """
    low, high = SCORE_BANDS[label]
    if label == "khong_hop":
        depth = (share - reject_at) / (1 - reject_at)
    elif label == "hop":
        depth = share / accept_at if accept_at else 0.0
    else:
        raise ValueError("Code không tự gán Cân nhắc")
    depth = min(max(depth, 0.0), 1.0)
    return round(high - depth * (high - low), 1)


def _check_metrics(metrics):
    if not isinstance(metrics, dict):
        raise ValueError("Thiếu số đo")
    delta, area, solid = metrics.get("delta_e"), metrics.get("submerged_area_percent"), metrics.get("has_opaque_background")
    for name, value in (("delta_e", delta), ("submerged_area_percent", area)):
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise ValueError(f"{name} không phải số")
    if delta < 0 or not 0 <= area <= 100:
        raise ValueError("Số đo ngoài miền")
    if not isinstance(solid, bool):
        raise ValueError("has_opaque_background phải là true/false")


def check_answer(label, score, codes, reasons):
    """Kiểm nhãn, điểm, mã và câu lý do; dùng chung cho kết quả đầy đủ và câu trả lời của GPT."""
    if label not in LABELS:
        raise ValueError("Nhãn lạ")
    if isinstance(score, bool) or not isinstance(score, (int, float)) or not math.isfinite(score):
        raise ValueError("Điểm không phải số")
    if not score_matches(label, score):
        raise ValueError(f"Điểm {score} không khớp nhãn {label}")
    if not isinstance(codes, list) or not isinstance(reasons, list):
        raise ValueError("Mã lý do và câu lý do phải là danh sách")
    if any(code not in REASON_CODES for code in codes) or len(set(codes)) != len(codes):
        raise ValueError("Mã lý do lạ hoặc lặp")
    if len(codes) > MAX_REASONS or len(codes) != len(reasons):
        raise ValueError("Mỗi mã lý do đi với đúng một câu, tối đa 3")
    if (label == "hop") != (not codes):
        raise ValueError("Hợp để trống lý do; Cân nhắc và Không hợp phải có lý do")
    for reason in reasons:
        if not isinstance(reason, str) or not reason.strip() or len(reason) > MAX_REASON_LENGTH or LEAK.search(reason):
            raise ValueError("Câu lý do không hợp lệ")


def validate(result):
    """Trả về chính kết quả nếu đúng hợp đồng, ngược lại ValueError."""
    missing = [field for field in FIELDS if field not in result]
    if missing:
        raise ValueError(f"Thiếu trường: {', '.join(missing)}")
    if any(not isinstance(result[field], str) or not result[field] for field in (*IDENTITY, "rule_version")):
        raise ValueError("Mã định danh hoặc phiên bản luật trống")
    if result["status"] not in STATUSES:
        raise ValueError("Trạng thái lạ")
    _check_metrics(result["metrics"])
    if result["status"] == "completed":
        if result["decision_source"] not in SOURCES:
            raise ValueError("Nguồn quyết định lạ")
        check_answer(result["label"], result["score"], result["reason_codes"], result["reasons"])
    elif any(result[f] not in (None, []) for f in ("label", "score", "reason_codes", "reasons", "decision_source")):
        raise ValueError("Ca chưa hoàn tất không được có nhãn, điểm hay lý do")
    return result
