# Data Contracts — v0 đề xuất

Các schema dưới đây là contract logic, chưa phải migration. Dùng Pydantic ở Python; adapter TypeScript validate cùng contract JSON. ID dạng string; HEX `#RRGGBB`; version/hash bắt buộc khi có dữ liệu thật. Không dùng URL nội bộ trong payload agent.

| Schema | Trường chính |
|---|---|
| GarmentColor | color_id, color_name, tone (light/dark/all), hex_references [{hex,supplier,styles,source}], raw_name (optional) |
| DesignInput | design_id, design_version, files [{side: front/back, local_path, sha256}], design_tone (light/dark/all), print_method (DTG/DTF) |
| AnalysisInput | sample_id, design, product_style, garment_color, selected_hexes, mockup_path (optional) |
| HistoricalSample | analysis_input, order_count_distinct (nullable), label, label_source, evidence_id, dataset_version |
| ImageMetrics | delta_e, submerged_area_percent, has_opaque_background, per_hex/per_side metrics, algorithm_version, threshold_version |
| ClassificationResult | sample_id, design_id, design_version, product_style, color_id, label, score, reason_codes, reasons, metrics, decision_source, rule_version |
| TraceRecord (mỗi ca) | run_id, dataset_version, rule_version, model_version, sample_id, result, latency_ms, usage (nullable), error (nullable) |
| TraceRound (mỗi vòng chấm) | run_id, round, dataset_version, rule_version, model_version, scores {dung, ly_do, an_toan, bao_mat, toc_do, token} (nullable khi vòng hỏng), wrong_sample_ids, note |

**Quy tắc tone** (`GarmentColor.tone` và `DesignInput.design_tone`): chỉ nhận `light` / `dark` / `all`; `all` là thuộc cả light và dark. Không dùng `neutral`.

## Output nghiệp vụ
`label`: hop / can_nhac / khong_hop; `score`: hữu hạn 0–10; `reason_codes`: tối đa 3 mã chọn từ danh sách chuẩn; `reasons`: câu tiếng Việt tương ứng từng mã, có thể kèm số đo, không viết lý do ngoài danh sách. Ca `hop` được để trống cả hai cho đến khi chốt lý do tích cực. Reason codes gốc: chim_net_chinh, chim_vien_manh, nen_dac_lo_o_vuong, tuong_phan_thap_vung_lon, mau_gan_trung_mau_ao, chi_tiet_manh_mat_khi_in. Danh sách lý do tích cực cần chốt; không tự bổ sung thành chuẩn. `decision_source`: code / gpt_vision. ΔE không âm, % chìm 0–100, nền đặc boolean. Ý nghĩa ΔE tổng hợp, nhiều mặt/nhiều HEX cần chốt ở P03–P05; giữ metrics chi tiết để truy vết.

**Phần seller thấy:** chỉ `label` (hiển thị Hợp / Cân nhắc / Không hợp), `score` và `reasons`. `reason_codes`, `metrics`, `decision_source`, `note`, `rule_version` là dữ liệu nội bộ để truy vết và thống kê, không hiển thị cho seller. Câu lý do không chứa link, đường dẫn hay mã nội bộ (contract.py kiểm).

**Đang dùng tạm (09/12/2026, chờ Tan duyệt):** điểm theo khoảng của nhãn: Không hợp 0–3, Cân nhắc 4–6, Hợp 7–10. Ca chưa hoàn tất ghi giải thích ở trường `note`, không ở `reasons`. Kiểm tra bằng `agents/color_classifier/contract.py`.

## Trạng thái kỹ thuật
Envelope nội bộ `status`: completed / needs_vision / pending / error; chỉ completed có ClassificationResult đầy đủ. Không gán điểm hoặc nhãn giả khi thiếu dữ liệu. Không coi lỗi kỹ thuật là Không hợp.

## Ví dụ minh họa (không phải dữ liệu thật)
```json
{"sample_id":"example-01","design_id":"demo","design_version":"v1","product_style":"G5000","color_id":"BLACK","label":"khong_hop","score":2.0,"reason_codes":["chim_net_chinh"],"reasons":["Nét chính bị chìm trên nền áo"],"metrics":{"delta_e":3.2,"submerged_area_percent":82,"has_opaque_background":false},"decision_source":"code","rule_version":"demo"}
```

## Validation
Reject enum sai, HEX sai, file thiếu, score ngoài miền, NaN, path traversal, label không có provenance trong dataset. Không coi thiếu đơn là nhãn âm. Tách evidence nguồn khỏi payload AI; không chứa PII, token, URL nội bộ. Schema chi tiết và migration phải được review khi triển khai.
