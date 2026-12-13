"""Chọn sơ bộ màu áo cho một design trước khi gen mockup.

Đầu vào là kết quả đo (workflow.measure) trên các màu bán chạy của kiểu áo, theo thứ tự số đơn. Luật:
- bỏ màu mà **code** quyết Không hợp (design chìm rõ trên màu áo đó), kèm lý do;
- giữ mọi màu còn lại theo thứ tự bán chạy, kể cả ca khó (code chưa chắc) và màu lỗi;
- lấy tối đa `limit` màu; phần dư trả riêng để người dùng thêm lại nếu muốn.

Chỉ dùng code, không gọi AI. Nhãn Hợp không dùng để xếp hạng và nhãn Không hợp của AI không dùng để loại:
bài review 12/12/2026 kết luận hai nhãn đó chưa đủ tin để thay người quyết; code bắt ca chìm rõ đúng 17/17.
"""

SHORTLIST_VERSION = "s1"


def _excluded(result):
    return result["label"] == "khong_hop" and result["decision_source"] == "code"


def pick(measured, limit):
    """{"selected": [màu], "excluded": [{"color", "reason_codes", "reasons"}], "spare": [màu]} giữ thứ tự đầu vào."""
    if limit < 1:
        raise ValueError(f"limit phải từ 1: {limit}")
    kept, excluded = [], []
    for color in measured["colors"]:
        result = color["result"]
        if _excluded(result):
            excluded.append({"color": color["name"], "reason_codes": list(result.get("reason_codes") or []),
                             "reasons": list(result.get("reasons") or [])})
        else:
            kept.append(color["name"])
    return {"selected": kept[:limit], "excluded": excluded, "spare": kept[limit:]}
