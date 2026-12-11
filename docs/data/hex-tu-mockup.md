# Hex màu áo đo từ mockup, đối chiếu hex xưởng

> **Chưa nghiệm thu.** Tạo bằng `training/datasets/build_mockup_hex.py`. AI chọn vùng vải, code lấy trung vị pixel. Hex từ ảnh chịu ảnh hưởng ánh sáng, không thay hex nhà phôi.

Khớp: ΔE2000 ≤ 5. Gần: ≤ 10. Lệch: lớn hơn. Ngưỡng chưa được duyệt. So với hex xưởng gần nhất của tên màu (mọi style).

Cột Ảnh: số ảnh dùng được (trong đó số ảnh có chữ ghi tên màu). "Xem lại": chỉ có 1 ảnh, các ảnh chênh nhau quá ΔE 10, hoặc thiếu dữ liệu.

## Tổng hợp

- Số cặp loại áo × màu: 63.
- Khớp: 28.
- Gần: 13.
- Lệch: 13.
- Không có ảnh: 9.
- Cặp có từ 2 ảnh đồng nhất: 30, trong đó 22 khớp, 5 gần, 3 lệch.

## Sweatshirt

| Màu | Số đơn | Hex từ ảnh | Hex xưởng gần nhất | ΔE | Kết quả | Ảnh | Xem lại |
|---|---|---|---|---|---|---|---|
| DARK CHOCOLATE | 5,456 | #3e2924 | #31221d | 3.8 | Khớp | 4 (0) |  |
| SAND | 3,057 | #e3dbce | #dcd2be | 3.5 | Khớp | 4 (0) |  |
| BLACK | 2,947 | #1a1a1a | #25282a | 4.7 | Khớp | 3 (1) |  |
| INDIGO BLUE | 2,511 | #405b8e | #486d87 | 9.5 | Gần | 1 (0) | có |
| FOREST GREEN | 1,909 | #123624 | #223b26 | 3.5 | Khớp | 2 (0) | có |
| DARK HEATHER | 1,587 | #4a484d | #454545 | 3.9 | Khớp | 2 (0) |  |
| LIGHT PINK | 1,307 | #efcad5 | #e4c6d4 | 2.7 | Khớp | 3 (0) |  |
| RED | 1,242 | #720214 | #ba0c2f | 14.3 | Lệch | 4 (0) | có |
| MILITARY GREEN | 1,201 | #585d47 | #62664c | 3.6 | Khớp | 3 (3) | có |
| CHARCOAL | 951 | #2d2d2f | #585559 | 13.7 | Lệch | 2 (1) | có |
| MAROON | 846 | #5c1d32 | #642838 | 3.0 | Khớp | 2 (1) |  |
| SPORT GREY | 839 | #b0afb4 | #97999b | 7.3 | Gần | 1 (0) | có |
| ASH | 760 | #a6a6a3 | #f6f6f6 | 19.5 | Lệch | 2 (0) | có |
| ASH GREY | 738 | #e1e1e1 | #c8c9c7 | 5.9 | Gần | 2 (1) |  |
| WHITE | 686 | #e1dfe0 | #f2f0ef | 3.8 | Khớp | 1 (0) | có |
| NAVY | 683 | #202a43 | #202a44 | 0.4 | Khớp | 2 (2) |  |

## Comfort Colors Tee

| Màu | Số đơn | Hex từ ảnh | Hex xưởng gần nhất | ΔE | Kết quả | Ảnh | Xem lại |
|---|---|---|---|---|---|---|---|
| PEPPER | 1,506 | #2c2e29 | #4e4b48 | 10.6 | Lệch | 3 (1) | có |
| MOSS | 1,376 | #555847 | #22372b | 14.5 | Lệch | 1 (0) | có |
| CRIMSON | 1,056 | #aa4041 | #a4123f | 9.5 | Gần | 2 (0) |  |
| IVORY | 788 | #e5cdb8 | #e7ceb5 | 1.5 | Khớp | 3 (1) | có |
| BLACK | 583 | #29292c | #25282a | 2.4 | Khớp | 2 (1) |  |
| ESPRESSO | 533 | #987360 | #553c36 | 21.4 | Lệch | 1 (1) | có |
| BLUE JEAN | 426 | #87a0b9 | #647692 | 14.8 | Lệch | 2 (2) |  |
| BERRY | 157 | #ba849b | #c6057b | 22.8 | Lệch | 3 (0) | có |
| SEAFOAM | 150 | — | — | — | Không có ảnh | 0 (0) | có |
| LIGHT GREEN | 144 | #a3af9a | #738874 | 13.6 | Lệch | 1 (0) | có |
| BLUE SPRUCE | 144 | — | — | — | Không có ảnh | 0 (0) | có |
| WHITE | 142 | — | — | — | Không có ảnh | 0 (0) | có |
| RED | 136 | #a11120 | #ba0c2f | 5.5 | Gần | 1 (0) | có |
| BLOSSOM | 135 | #edbfcf | #f8bed6 | 3.4 | Khớp | 1 (1) | có |

## Hoodie

| Màu | Số đơn | Hex từ ảnh | Hex xưởng gần nhất | ΔE | Kết quả | Ảnh | Xem lại |
|---|---|---|---|---|---|---|---|
| BLACK | 1,949 | #141414 | #000000 | 3.7 | Khớp | 4 (0) |  |
| DARK CHOCOLATE | 689 | #2c1f14 | #31221d | 4.3 | Khớp | 4 (0) |  |
| SAND | 583 | #e3ccb2 | #dcd2be | 5.4 | Gần | 2 (0) |  |
| NAVY | 527 | #242330 | #1a2237 | 4.9 | Khớp | 3 (0) |  |
| MILITARY GREEN | 470 | #3c3b29 | #62664c | 14.8 | Lệch | 4 (2) |  |
| MAROON | 402 | #61192d | #642838 | 3.6 | Khớp | 3 (0) |  |
| ORANGE | 380 | #c73a04 | #ea5f22 | 12.0 | Lệch | 3 (0) | có |
| ASH GREY | 331 | #dcddd8 | #c8c9c7 | 4.9 | Khớp | 2 (0) |  |
| FOREST GREEN | 262 | #1d2516 | #183029 | 7.8 | Gần | 1 (0) | có |
| LIGHT PINK | 217 | #eac7c5 | #e4c6d4 | 6.5 | Gần | 4 (0) | có |
| SPORT GREY | 199 | #b3b3b5 | #cacaca | 6.0 | Gần | 2 (0) |  |
| PURPLE | 193 | #49296b | #47247e | 4.6 | Khớp | 3 (0) |  |
| RED | 138 | #c30c15 | #c62a32 | 5.6 | Gần | 3 (0) | có |

## T-Shirt

| Màu | Số đơn | Hex từ ảnh | Hex xưởng gần nhất | ΔE | Kết quả | Ảnh | Xem lại |
|---|---|---|---|---|---|---|---|
| BLACK | 1,406 | #0f1012 | #000000 | 3.0 | Khớp | 3 (0) |  |
| WHITE | 444 | #f5f5f5 | #f2f0ef | 1.4 | Khớp | 3 (0) |  |
| SAND | 245 | #eae1d5 | #dcd2be | 4.8 | Khớp | 4 (0) |  |
| SPORT GREY | 153 | — | — | — | Không có ảnh | 0 (0) | có |
| NAVY | 151 | #212749 | #202a44 | 3.6 | Khớp | 3 (0) |  |
| FOREST GREEN | 137 | #3f412b | #223b26 | 10.0 | Gần | 1 (0) | có |
| RED | 102 | #d20515 | #c62a32 | 5.7 | Gần | 2 (0) | có |
| LIGHT PINK | 100 | — | — | — | Không có ảnh | 0 (0) | có |
| MILITARY GREEN | 82 | #48483b | #62664c | 11.4 | Lệch | 3 (1) |  |

## Youth

| Màu | Số đơn | Hex từ ảnh | Hex xưởng gần nhất | ΔE | Kết quả | Ảnh | Xem lại |
|---|---|---|---|---|---|---|---|
| BLACK | 432 | #1b1b1b | #25282a | 4.5 | Khớp | 3 (0) |  |
| RED | 387 | #b23339 | #ba0c2f | 3.7 | Khớp | 3 (0) |  |
| WHITE | 318 | #cbcdce | #f2f0ef | 8.3 | Gần | 3 (0) |  |
| SAND | 147 | #d9c5ac | #cabfad | 4.3 | Khớp | 3 (0) | có |
| FOREST GREEN | 137 | #2f433f | #273b33 | 3.5 | Khớp | 2 (0) |  |
| NAVY | 118 | #445082 | #263147 | 13.2 | Lệch | 2 (0) | có |
| LIGHT PINK | 115 | — | — | — | Không có ảnh | 0 (0) | có |
| SPORT GREY | 101 | — | — | — | Không có ảnh | 0 (0) | có |
| SAFETY PINK | 92 | — | — | — | Không có ảnh | 0 (0) | có |
| LIGHT BLUE | 57 | — | — | — | Không có ảnh | 0 (0) | có |
| MILITARY GREEN | 57 | #696a52 | #62664c | 2.4 | Khớp | 2 (0) |  |
