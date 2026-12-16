"""Bộ test kế tiếp trace-v0.6 (review 12/12 bước 2 và 5): đo bản sau p7, vì trace-v0.5 đã khoá cho p7.

Chạy từ gốc repo, theo thứ tự:
    python -m training.backtracking.trace_v0_6 download   # chọn và tải design mới từ file bán chạy (chạy lại được)
    python -m training.backtracking.trace_v0_6 build      # chọn 150 cặp, dựng ảnh mockup và hai trang chấm mù
    python -m training.backtracking.trace_v0_6 agree      # sau khi có nguoi-1.csv, nguoi-2.csv: kappa, chưa đạt thì dừng
    python -m training.backtracking.trace_v0_6 lech       # trang cặp lệch cho người thứ ba, xuất trong-tai.csv

Design: chỉ lấy design mặt trước của các loại áo Gildan (Sweatshirt, Hoodie, T-Shirt, Youth) trong file đơn bán chạy
(data/bảng màu bán chạy theo loại áo.csv), chưa từng tải về dự án. Thứ tự cố định theo mã băm của link; danh sách link
ghi ở urls.txt lần đầu, lần sau dùng lại. Lúc dựng còn bỏ design trùng nội dung với design đã dùng ở bất kỳ đâu.

Cặp: màu bán chạy có mockup chuẩn như trace-v0.5 (new_trace.bestseller_palette), mỗi design một cặp. Khác trace-v0.5:
nhóm phần in gần màu áo ≥ 80% tách riêng ("rat_nguy") vì ở trace-v0.5 nhóm này ra Không hợp 10/14 còn 50–80% chỉ
20/76; chia 50 / 70 / 20 / 10 để có ≥ 50 ca Không hợp (review cần ≥ 50; trace-v0.5 chỉ có 34). Số đo chỉ dùng để chọn,
không ghi vào pairs.jsonl, không hiện trên trang chấm.

Người chấm: hai người chấm mù độc lập (một người là designer) theo định nghĩa nhãn đã chốt và trang ảnh mẫu; kappa
≥ 0,6 rồi mới chạy agent, một lần.
"""

import argparse
import csv
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

from training.backtracking import new_trace, rating_pairs
from training.datasets import design_store, popular_scope, standard_colors

ROOT = Path(__file__).resolve().parents[2]
VERSION = "trace-v0.6"
FOLDER = ROOT / "data/evaluation/cham_trace_v0.6"
ORDERS = ROOT / "data/bảng màu bán chạy theo loại áo.csv"
SHIRTS = ("Sweatshirt", "Hoodie", "T-Shirt", "Youth")  # loại áo Gildan có màu trong bảng màu chuẩn
DOWNLOAD_COUNT = 450  # dư so với 150 cặp: còn bỏ design trùng, design không tải được, và cần đủ ca rất nguy
GROUPS = {"rat_nguy": (0.8, 1.01), "nguy": (0.5, 0.8), "giua": (0.2, 0.5), "ro": (0.0, 0.05)}
QUOTA = {"rat_nguy": 50, "nguy": 70, "giua": 20, "ro": 10}
MAX_PER_HEX = 12
PREFIX = "t6"


def _order(text):
    return hashlib.sha256(text.encode()).hexdigest()


def pick_urls(rows, known, count, shirts=SHIRTS):
    """count link design mặt trước của loại áo trong shirts, chưa có trong known; thứ tự cố định theo mã băm link."""
    found = {r["design_front"] for r in rows
             if r["shirt_type"] in shirts and r["design_front"] not in ("", "NULL") and r["design_front"] not in known}
    return sorted(found, key=_order)[:count]


def chosen_urls(folder=FOLDER, count=DOWNLOAD_COUNT):
    path = folder / "urls.txt"
    if path.exists():
        return path.read_text(encoding="utf-8").split()
    with ORDERS.open(encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    urls = pick_urls(rows, set(design_store.load_sources().values()), count)
    folder.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(f"{url}\n" for url in urls), encoding="utf-8")
    return urls


def _fetch(url):
    try:
        return design_store.from_url(url, remember=False).stem, url, None
    except ValueError as error:
        return None, url, str(error)


def download(workers=8, folder=FOLDER, urls=None):
    """Tải design của urls (mặc định urls.txt của trace-v0.6) chưa có trên máy, song song; ghi nguồn một lần."""
    urls = chosen_urls(folder) if urls is None else urls
    have = set(design_store.load_sources().values())
    todo = [url for url in urls if url not in have]
    done, failed = 0, 0
    with ThreadPoolExecutor(workers) as pool:
        for sha, url, error in pool.map(_fetch, todo):
            if sha:  # ghi nguồn ngay ở luồng chính (record() viết lại cả bảng): dừng giữa chừng không mất design đã tải
                design_store.record(sha, url)
                done += 1
            else:
                failed += 1
    print(f"{len(urls)} link, đã có {len(urls) - len(todo)}, tải mới {done}, lỗi {failed}")


def designs(folder=FOLDER):
    """Mã băm đủ của design trong urls.txt đã tải, bỏ design trùng nội dung với design đã dùng ở nơi khác."""
    by_url = {url: sha for sha, url in design_store.load_sources().items()}
    shas = {by_url[url] for url in chosen_urls(folder) if url in by_url}
    used = new_trace.used_designs()
    return sorted(sha for sha in shas if sha[:16] not in used)


def build(folder=FOLDER):
    from training.datasets import standard_mockups

    if (folder / "pairs.jsonl").exists():
        raise SystemExit(f"Đã có {folder / 'pairs.jsonl'}; không tạo lại để câu trả lời không lệch cặp.")
    table = standard_mockups.rows()
    palette, skipped = new_trace.bestseller_palette(popular_scope.load_scope(), standard_colors.load(), table)
    found = designs(folder)
    with ProcessPoolExecutor() as pool:
        candidates = [c for measured in pool.map(new_trace._measure, [(sha, palette) for sha in found])
                      for c in measured]
    pairs = new_trace.select(candidates, QUOTA, MAX_PER_HEX, groups=GROUPS, prefix=PREFIX)
    for pair in pairs:
        standard_mockups.compose(design_store.ensure(ROOT / pair["local_path"]), pair["color_name"],
                                 folder / "images" / f"{pair['pair_id']}.png", table=table)
    (folder / "pairs.jsonl").write_text("".join(json.dumps(p, ensure_ascii=False) + "\n" for p in pairs),
                                        encoding="utf-8")
    for rater in new_trace.RATERS:
        (folder / f"index-{rater}.html").write_text(
            rating_pairs.render_page(pairs, f"trace_v0_6_{rater.replace('-', '_')}"), encoding="utf-8")
    available = {name: sum(new_trace.group_of(c["close"], GROUPS) == name for c in candidates) for name in QUOTA}
    picked = {name: 0 for name in QUOTA}
    close = {(c["design_id"], c["color_hex"]): c["close"] for c in candidates}
    for p in pairs:
        picked[new_trace.group_of(close[(p["design_id"], p["color_hex"])], GROUPS)] += 1
    print(f"màu bán chạy dùng được {len(palette)} (bỏ {len(skipped)})")
    print(f"design {len(found)}, ứng viên theo nhóm {available}, chọn {len(pairs)} cặp {picked}, "
          f"{len({p['color_hex'] for p in pairs})} hex → {folder}")
    if picked != QUOTA:
        print("Chưa đủ quota nhóm nào đó: tăng DOWNLOAD_COUNT, xoá pairs.jsonl và images/, chạy download rồi build lại.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("download", "build", "agree", "lech"))
    parser.add_argument("--workers", type=int, default=8, help="số luồng tải (download)")
    args = parser.parse_args()
    if args.command == "download":
        download(args.workers)
    elif args.command == "build":
        build()
    elif args.command == "agree":
        new_trace.agree(FOLDER, GROUPS)
    else:
        new_trace.disagreement_page(FOLDER)


if __name__ == "__main__":
    main()
