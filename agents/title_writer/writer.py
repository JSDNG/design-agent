"""Tool B: GPT viết title, code kiểm lại bằng checker trước khi trả.

Luồng: dựng lời dặn từ thông tin sản phẩm (không link, không mã nội bộ) → GPT xem ảnh design, trả 3 title →
checker kiểm từng title → nếu không title nào qua luật cứng thì gửi lại một lần kèm lỗi → xếp hạng và trả kết quả.
GPT lỗi hoặc quá giờ thì trả status `error`, không tự bịa title.
"""

import re

from agents.title_writer import checker

PROMPT_VERSION = "p2"
OPTIONS = 3
MAX_ATTEMPTS = 2

# Thông tin được phép đưa vào lời dặn. Mọi trường khác (link, mã shop, mã listing) bị bỏ.
PROMPT_FIELDS = ("product_type", "product_style", "audience", "material", "blank_brand", "personalized", "occasion",
                 "niche", "design_name", "main_keyword", "keywords", "original_title")

SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["titles"],
    "properties": {
        "titles": {
            "type": "array",
            "minItems": OPTIONS,
            "maxItems": OPTIONS,
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["title", "main_keyword"],
                "properties": {"title": {"type": "string"}, "main_keyword": {"type": "string"}},
            },
        }
    },
}

PROMPT = """Bạn là chuyên gia viết title sản phẩm cho TikTok Shop US, chuẩn SEO và đúng policy sàn.
Ảnh đính kèm là design in trên áo. Viết {options} title tiếng Anh Mỹ khác nhau cho sản phẩm dưới đây.
{mode_line}

Thông tin sản phẩm (chỉ dùng những gì có ở đây và trên ảnh; không bịa thêm):
{facts}

Luật bắt buộc (vi phạm là title bị loại):
1. Dài {min_chars}–{max_chars} ký tự; độ dài từng title theo phần "Ba title" bên dưới.
2. Keyword chính nằm trong {keyword_chars} ký tự đầu.
3. Viết hoa chữ cái đầu mỗi từ (trừ a, an, and, for, of, the, to, with... ở giữa câu). Không viết hoa cả từ.
4. Chỉ dùng chữ, số, khoảng trắng và các dấu , - ' & / ( ). Không emoji, không ký tự đặc biệt.
5. Không từ quảng cáo hay nhãn giảm giá: Best Seller, Hot Sale, #1, Free Shipping, Cheap, Sale Off 50%, Discount,
   Limited, Trending, Viral, Perfect...
6. Không tên thương hiệu, đội thể thao, nhân vật, người nổi tiếng, kể cả khi design có hình hoặc chữ đó.
   Riêng hãng phôi áo: chỉ được ghi khi thông tin sản phẩm có "Hãng phôi", và không kèm ký hiệu ®.
7. Một từ không lặp quá {max_repeat} lần.
8. Chỉ ghi chất liệu có trong thông tin sản phẩm.
9. Loại sản phẩm phải đúng với "{product_type}". Tên gọi loại áo chỉ lấy trong danh sách: {type_names}.
   Không ghi: {blocked_names}, kể cả khi title gốc có.
10. {custom_line}
11. Không ghi tên shop, mã quản lý, SKU hay ngày ở bất kỳ đâu, nhất là cuối title.
12. Không ghi màu áo, dù thấy trên ảnh hoặc có trong title gốc, vì listing bán nhiều màu và người mua dễ nhầm. Được ghi
    màu của hình in khi màu đó là điểm nhận ra design, vd. Rainbow Pride hoặc Gray Sneaker. Màu phải đứng ngay trước tên
    hình in, không đứng sát tên loại áo: viết "Gray Sneaker Graphic Tee", không viết "Gray Graphic Tee". Không dùng từ
    chung chung như Colorful.

Ba title (để seller chọn, nên phải khác nhau thật sự):
- Title 1, ngắn: {short_min}–{short_max} ký tự, gọn, dễ đọc trên điện thoại.
- Title 2, dài: khoảng {long_min}–{long_max} ký tự, phủ nhiều cụm tìm kiếm.
- Title 3, tự do: {target_min}–{target_max} ký tự, chọn góc khác hai title kia (dịp tặng, đối tượng hoặc phong cách).
- Mỗi title mở đầu bằng một keyword chính khác nhau và có thứ tự các phần khác nhau. Đếm lại ký tự trước khi trả.

Gợi ý tham khảo từ title đang bán chạy, không phải khuôn bắt buộc. Dùng gợi ý nào hợp với sản phẩm, đừng nhồi cho đủ:
- Phủ nhiều cụm tìm kiếm. Mỗi đoạn giữa hai dấu phẩy là một cụm người mua có thể gõ tìm.
- Một thứ tự hay gặp: [Custom nếu được phép] + [tên gọi hoặc chủ đề design] + [loại áo], [hoạ tiết hoặc phong cách + tên áo thứ
  hai], [tên gọi khác + tên áo thứ ba], [dịp + Gift for + người nhận].
- Tên loại áo thường nằm trong {type_chars} ký tự đầu. Cả title thường có {names_min}–{names_max} tên gọi loại áo.
- Design cho mẹ, bà, dì: thường có từ {recipients_min} tên gọi người nhận (Mama, Nana, Gigi, Mimi, Grandma, Auntie...).
  Design in cố định một tên gọi thì đưa tên đó lên đầu, các tên khác chỉ dùng trong phần Gift for.
- Hay có từ Gift kèm dịp hoặc người nhận, và từ phong cách hoặc hoạ tiết nhìn thấy trên ảnh.

Cách viết chung:
- Keyword chính là cụm người mua Mỹ gõ tìm thật sự (vd. "Mama Bear Shirt", "Funny Nurse Tee").
- Mỗi đoạn phải đọc được thành một cụm có nghĩa. Từ khoá chính lặp lại được nhưng không lặp nguyên một cụm.

Trả JSON: titles là danh sách {options} mục theo đúng thứ tự title 1, 2, 3; mỗi mục có title và main_keyword (keyword chính bạn đặt ở đầu)."""

REWRITE_LINE = ("Đây là viết lại title gốc: \"{original}\". Giữ keyword chính và nghĩa sản phẩm của title gốc, "
                "giữ mọi tên gọi và từ đồng nghĩa còn đúng sản phẩm, chỉ sửa phần sai luật hoặc yếu SEO. Không chép lại từ cấm, tên thương hiệu hay thuộc tính sai.")
NEW_LINE = "Đây là design mới, chưa có title. Viết mới từ ảnh và thông tin sản phẩm."
RETRY_LINE = ("\n\nLần trước cả {options} title đều bị loại vì: {errors}. Viết lại {options} title mới tránh các lỗi này.")

FACT_LABELS = {
    "product_type": "Loại sản phẩm", "product_style": "Kiểu áo", "audience": "Đối tượng", "material": "Chất liệu",
    "occasion": "Dịp", "niche": "Niche", "design_name": "Tên design", "main_keyword": "Keyword chính nên dùng",
    "keywords": "Keyword phụ gợi ý", "blank_brand": "Hãng phôi", "personalized": "Khách đặt chữ riêng được",
}

CUSTOM_LINES = {
    True: "Sản phẩm cho khách đặt chữ riêng: Custom hoặc Personalized phải nằm trong {chars} ký tự đầu.",
    False: "Sản phẩm không cho khách đặt chữ riêng: không ghi Custom, Customized hay Personalized.",
    None: "Chưa rõ khách có đặt chữ riêng được không: không ghi Custom, Customized hay Personalized.",
    "original": "Title gốc có ghi đặt chữ riêng: giữ Custom hoặc Personalized trong {chars} ký tự đầu.",
}


def clean_original(title, rules):
    """Bỏ nhãn giảm giá, tên shop và mã cuối khỏi title gốc, để chúng không vào lời dặn và không bị chép lại."""
    title = re.sub(r"^\s*\[[^\]]*(?:sale|% ?off)[^\]]*\]\s*", "", title, flags=re.I)
    for shop in rules.get("shop_names", []):
        title = re.sub(r"[\s,–-]*(?<![A-Za-z0-9])" + re.escape(shop) + r"(?![A-Za-z0-9])", "", title, flags=re.I)
    code = checker.trailing_code(title, rules)
    if code:
        title = title.rstrip(" ,")[:-len(code)]
    return title.strip(" ,-–")


def mode(item):
    return "rewrite" if (item.get("original_title") or "").strip() else "new"


def build_prompt(item, rules=None, retry_errors=None):
    rules = rules or checker.load_rules()
    facts = []
    for field in PROMPT_FIELDS:
        value = item.get(field)
        if field == "personalized" and value is not None:
            value = "có" if value else "không"
        if field == "original_title" or not value:
            continue
        if isinstance(value, (list, tuple)):
            value = ", ".join(value)
        facts.append("- {}: {}".format(FACT_LABELS[field], value))
    mode_line = REWRITE_LINE.format(original=clean_original(item["original_title"], rules)) if mode(item) == "rewrite" else NEW_LINE
    length = rules["length"]
    product_type = item.get("product_type", "")
    type_names = (rules["product_type_words"].get(product_type, []) +
                  rules.get("product_type_accept", {}).get(product_type, []))
    personalized = item.get("personalized")
    if personalized is None and checker._found_phrases((item.get("original_title") or "").lower(), rules["custom_words"]):
        personalized = "original"
    custom_line = CUSTOM_LINES[personalized].format(chars=rules["custom_within_chars"])
    short, long = rules["length_options"]["short"], rules["length_options"]["long"]
    text = PROMPT.format(short_min=short["min"], short_max=short["max"], long_min=long["min"], long_max=long["max"],
                         options=OPTIONS, mode_line=mode_line, facts="\n".join(facts) or "- (không có)",
                         min_chars=length["min_chars"], max_chars=length["max_chars"],
                         target_min=length["target_min"], target_max=length["target_max"],
                         keyword_chars=rules["main_keyword_within_chars"], max_repeat=rules["max_word_repeat"],
                         product_type=product_type or "không rõ", custom_line=custom_line,
                         type_names=", ".join(type_names) or "theo ảnh", type_chars=rules["product_type_within_chars"],
                         blocked_names=", ".join(rules["product_words_blocked"]),
                         names_min=rules["product_names"]["min"], names_max=rules["product_names"]["max"],
                         recipients_min=rules["recipient_names"]["min"])
    if retry_errors:
        text += RETRY_LINE.format(options=OPTIONS, errors="; ".join(sorted(set(retry_errors))))
    return text


def validate(answer):
    """Kiểm định dạng GPT trả. Sai định dạng thì ném ValueError."""
    titles = answer.get("titles") if isinstance(answer, dict) else None
    if not isinstance(titles, list) or not titles:
        raise ValueError("thiếu danh sách titles")
    if len(titles) != OPTIONS:
        raise ValueError("phải có đúng {} title".format(OPTIONS))
    for entry in titles:
        if not isinstance(entry, dict) or not str(entry.get("title", "")).strip():
            raise ValueError("có mục title rỗng hoặc sai kiểu")
    return titles


def _score(result):
    """Xếp hạng: qua luật trước, ít cảnh báo hơn trước; gợi ý (`hint`) không tính."""
    warnings = sum(1 for v in result["violations"] if v["level"] == "warning")
    return (not result["passed"], result["severe"], warnings)


def length_group(chars, rules):
    """Nhóm độ dài để seller chọn: short, long hoặc free."""
    for name, limit in rules.get("length_options", {}).items():
        if limit["min"] <= chars <= limit["max"]:
            return name
    return "free"


def write(item, image, ask, rules=None, model=None):
    """Viết title cho `item`. `ask(image, prompt, schema, model=...)` là hàm gọi GPT (providers.codex.ask)."""
    rules = rules or checker.load_rules()
    attempts, retry_errors, checked = 0, None, []
    while attempts < MAX_ATTEMPTS:
        attempts += 1
        prompt = build_prompt(item, rules, retry_errors)
        try:
            titles = validate(ask(image, prompt, SCHEMA, model=model))
        except Exception as error:  # lỗi kỹ thuật hoặc sai định dạng: không bịa title
            return _result(item, rules, "error", [], attempts, note="GPT lỗi: {}".format(type(error).__name__))
        checked = []
        for entry in titles:
            result = checker.check(entry["title"], item, rules)
            result["main_keyword"] = entry.get("main_keyword", "")
            checked.append(result)
        if any(r["passed"] for r in checked):
            break
        retry_errors = [v["code"] for r in checked for v in r["violations"] if v["level"] == "error"]
    checked.sort(key=_score)
    status = "completed" if any(r["passed"] for r in checked) else "needs_review"
    note = "" if status == "completed" else "Không title nào qua luật cứng sau {} lần; seller cần sửa tay.".format(attempts)
    if status == "completed":  # GPT hay đếm sai ký tự: báo cho seller, không gửi lại chỉ vì độ dài
        groups = {length_group(r["chars"], rules) for r in checked if r["passed"]}
        missing = ["{}–{}".format(v["min"], v["max"]) for k, v in rules["length_options"].items() if k not in groups]
        if missing:
            note = "Chưa có title dùng được dài {} ký tự.".format(" và ".join(missing))
    return _result(item, rules, status, checked, attempts, note=note)


def _result(item, rules, status, checked, attempts, note=""):
    options = []
    for rank, r in enumerate(checked, 1):
        options.append({"rank": rank, "title": r["title"], "chars": r["chars"],
                        "length_group": length_group(r["chars"], rules), "main_keyword": r["main_keyword"],
                        "passed": r["passed"], "severe": r["severe"],
                        "violations": [{"code": v["code"], "level": v["level"], "message": v["message"]}
                                       for v in r["violations"]]})
    return {"status": status, "mode": mode(item), "options": options, "decision_source": "gpt",
            "attempts": attempts, "prompt_version": PROMPT_VERSION, "rules_version": rules["version"], "note": note}
