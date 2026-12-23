"""Tool A: kiểm một title theo luật cứng (configs/title-rules-vX.json). Không gọi mạng, không gọi GPT.

Mỗi vi phạm có mã, mức (`error` chặn title, `warning` cần xem lại, `hint` chỉ là gợi ý, không tính khi xếp hạng) và một câu tiếng Việt cho seller.
Mã nằm trong `severe_codes` là lỗi nặng: title vi phạm IP hoặc ghi sai sự thật về sản phẩm.
"""

import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_RULES = ROOT / "configs" / "title-rules-v1.json"

MESSAGES = {
    "too_long": "Title dài {chars} ký tự, vượt giới hạn {max_chars} của sàn.",
    "too_short": "Title chỉ có {chars} ký tự, ngắn hơn mức tối thiểu {min_chars}.",
    "length_off_target": "Title dài {chars} ký tự, ngoài khoảng nên dùng {target_min}–{target_max}.",
    "bad_chars": "Title có ký tự không được dùng (emoji hoặc ký tự đặc biệt): {found}.",
    "all_caps_word": "Từ viết hoa toàn bộ: {found}. Chỉ viết hoa chữ cái đầu.",
    "not_title_case": "Từ chưa viết hoa chữ cái đầu: {found}.",
    "promo_word": "Title có từ quảng cáo bị cấm: {found}.",
    "promo_word_review": "Title có từ dễ bị coi là quảng cáo, cần xem lại: {found}.",
    "ip_brand": "Title có tên thương hiệu hoặc nhân vật có bản quyền: {found}.",
    "keyword_repeat": "Từ lặp quá {max_repeat} lần: {found}.",
    "main_keyword_missing": "Title không có keyword chính \"{keyword}\".",
    "main_keyword_late": "Keyword chính \"{keyword}\" nằm sau ký tự thứ {limit}, dễ bị cắt trên điện thoại.",
    "product_type_mismatch": "Title ghi loại sản phẩm khác với sản phẩm thật: {found}.",
    "product_type_missing": "Title chưa có tên loại sản phẩm.",
    "material_not_in_input": "Title ghi chất liệu không có trong thông tin sản phẩm: {found}.",
    "original_keyword_dropped": "Title mới bỏ mất keyword chính \"{keyword}\" của title gốc.",
    "discount_tag": "Title có nhãn giảm giá: {found}.",
    "trailing_code": "Cuối title có mã quản lý \"{found}\". Bỏ khỏi title.",
    "trailing_number_review": "Cuối title có số \"{found}\", xem có phải mã quản lý không.",
    "shop_name": "Title có tên shop: {found}. Bỏ khỏi title.",
    "blank_brand_not_in_input": "Title ghi hãng phôi {found} nhưng thông tin sản phẩm không ghi hãng này.",
    "custom_not_in_input": "Title ghi {found} nhưng sản phẩm không cho khách đặt chữ riêng.",
    "custom_unconfirmed": "Title ghi {found}; cần xác nhận khách có đặt chữ riêng được không.",
    "custom_late": "Sản phẩm đặt chữ riêng được nhưng {limit} ký tự đầu chưa có Custom hoặc Personalized.",
    "product_word_blocked": "Title ghi {found}, tên gọi loại áo không được dùng.",
    "garment_color": "Title ghi màu áo: {found}. Bỏ đi, vì listing bán nhiều màu và người mua dễ nhầm.",
    "color_review": "Title có từ chỉ màu: {found}. Chỉ giữ nếu đây là màu của hình in, không phải màu áo.",
    "product_type_late": "Tên loại áo chưa nằm trong {limit} ký tự đầu.",
    "product_names_count": "Title có {count} tên gọi loại áo, nên có {min}–{max}.",
    "recipient_names_few": "Title nhóm mẹ và bà mới có {count} tên gọi người nhận, nên có từ {min}.",
    "gift_missing": "Title chưa có từ Gift.",
    "style_missing": "Title chưa có từ phong cách hoặc hoạ tiết.",
}


def load_rules(path=DEFAULT_RULES):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _has_phrase(text, phrase):
    return re.search(r"(?<![a-z0-9])" + re.escape(phrase) + r"(?![a-z0-9])", text) is not None


def _found_phrases(text, phrases):
    return [p for p in phrases if _has_phrase(text, p)]


def _garment_colors(text, rules):
    """Màu áo: tên màu phôi, màu đứng ngay trước tên áo ("Black Graphic Tee") hoặc sau "in" ("Shirt in Black")."""
    found = _found_phrases(text, rules.get("blank_color_names", []))
    colors = rules.get("color_words", [])
    if not colors:
        return found
    garments = {w for words in rules["product_type_words"].values() for w in words}
    for words in rules.get("product_type_accept", {}).values():
        garments.update(words)

    def any_of(words):
        return "(?:" + "|".join(re.escape(w) for w in sorted(words, key=len, reverse=True)) + ")"

    color, garment = any_of(colors), any_of(garments) + "s?"
    gap = r"(?:" + any_of(rules.get("color_garment_gap_words", []) or ["-"]) + r"[ -]+)*"
    for pattern in (r"(?<![a-z0-9])" + color + r"[ -]+" + gap + garment + r"(?![a-z0-9])",
                    r"(?<![a-z0-9])" + garment + r" in (?:light |dark )?" + color + r"(?![a-z0-9])(?=\s*(?:,|$))"):
        found += [m.group(0) for m in re.finditer(pattern, text)]
    return found


def _take_phrases(text, phrases):
    """Tìm cụm dài trước rồi xoá khỏi text, để "t-shirt" không bị đếm thêm một lần là "shirt". Nhận cả số nhiều."""
    found = []
    for phrase in sorted(set(phrases), key=len, reverse=True):
        pattern = r"(?<![a-z0-9])" + re.escape(phrase) + r"s?(?![a-z0-9])"
        if re.search(pattern, text):
            found.append(phrase)
            text = re.sub(pattern, " ", text)
    return found


def _first_end(text, phrases):
    """Vị trí kết thúc sớm nhất của một trong các cụm; None nếu không có."""
    ends = [m.end() for p in phrases for m in [re.search(r"(?<![a-z0-9])" + re.escape(p) + r"s?(?![a-z0-9])", text)] if m]
    return min(ends) if ends else None


def trailing_code(title, rules):
    """Mã quản lý ở cuối title (Oct3, 1SN, MX1), không tính size, thứ tự hay thập niên (2XL, 4th, 90s)."""
    pattern = rules.get("trailing_code_pattern")
    match = re.search(pattern, title.rstrip(" ,")) if pattern else None
    if match and not re.match(rules["trailing_code_ignore_pattern"], match.group(1).lower()):
        return match.group(1)
    return None


def _check_v1(title, lower, item, rules):
    """Các luật thêm từ v1. Luật nào không có khoá trong file luật thì bỏ qua, nên luật v0 vẫn chạy như cũ."""
    out = []
    if rules.get("discount_pattern"):
        found = re.findall(rules["discount_pattern"], lower)
        if found:
            out.append(_violation("discount_tag", "error", rules, found=", ".join(found)))
    code = trailing_code(title, rules)
    if code:
        out.append(_violation("trailing_code", "error", rules, found=code))
    elif rules.get("trailing_number_pattern"):
        match = re.search(rules["trailing_number_pattern"], title.rstrip(" ,"))
        if match:
            out.append(_violation("trailing_number_review", "warning", rules, found=match.group(1)))
    shops = _found_phrases(lower, rules.get("shop_names", []))
    if shops:
        out.append(_violation("shop_name", "error", rules, found=", ".join(shops)))

    blank = (item.get("blank_brand") or "").lower()
    brands = [b for b in _found_phrases(lower, rules.get("blank_brands", [])) if not _has_phrase(blank, b)]
    if brands:
        out.append(_violation("blank_brand_not_in_input", "error", rules, found=", ".join(brands)))

    custom_words = rules.get("custom_words", [])
    custom = _found_phrases(lower, custom_words)
    personalized = item.get("personalized")  # True, False hoặc None (chưa biết)
    if custom and personalized is False:
        out.append(_violation("custom_not_in_input", "error", rules, found=", ".join(custom)))
    elif custom and personalized is None:
        out.append(_violation("custom_unconfirmed", "warning", rules, found=", ".join(custom)))
    elif custom_words and personalized:
        end = _first_end(lower, custom_words)
        if end is None or end > rules["custom_within_chars"]:
            out.append(_violation("custom_late", "warning", rules, limit=rules["custom_within_chars"]))

    blocked = _take_phrases(lower, rules.get("product_words_blocked", []))
    if blocked:
        out.append(_violation("product_word_blocked", "error", rules, found=", ".join(blocked)))

    uncolored = lower
    for phrase in rules.get("color_words_allowed_in", []):
        uncolored = re.sub(r"(?<![a-z0-9])" + re.escape(phrase) + r"(?![a-z0-9])", " ", uncolored)
    garment = _garment_colors(uncolored, rules)
    if garment:
        out.append(_violation("garment_color", "error", rules, found=", ".join(garment)))
    else:
        colors = _found_phrases(uncolored, rules.get("color_words", []))
        if colors:
            out.append(_violation("color_review", "warning", rules, found=", ".join(colors)))

    names = rules.get("product_names")
    own = rules["product_type_words"].get(item.get("product_type"))
    if names and own:
        accept = rules.get("product_type_accept", {}).get(item["product_type"], [])
        end = _first_end(lower, own)
        if end is not None and end > rules["product_type_within_chars"]:
            out.append(_violation("product_type_late", "warning", rules, limit=rules["product_type_within_chars"]))
        count = len(_take_phrases(lower, own + accept))
        if not names["min"] <= count <= names["max"]:
            out.append(_violation("product_names_count", "warning", rules, count=count, **names))

    recipients = rules.get("recipient_names")
    if recipients and _take_phrases(lower.split(",")[0], recipients["words"]):
        count = len(_take_phrases(lower, recipients["words"]))
        if count < recipients["min"]:
            out.append(_violation("recipient_names_few", "warning", rules, count=count, min=recipients["min"]))
    if rules.get("require_gift") and not _take_phrases(lower, ["gift"]):
        out.append(_violation("gift_missing", "warning", rules))
    if rules.get("style_words") and not _found_phrases(lower, rules["style_words"]):
        out.append(_violation("style_missing", "warning", rules))
    return out


def _normalize(word):
    word = word.strip("'")
    if word.endswith("'s"):
        word = word[:-2]
    if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        word = word[:-1]
    return word


def _violation(code, level, rules, **values):
    if code in rules.get("hint_codes", []):
        level = "hint"
    return {"code": code, "level": level, "severe": code in rules.get("severe_codes", []),
            "message": MESSAGES[code].format(**values)}


def check(title, item=None, rules=None):
    """Kiểm `title` cho sản phẩm `item` (dict, xem references/dau-vao-dau-ra.md). Trả dict kết quả."""
    rules = rules or load_rules()
    item = item or {}
    title = (title or "").strip()
    lower = title.lower()
    out = []
    length = rules["length"]
    chars = len(title)

    if chars > length["max_chars"]:
        out.append(_violation("too_long", "error", rules, chars=chars, max_chars=length["max_chars"]))
    elif chars < length["min_chars"]:
        out.append(_violation("too_short", "error", rules, chars=chars, min_chars=length["min_chars"]))
    elif not length["target_min"] <= chars <= length["target_max"]:
        out.append(_violation("length_off_target", "warning", rules, chars=chars,
                              target_min=length["target_min"], target_max=length["target_max"]))

    if title and not re.match(rules["allowed_chars_pattern"], title):
        bad = sorted({c for c in title if not re.match(rules["allowed_chars_pattern"], c)})
        out.append(_violation("bad_chars", "error", rules, found=" ".join(bad)))

    words = re.findall(r"[A-Za-z][A-Za-z0-9']*", title)
    allowed_caps = set(rules["allowed_all_caps"])
    caps = sorted({w for w in words if len(w) >= 2 and w.isupper() and w not in allowed_caps})
    if caps:
        out.append(_violation("all_caps_word", "error", rules, found=", ".join(caps)))

    small = set(rules["title_case_small_words"])
    lowercase = []
    for index, word in enumerate(re.findall(r"[^\s,]+", title)):
        first = word.split("-")[0].lstrip("(\"'")
        if not first or not first[0].isalpha() or not first[0].islower():
            continue
        if index == 0 or first.lower() not in small:
            if not any(c.isupper() for c in first[1:]):  # bỏ qua kiểu iPhone, eBay
                lowercase.append(word)
    if lowercase:
        out.append(_violation("not_title_case", "warning", rules, found=", ".join(lowercase)))

    promo = _found_phrases(lower, rules["promo_phrases"])
    if promo:
        out.append(_violation("promo_word", "error", rules, found=", ".join(promo)))
    review = [w for w in _found_phrases(lower, rules.get("promo_words_review", []))
              if not any(w in p for p in promo)]
    if review:
        out.append(_violation("promo_word_review", "warning", rules, found=", ".join(review)))

    ip = _found_phrases(lower, rules["ip_blocklist"])
    if ip:
        out.append(_violation("ip_brand", "error", rules, found=", ".join(ip)))

    ignore = set(rules["repeat_ignore_words"])
    counts = Counter(_normalize(w) for w in re.findall(r"[a-z0-9']+", lower) if w not in ignore)
    repeated = sorted(w for w, n in counts.items() if n > rules["max_word_repeat"] and w not in ignore)
    if repeated:
        out.append(_violation("keyword_repeat", "error", rules, found=", ".join(repeated),
                              max_repeat=rules["max_word_repeat"]))

    keyword = (item.get("main_keyword") or "").strip().lower()
    if keyword:
        position = lower.find(keyword)
        limit = rules["main_keyword_within_chars"]
        if position < 0:
            out.append(_violation("main_keyword_missing", "error", rules, keyword=keyword))
        elif position + len(keyword) > limit:
            out.append(_violation("main_keyword_late", "warning", rules, keyword=keyword, limit=limit))
        original = (item.get("original_title") or "").lower()
        if original and keyword in original and position < 0:
            out.append(_violation("original_keyword_dropped", "warning", rules, keyword=keyword))

    product_type = item.get("product_type")
    type_words = rules["product_type_words"]
    if product_type in type_words:
        accept = rules.get("product_type_accept", {}).get(product_type)
        find = _found_phrases if accept is None else _take_phrases  # v0 không nhận số nhiều
        own = find(lower, type_words[product_type])
        others = []
        for other, phrases in type_words.items():
            if other != product_type:
                others += [p for p in find(lower, phrases) if p not in type_words[product_type]]
        if accept is not None and own:  # đã ghi đúng loại áo thì được dùng thêm tên gọi khác
            others = [p for p in others if p not in accept]
        if others:
            out.append(_violation("product_type_mismatch", "error", rules, found=", ".join(sorted(set(others)))))
        elif not own:
            out.append(_violation("product_type_missing", "warning", rules))

    material = (item.get("material") or "").lower()
    claimed = [m for m in _found_phrases(lower, rules["material_words"]) if not _has_phrase(material, m)]
    if claimed:
        out.append(_violation("material_not_in_input", "error", rules, found=", ".join(claimed)))

    out += _check_v1(title, lower, item, rules)

    errors = [v for v in out if v["level"] == "error"]
    return {"title": title, "chars": chars, "passed": not errors,
            "severe": any(v["severe"] for v in out), "violations": out}
