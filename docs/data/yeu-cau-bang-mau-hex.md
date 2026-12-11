# Yêu cầu cho bảng màu áo và mã hex

Phục vụ Bước 2 của [yêu cầu gốc](../requirements/quy-trinh-agent-phan-loai-design.md): mã hex kèm nguồn, và liên kết tới bảng màu bán chạy.

## 1. Mã hex và nguồn (nhà cung cấp)

**Đang dùng tạm (07/12/2026)** làm bảng hex cho dự án, đọc qua `training/datasets/hex_table.py`. Chưa được Tan duyệt.

Bảng này vừa là danh sách mã hex của từng màu, vừa cho biết nguồn của mỗi hex. Nguồn là xưởng (FP-93 hoặc FP-94). Chưa đối chiếu với bảng màu chính thức của nhà phôi (Gildan, Bella+Canvas, Comfort Colors).

Cột Tone là tone của **màu áo**: `light` (áo sáng), `dark` (áo tối), `all` (màu thuộc cả light và dark). Quy tắc chung: [Data Contracts](../02-data-contracts.md). Do AI chọn, chưa được người duyệt: độ sáng L* của hex từ 70 trở lên là light, từ 50 trở xuống là dark, ở giữa hoặc các hex của một màu rơi vào nhiều nhóm là all. Chọn tay: SPORT GREY, ORCHID và các màu không có hex.

| Màu | Hex (xưởng nguồn) | Tone |
|---|---|---|
| ANTIQUE CHERRY RED | #971b2f (FP-93) | dark |
| ANTIQUE IRISH GREEN | #00843d (FP-93) | dark |
| ANTIQUE JADE DOME | #006269 (FP-93) | dark |
| ANTIQUE ORANGE | #b33d26 (FP-93) | dark |
| AQUA | #4298b5 (FP-93) | all |
| AQUATIC | #6da29e (FP-93) | all |
| ASH | #f6f6f6 (FP-94) | light |
| ASH GREY | #bdc4c2 (FP-93), #c8c9c7 (FP-93) | light |
| ASPHALT | #6c6864 (FP-93) | dark |
| ATHLETIC HEATHER | #acb1a6 (FP-93) | light |
| ATLANTIC | #034146 (FP-93) | dark |
| AUTUMN | #944a1f (FP-93) | dark |
| AZALEA | #dd74a1 (FP-93) | all |
| BABY BLUE | #89b2bd (FP-93) | light |
| BANANA | #f1e6b2 (FP-93) | light |
| BAY | #94a596 (FP-93) | all |
| BERRY | #7e4966 (FP-93/FP-94), #7f2952 (FP-93), #c6057b (FP-93) | dark |
| BLACK | #000000 (FP-94), #25282a (FP-93), #2d2926 (FP-93) | dark |
| BLOSSOM | #f8bed6 (FP-93), #f8d1e2 (FP-94) | light |
| BLUE DUSK | #253746 (FP-93) | dark |
| BLUE JEAN | #5b6a7a (FP-94), #647692 (FP-93) | dark |
| BLUE SPRUCE | #3e5d58 (FP-93) | dark |
| BLUE STORM | #636968 (FP-93) | dark |
| BRICK | #8a1538 (FP-93) | dark |
| BRIGHT ORANGE | #ff8200 (FP-93) | all |
| BRIGHT SALMON | #ff6d6a (FP-93) | all |
| BROWN | #423a31 (FP-93) | dark |
| BROWN SAVANA | #7a6855 (FP-93) | dark |
| BURNT ORANGE | #ff6900 (FP-93) | all |
| BUTTER | #f5e1a4 (FP-93) | light |
| CANVAS RED | #9d2235 (FP-93) | dark |
| CARDINAL RED | #8a1538 (FP-93), #9b2743 (FP-93) | dark |
| CAROLINA BLUE | #7ba4db (FP-93), #88a7d2 (FP-93) | all |
| CHALKY MINT | #5cb8b2 (FP-93) | all |
| CHAMBRAY | #bdd6e6 (FP-93) | light |
| CHARCOAL | #585559 (FP-94), #66676c (FP-93) | dark |
| CHARITY PINK | #de5795 (FP-93) | all |
| CHERRY RED | #ac2b37 (FP-93) | dark |
| CHESTNUT | #8a4b32 (FP-93) | dark |
| CHILI | #893c47 (FP-93) | dark |
| CITRON | #dde3d5 (FP-93) | light |
| COBALT | #171c8f (FP-93) | dark |
| COLUMBIA BLUE | #5970a3 (FP-93) | dark |
| CORAL SILK | #fb637e (FP-93) | all |
| CRIMSON | #a4123f (FP-93), #ad0000 (FP-94) | dark |
| CRUNCHBERRY | #ef4a81 (FP-93) | all |
| DAISY | #fed141 (FP-93) | light |
| DARK CHOCOLATE | #31221d (FP-94), #382f2d (FP-93) | dark |
| DARK GREY | #38484e (FP-93) | dark |
| DARK GREY HEATHER | #4c5451 (FP-93) | dark |
| DARK HEATHER | #425563 (FP-93), #454545 (FP-94) | dark |
| DARK LAVENDER | #a194c2 (FP-93) | all |
| DENIM | #263a59 (FP-94), #425563 (FP-93) | dark |
| DUSTY BLUE | #a5bcbb (FP-93) | light |
| DUSTY ROSE | #e1bbb4 (FP-93) | light |
| ELECTRIC GREEN | #43b02a (FP-93) | all |
| ESPRESSO | #553c36 (FP-93) | dark |
| EVERGREEN | #115740 (FP-93) | dark |
| FLO BLUE | #5576d1 (FP-93) | all |
| FOREST GREEN | #183029 (FP-93), #223b26 (FP-94), #273b33 (FP-93) | dark |
| GARNET | #7d2935 (FP-93) | dark |
| GOLD | #eead1a (FP-93), #ffa300 (FP-93) | light |
| GRANITE | #7c878e (FP-93) | all |
| GRAPE | #211551 (FP-93) | dark |
| GRAPHITE | #1d252d (FP-93), #373231 (FP-94) | dark |
| GRAPHITE HEATHER | #707372 (FP-93) | dark |
| GRAVEL | #888b8d (FP-93) | all |
| GREY | #716e6a (FP-93), #7d7d7d (FP-94) | all |
| HEATHER COLUMBIA BLUE | #658bcc (FP-93) | all |
| HEATHER DARK GREEN | #43695b (FP-93) | dark |
| HEATHER DARK MAROON | #651d32 (FP-93) | dark |
| HEATHER DARK NAVY | #595478 (FP-93) | dark |
| HEATHER DEEP ROYAL | #1d4f91 (FP-93) | dark |
| HEATHER DUST | #cdc6bd (FP-93) | light |
| HEATHER MAROON | #603147 (FP-93) | dark |
| HEATHER MAUVE | #a36d6a (FP-93) | all |
| HEATHER MILITARY GREEN | #7e7f74 (FP-93) | all |
| HEATHER NAVY | #333f48 (FP-93) | dark |
| HEATHER RADIANT ORCHID | #a15a95 (FP-93) | dark |
| HEATHER RED | #bf0d3e (FP-93) | dark |
| HEATHER SAPPHIRE | #0076a8 (FP-93) | dark |
| HEATHER SCARLET RED | #b83a4b (FP-93) | dark |
| HEATHER SPORT SCARLET RED | #b83a4b (FP-93) | dark |
| HEATHER STONE | #908878 (FP-93) | all |
| HELICONIA | #db3e79 (FP-93), #df5086 (FP-94) | all |
| ICE BLUE | #5b7f95 (FP-93) | all |
| ICE GREY | #d7d2cb (FP-93) | light |
| INDIGO BLUE | #486d87 (FP-93) | dark |
| IRISH GREEN | #00a74a (FP-93) | all |
| ISLAND REEF | #8fe2b0 (FP-93) | light |
| IVORY | #e7ceb5 (FP-93), #fff7e7 (FP-94) | light |
| KELLY | #007a53 (FP-93) | dark |
| KHAKI | #a09074 (FP-93) | all |
| KIWI | #89a84f (FP-93) | all |
| LAGOON BLUE | #05c3de (FP-93) | light |
| LAVENDER BLUE | #787f9e (FP-93) | all |
| LEAF | #74956c (FP-93) | all |
| LIGHT BLUE | #a4c8e1 (FP-93), #a6bbc8 (FP-93), #d6e6f7 (FP-94) | light |
| LIGHT GREEN | #5c7f71 (FP-93), #738874 (FP-94) | all |
| LIGHT PINK | #e4c6d4 (FP-93), #fee0eb (FP-94) | light |
| LIGHT VIOLET | #a49ca2 (FP-93) | all |
| LILAC | #563d82 (FP-93), #d1acce (FP-93) | all |
| LIME | #92bf55 (FP-93) | light |
| MARINE | #007894 (FP-93) | dark |
| MAROON | #5b2b42 (FP-93), #642838 (FP-94), #672e45 (FP-93) | dark |
| MAUVE | #b46b6a (FP-93) | all |
| MELON | #fa9370 (FP-93) | light |
| MIDNIGHT | #1b365d (FP-93) | dark |
| MILITARY GREEN | #5e7461 (FP-93), #60705e (FP-93), #62664c (FP-94) | dark |
| MINERAL BLACK | #25282a (FP-93) | dark |
| MINERAL GREY | #716e6a (FP-93) | dark |
| MINERAL NAVY | #012943 (FP-93) | dark |
| MINT | #a0dab3 (FP-93) | light |
| MINT GREEN | #a0cfa8 (FP-93) | light |
| MOSS | #22372b (FP-93), #747f66 (FP-94) | all |
| MUSTARD | #c6973f (FP-93), #d0ae6e (FP-94), #f2cd00 (FP-93) | all |
| NATURAL | #e2d0a0 (FP-93), #e7ceb5 (FP-93), #fff8ea (FP-94) | light |
| NAVY | #0c2340 (FP-93), #1a2237 (FP-94), #202a44 (FP-93), #263147 (FP-93) | dark |
| NEON BLUE | #0c51a3 (FP-93) | dark |
| NEON CANTALOUPE | #ffbba4 (FP-93) | light |
| NEON LEMON | #eff4a4 (FP-93) | light |
| NEON PINK | #f04e98 (FP-93) | all |
| NEON RED ORANGE | #ff585d (FP-93) | all |
| NEON VIOLET | #bf9bde (FP-93) | all |
| OFF WHITE | #f5ecd2 (FP-93) | light |
| OLIVE | #474c21 (FP-93) | dark |
| ORANGE | #ea5f22 (FP-94), #f4633a (FP-93), #ff6a39 (FP-93) | all |
| ORCHID | #a5929d (FP-93), #c5b4e3 (FP-93), #c7b2de (FP-93), #cbb3cc (FP-94) | light |
| OXBLOOD BLACK | #55394d (FP-93) | dark |
| PEACH | #f2bd79 (FP-93) | light |
| PEBBLE BROWN | #857874 (FP-93) | all |
| PEPPER | #4e4b48 (FP-93), #5f605b (FP-94) | dark |
| PINE | #425e5a (FP-93) | dark |
| PINK | #f7ced7 (FP-93), #ffcdce (FP-94) | light |
| PINK GRAVEL | #bfb4b1 (FP-93) | light |
| POPPY | #e10600 (FP-93) | dark |
| PURPLE | #3c214e (FP-94), #47247e (FP-93) | dark |
| PURPLE STORM | #6d585f (FP-93) | dark |
| RED | #ba0c2f (FP-93), #c62a32 (FP-94), #c8102e (FP-93), #d50032 (FP-93) | dark |
| ROYAL | #084f97 (FP-94), #224d8f (FP-93) | dark |
| ROYAL BLUE | #224d8f (FP-93) | dark |
| ROYAL CARIBE | #0082ba (FP-93) | all |
| ROYAL PURPLE | #714b96 (FP-93) | dark |
| RUST | #9e483f (FP-93) | dark |
| SAFETY GREEN | #c6d219 (FP-93) | light |
| SAFETY ORANGE | #e5801c (FP-93) | all |
| SAFETY PINK | #e16f8f (FP-93) | all |
| SAGE | #3e4827 (FP-93), #96a693 (FP-93) | all |
| SAND | #cabfad (FP-93), #dcd2be (FP-94) | light |
| SAND DUNE | #c39d88 (FP-93) | all |
| SANDSTONE | #a69f88 (FP-93) | all |
| SAPPHIRE | #0077b5 (FP-93), #007dba (FP-93) | dark |
| SEAFOAM | #487a7b (FP-93) | dark |
| SILVER | #c7c9c7 (FP-93) | light |
| SKY | #71c5e8 (FP-93) | light |
| SLATE | #5c6e76 (FP-93) | dark |
| SOFT CREAM | #deca9e (FP-93) | light |
| SOFT PINK | #efdac8 (FP-93) | light |
| SOLID ATHLETIC GREY | #babcc0 (FP-93) | light |
| SOLID BABY BLUE BLEND | #89b2bd (FP-93) | light |
| SOLID BLACK BLEND | #2d2926 (FP-93) | dark |
| SOLID COCOA BLEND | #65443c (FP-93) | dark |
| SOLID FOREST BLEND | #183028 (FP-93) | dark |
| SOLID MAROON BLEND | #672e45 (FP-93) | dark |
| SOLID NATURAL BLEND | #e2d0a0 (FP-93) | light |
| SOLID NAVY BLEND | #1f2a44 (FP-93) | dark |
| SOLID PINK BLEND | #f7ced7 (FP-93) | light |
| SOLID RED BLEND | #ba0c2f (FP-93) | dark |
| SOLID VINTAGE NAVY BLEND | #48555d (FP-93) | dark |
| SOLID WHITE BLEND | #f2f0ef (FP-93) | light |
| SPORT GREY | #97999b (FP-93), #cacaca (FP-94) | light |
| SPRING GREEN | #e3e582 (FP-93) | light |
| STEEL BLUE | #678096 (FP-93) | all |
| STORM | #757870 (FP-93) | dark |
| STROBE | #eee971 (FP-93) | light |
| SUNSET | #dc6b2f (FP-93), #e37f57 (FP-93) | all |
| SYNTHETIC GREEN | #2bae66 (FP-93) | all |
| TAN | #aea282 (FP-93) | all |
| TANGERINE | #ff8a3d (FP-93) | all |
| TEAL | #00bfb3 (FP-93) | light |
| TEAM NAVY | #29306f (FP-93) | dark |
| TEAM PURPLE | #2e1a47 (FP-93) | dark |
| TENNESSEE ORANGE | #f79b2e (FP-94), #ff8200 (FP-93) | all |
| TERRACOTTA | #b3684d (FP-93), #e3775e (FP-93) | all |
| TEXAS ORANGE | #b65a30 (FP-93) | dark |
| THYME | #b6b9a7 (FP-93) | light |
| TOAST | #9e6a38 (FP-93) | dark |
| TOPAZ BLUE | #006980 (FP-93) | dark |
| TROPICAL BLUE | #00859b (FP-93) | all |
| TRUE NAVY | #041e42 (FP-93) | dark |
| TRUE ROYAL | #4c619c (FP-93) | dark |
| TURF GREEN | #007a3e (FP-93) | dark |
| TURQUOISE | #00afd7 (FP-93) | all |
| TWEED | #4b4f54 (FP-93) | dark |
| VINEYARD | #672146 (FP-93) | dark |
| VINTAGE BLACK | #212322 (FP-93) | dark |
| VINTAGE BROWN | #86715a (FP-93) | dark |
| VINTAGE DENIM | #7d98a3 (FP-93) | all |
| VINTAGE NAVY | #48555d (FP-93) | dark |
| VINTAGE RED | #c46069 (FP-93) | all |
| VINTAGE WHITE | #dfddd7 (FP-93) | light |
| VIOLET | #7474c1 (FP-93), #8094dd (FP-93) | all |
| WASHED DENIM | #6787b7 (FP-93) | all |
| WATERMELON | #f4364c (FP-93) | all |
| WHITE | #f2f0ef (FP-93), #ffffff (FP-93/FP-94) | light |
| WINE | #51284f (FP-93) | dark |
| YAM | #be531c (FP-93), #c9814f (FP-94) | all |
| YELLOW | #f6eb69 (FP-93) | light |
| YELLOW HAZE | #f5e1a4 (FP-93) | light |
| DARK GREEN | null | dark |
| DEEP GREEN | null | dark |
| SKY BLUE | null | light |
| BROWN WHITE | null | all |
| KRAFF WHITE | null | light |
| PINK WHITE | null | light |
| RED WHITE | null | all |
| WHITE WHITE | null | light |

## 2. Màu bán chạy theo loại áo

Tạo từ `data/bảng màu bán chạy theo loại áo.csv` ([Nguồn dữ liệu](nguon-du-lieu.md)): [mau-ban-chay-theo-loai-ao.md](mau-ban-chay-theo-loai-ao.md), 31 màu, chưa nghiệm thu. Hex đo từ mockup và đối chiếu với bảng trên: [hex-tu-mockup.md](hex-tu-mockup.md).
