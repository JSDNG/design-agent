"""Thử tay agent title với file trên máy, không cần server.

Kiểm một title có sẵn (không gọi AI):
    .venv/bin/python -m tools.write_title --type tshirt --material "100% cotton" --title "Mama Bear Shirt, …"
Viết 3 title (gửi ảnh cho AI theo AGENT_AI_PROVIDER; thêm --original-title "…" để viết lại):
    .venv/bin/python -m tools.write_title --type tshirt --design ao.png --niche mom
"""

import argparse
import json

from agents.title_writer import checker
from app.core import titles
from app.core.config import Settings

FIELDS = ("audience", "material", "blank_brand", "occasion", "niche", "design_name", "main_keyword", "original_title")


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--design", help="file PNG đem in: viết 3 title")
    source.add_argument("--title", help="chỉ kiểm title này, không gọi AI")
    parser.add_argument("--type", dest="product_type", required=True, choices=sorted(checker.load_rules()["product_type_words"]))
    parser.add_argument("--personalized", choices=("yes", "no"), help="khách có đặt chữ riêng được không")
    for name in FIELDS:
        parser.add_argument("--" + name.replace("_", "-"))
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    item = {name: getattr(args, name) for name in ("product_type", *FIELDS) if getattr(args, name)}
    if args.personalized:
        item["personalized"] = args.personalized == "yes"
    if args.title:
        result = checker.check(args.title, item)
    else:
        result = titles.default_service(Settings.from_env()).suggest(args.design, item)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
