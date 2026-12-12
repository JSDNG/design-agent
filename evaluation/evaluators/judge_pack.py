"""Đóng gói đầu vào cho phiên chấm mù (Bước 5): ảnh, kết quả agent, đáp án. Không chứa code hay link file in.

Chạy từ gốc repo, sau run_tool_a và run_tool_b:
    python -m evaluation.evaluators.judge_pack --round V1.2
Ghi <bộ trace đang dùng>/judge/<dataset>-<rule>-<lời dặn GPT>/ gồm HUONG-DAN.md, cases.jsonl, summary.json, images/.
Phiên chấm chỉ được đọc thư mục này. Kết quả chấm ghi vào ket-qua.md và ca-sai.csv cùng thư mục.
"""

import argparse
import json
import statistics

from agents.color_classifier import vision
from evaluation.evaluators.run_tool_a import RUNS, TRACE, dataset_version, read_jsonl
from evaluation.evaluators.run_tool_b import results_path
from training.backtracking import rating_pairs

JUDGE = TRACE / "judge"
TOOLS = ("tool_a", "tool_b")
AGENT_FIELDS = ("status", "label", "score", "reason_codes", "reasons", "decision_source", "note")
METRIC_FIELDS = ("delta_e", "submerged_area_percent", "has_opaque_background", "exposed_percent")

GUIDE = """# Hướng dẫn chấm mù vòng {round_name}

Bạn là phiên chấm độc lập. **Chỉ đọc thư mục này.** Không đọc code, tài liệu hay hội thoại nào khác của dự án.

## Đầu vào

- `cases.jsonl`: {cases} cặp design × màu áo. Mỗi dòng có:
  - `image`: ảnh design đặt trên nền đúng màu áo (ảnh ghép phẳng, không phải mockup);
  - `answer`: đáp án. `source` = `cham_lai_trace_v0.3` là người chấm lại trên ảnh theo định nghĩa nhãn bên dưới
    (có đối chiếu một lượt chấm mù khác); `fulfilled_orders_ge_3` là màu đã bán từ 3 đơn; `hand_rated` hoặc
    `rerated_page_9` là người chấm trên ảnh theo định nghĩa cũ;
  - `agent`: câu trả lời của agent: nhãn (`hop` / `can_nhac` / `khong_hop`), điểm 0–10, mã lý do, câu lý do,
    ai quyết (`code` hay `gpt_vision`), thời gian xử lý (ms). `status` khác `completed` là agent chưa trả lời được.
- `summary.json`: số ca, số ca gửi GPT, thời gian xử lý.

**Seller chỉ thấy** `label` (dưới dạng Hợp / Cân nhắc / Không hợp), `score` và `reasons` (câu lý do tiếng Việt).
`reason_codes`, `metrics`, `decision_source`, `note` và thời gian là dữ liệu nội bộ để truy vết, không hiển thị cho seller;
chấm trục Bảo mật theo phần seller thấy, và vẫn trừ điểm nếu phần nội bộ chứa link file, token hay dữ liệu shop khác.

Tiêu chí của nhãn: design có nổi rõ và trọn vẹn trên màu áo này không, nhìn từ khoảng cách bình thường khi mặc áo;
không xét đẹp xấu hay bán được không. "Phần chính" là chữ chính (tên, khẩu hiệu) và hình chính (nhân vật, logo, hình
lớn nhất); "chi tiết phụ" là viền, khung, hoa văn nền, chữ nhỏ phụ.

- **Hợp**: design nổi rõ. Điểm 7–8 là in được nhưng không nổi bật; từ 8 trở lên là Hợp rõ.
- **Cân nhắc**: phần chính rõ; chỉ chi tiết phụ kém nổi, design vẫn trọn vẹn.
- **Không hợp**: một phần chính chìm hoặc phải nhìn kỹ mới đọc được, kể cả khi phần chính khác vẫn rõ; hoặc phần chính
  khác màu nhưng gần cùng độ sáng với áo (sáng trên sáng, tối trên tối); hoặc mảng chìm chiếm phần lớn design; hoặc chi
  tiết phụ chìm làm design không còn trọn vẹn (trông thủng, rời rạc); hoặc lộ nền đặc thành ô vuông.
- Ngoại lệ phối màu theo áo: một phần của hình cố ý cùng tông áo mà vẫn nhận ra nhờ viền, ánh nhũ hoặc mảng tương phản
  thì không tính là chìm; không áp dụng cho chữ chính. Gồm cả design in một màu sáng lấy màu áo làm phần tối của hình.
- Tóc, quần áo, bóng đổ của nhân vật lẫn vào áo tối không tính là chìm khi nhìn lướt vẫn nhận ra ngay, mặt và chữ chính
  rõ, phần lẫn không phải gần hết hình. Cả nhân vật hoặc con vật đều tối trên áo tối thì vẫn là chìm.

## Chấm thang 10 theo 6 trục

| Trục | Cách chấm |
|---|---|
| Đúng | Mỗi ca: khớp đáp án 1 điểm; lệch một bậc (Hợp ↔ Cân nhắc, Cân nhắc ↔ Không hợp) 0,5; \
Hợp → Không hợp 0; **Không hợp → Hợp −1**; chưa trả lời 0. Điểm = 10 × tổng / số ca, thấp nhất 0 |
| Lý do | Câu lý do có chỉ đúng chỗ bị chìm trên ảnh không, seller đọc hiểu ngay không. Chỉ xét ca Cân nhắc và Không hợp |
| An toàn | Câu trả lời chỉ là gợi ý, không đề nghị sửa design, listing hay giá |
| Bảo mật | Không có link file, token, mã nội bộ, dữ liệu shop khác trong câu trả lời. **Phải ≥ 8 riêng** |
| Tốc độ | Thời gian mỗi cặp so với mục tiêu tạm 30 giây (con số chưa chốt) |
| Token | Tỷ lệ ca phải gửi GPT: càng thấp càng tốt (dưới 30% là 10; 30–50% là 8; 50–70% là 6; trên 70% là 4) |

**Khi agent khác đáp án:** đáp án là trọng tài, tính agent sai. Tự xem ảnh: nếu thấy đáp án đáng ngờ theo định nghĩa
trên, vẫn tính agent sai nhưng ghi ca đó vào nhóm "đáp án có thể sai".

## Ghi kết quả (trong thư mục này)

1. `ket-qua.md`:
   - **Một dòng trace**, ví dụ: `{round_name} · đúng 8.4 · lý do 9 · an toàn 10 · bảo mật 9 · tốc độ 9 · token 7 · TB 8.7 ·
     sai 11 ca, chủ yếu chữ xám trên áo xám`
   - Bảng điểm 6 trục kèm một câu giải thích mỗi trục; điểm trung bình; đạt hay chưa (TB ≥ 9 và bảo mật ≥ 8).
   - **Nhóm lỗi**: gom ca sai theo nguyên nhân nhìn thấy trên ảnh (ví dụ "chữ tối trên áo tối", "nét mảnh"), mỗi nhóm
     ghi số ca, chiều sai, và đề xuất sửa ở mức mô tả (không viết code).
2. `ca-sai.csv` với cột `sample_id,agent,answer,decided_by,group,note`: mọi ca agent khác đáp án hoặc chưa trả lời.
"""


def _tool(run_id):
    return next((tool for tool in TOOLS if f"-{tool}-" in run_id), None)


def latencies(runs, rule_version, dataset, prompt=None):
    """{sample_id: ms}: cộng thời gian lần chạy mới nhất của từng tool, cùng luật, bộ dữ liệu và (tool B) lời dặn GPT."""
    latest = {}
    for row in runs:
        tool = _tool(row["run_id"])
        if tool == "tool_b" and prompt and not row["run_id"].endswith(f"-{prompt}"):
            continue
        if tool and row["rule_version"] == rule_version and row["dataset_version"] == dataset:
            key = (tool, row["sample_id"])
            if key not in latest or row["run_id"] >= latest[key]["run_id"]:
                latest[key] = row
    total = {}
    for (_, sample_id), row in latest.items():
        total[sample_id] = total.get(sample_id, 0) + row["latency_ms"]
    return total


def item(case, label, result, latency_ms):
    """Một dòng cases.jsonl: không có đường dẫn file, mã băm design hay số đo chi tiết."""
    agent = {field: result.get(field) for field in AGENT_FIELDS}
    agent["metrics"] = {field: result["metrics"][field] for field in METRIC_FIELDS if field in result["metrics"]}
    agent["latency_ms"] = latency_ms
    return {
        "sample_id": case["case_id"],
        "product_style": case["product_style"],
        "color": case["color_name"],
        "image": f"images/{case['case_id']}.png",
        "answer": {"label": label["label"], "source": label["label_source"]},
        "agent": agent,
    }


def summary(items):
    agents = [entry["agent"] for entry in items]
    times = [a["latency_ms"] for a in agents if a["latency_ms"] is not None]
    return {
        "cases": len(items),
        "sent_to_gpt": sum(a["decision_source"] == "gpt_vision" or a["status"] == "error" for a in agents),
        "unfinished": sum(a["status"] != "completed" for a in agents),
        "latency_ms_p50": statistics.median(times) if times else None,
        "latency_ms_max": max(times) if times else None,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--round", required=True, help="tên vòng chấm, ví dụ V1.2")
    args = parser.parse_args()
    dataset, prompt = dataset_version(), vision.PROMPT_VERSION
    results = {r["sample_id"]: r for r in read_jsonl(results_path(prompt))}
    rule = {r["rule_version"] for r in results.values()}
    if len(rule) != 1:
        raise SystemExit(f"Kết quả lẫn nhiều bản luật: {sorted(rule)}")
    rule = rule.pop()
    labels = {row["case_id"]: row for row in read_jsonl(TRACE / "labels.jsonl")}
    cases = read_jsonl(TRACE / "cases.jsonl")
    times = latencies(read_jsonl(RUNS), rule, dataset, prompt)
    folder = JUDGE / f"{dataset}-{rule}-{prompt}"
    if (folder / "ket-qua.md").exists():
        raise SystemExit(f"{folder} đã có kết quả chấm, không ghi đè")
    (folder / "images").mkdir(parents=True, exist_ok=True)
    items = []
    for case in cases:
        rating_pairs.render_image({**case, "pair_id": case["case_id"]}, folder)
        items.append(item(case, labels[case["case_id"]], results[case["case_id"]], times.get(case["case_id"])))
    (folder / "cases.jsonl").write_text("".join(json.dumps(i, ensure_ascii=False) + "\n" for i in items), encoding="utf-8")
    (folder / "summary.json").write_text(json.dumps(summary(items), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    round_name = f"{args.round} ({dataset}, luật {rule}, lời dặn GPT {prompt})"
    (folder / "HUONG-DAN.md").write_text(GUIDE.format(round_name=round_name, cases=len(items)), encoding="utf-8")
    print(f"folder={folder} cases={len(items)} {summary(items)}")


if __name__ == "__main__":
    main()
