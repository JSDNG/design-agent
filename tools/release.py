"""Đóng gói bản phát hành agent: file phiên bản (release manifest), kiểm khớp, kiểm hồi quy, xuất zip.

Chạy từ gốc repo:
    python -m tools.release --write        # cập nhật phần tự sinh của releases/agent-v0.3.json (giữ phần ghi tay)
    python -m tools.release --verify       # repo còn khớp bản phát hành không (mã băm từng file, phiên bản luật / lời dặn)
    python -m tools.release --regression   # chạy lại code trên bộ trace, so với lượt code của vòng chấm (cần data/ trên máy)
    python -m tools.release --export       # kiểm khớp, mọi hãng bảng màu chuẩn đã da_training, rồi xuất zip
Bản cũ: thêm --manifest releases/agent-v0.2.json (vd. --verify; repo hiện tại không còn khớp bản cũ).
"""

import argparse
import datetime
import hashlib
import json
import subprocess
import sys
import zipfile
from pathlib import Path

from agents.color_classifier import mockup
from training.datasets import standard_colors

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "releases/agent-v0.3.json"  # bản đang làm
DIST = ROOT / "dist"
REFERENCES_DIR = ROOT / "agents/color_classifier/references"
# Tài liệu của agent, sinh từ đúng dữ liệu code đang dùng (tools/agent_references.py).
REFERENCE_FILES = ("luat.md", "dau-vao-dau-ra.md", "bang-mau-hex.md", "kiem-chung.md")

# quyet_dinh: đổi là kết quả có thể đổi, phải lên phiên bản mới. chay: lớp gọi agent. moi_truong: thư viện.
FILES = [
    ("configs/rules-v4.2.json", "quyet_dinh"),
    ("agents/color_classifier/contract.py", "quyet_dinh"),
    ("agents/color_classifier/decision.py", "quyet_dinh"),
    ("agents/color_classifier/vision.py", "quyet_dinh"),
    ("agents/color_classifier/workflow.py", "quyet_dinh"),
    ("agents/color_classifier/mockup.py", "quyet_dinh"),
    ("tools/__init__.py", "quyet_dinh"),
    ("tools/color_analysis/__init__.py", "quyet_dinh"),
    ("tools/color_analysis/garment_hex.py", "quyet_dinh"),
    ("tools/contrast_analysis/__init__.py", "quyet_dinh"),
    ("tools/contrast_analysis/exposed.py", "quyet_dinh"),
    ("tools/contrast_analysis/metrics.py", "quyet_dinh"),
    ("tools/image_analysis/__init__.py", "quyet_dinh"),
    ("tools/image_analysis/load_design.py", "quyet_dinh"),
    ("agents/color_classifier/SKILL.md", "huong_dan"),
    ("agents/color_classifier/references/luat.md", "huong_dan"),
    ("agents/color_classifier/references/dau-vao-dau-ra.md", "huong_dan"),
    ("agents/color_classifier/references/bang-mau-hex.md", "huong_dan"),
    ("agents/color_classifier/references/kiem-chung.md", "huong_dan"),
    ("app/api/main.py", "chay"),
    ("app/core/callbacks.py", "chay"),
    ("app/core/checks.py", "chay"),
    ("app/core/config.py", "chay"),
    ("app/core/jobs.py", "chay"),
    ("app/schemas/checks.py", "chay"),
    ("app/schemas/jobs.py", "chay"),
    ("tools/measure_design.py", "chay"),
    ("providers/errors.py", "chay"),
    ("providers/openai_api.py", "chay"),
    ("training/datasets/base_source.py", "chay"),
    ("training/datasets/build_case_list.py", "chay"),
    ("training/datasets/build_hop_samples.py", "chay"),
    ("training/datasets/build_popular_colors.py", "chay"),
    ("training/datasets/color_names.py", "chay"),
    ("training/datasets/design_store.py", "chay"),
    ("training/datasets/hex_table.py", "chay"),
    ("training/datasets/popular_scope.py", "chay"),
    ("training/datasets/standard_colors.py", "chay"),
    ("pyproject.toml", "moi_truong"),
    ("uv.lock", "moi_truong"),
    (".env.example", "moi_truong"),
    ("deploy/debian/design-color-agent.service", "moi_truong"),
    ("deploy/debian/Caddyfile.example", "moi_truong"),
]
# Bảng màu chuẩn của từng hãng: lấy theo sổ trạng thái, thêm hãng không phải sửa ở đây.
FILES += [(source.snapshot.relative_to(ROOT).as_posix(), "quyet_dinh") for source in standard_colors.sources()]
FILES += [(standard_colors.STATUS_PATH.relative_to(ROOT).as_posix(), "chay")]
FILES += [(standard_colors.IN_USE_PATH.relative_to(ROOT).as_posix(), "quyet_dinh")]
# Mockup trơn GPT xem (mockup.py): bảng vùng in và đúng các ảnh mặt trước của bộ; đổi ảnh là kết quả có thể đổi.
FILES += [("configs/mockups.csv", "quyet_dinh")]
FILES += [(found.path.relative_to(ROOT).as_posix(), "quyet_dinh")
          for found in mockup.load_set({}).mockups.values()]
# Trường so khi kiểm hồi quy: quyết định của code cho từng ca.
DECISION_FIELDS = ("status", "label", "score", "reason_codes", "decision_source")


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def current_versions():
    from agents.color_classifier import contract, decision, vision
    from tools.contrast_analysis import metrics

    return {"rule_version": decision.load_rules()["version"], "prompt_version": vision.PROMPT_VERSION,
            "metrics_version": metrics.METRICS_VERSION, "reason_codes": list(contract.REASON_CODES)}


def git_commit(root=ROOT):
    return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=root, capture_output=True, text=True,
                          check=True).stdout.strip()


def refresh(manifest, root, files, versions, commit, now):
    """Cập nhật phần tự sinh (phiên bản, commit, mã băm file); giữ nguyên phần ghi tay."""
    root = Path(root)
    missing = [path for path, _ in files if not (root / path).is_file()]
    if missing:
        raise FileNotFoundError(f"Thiếu file: {', '.join(missing)}")
    return {**manifest, "versions": versions, "built_from_commit": commit,
            "built_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "files": [{"path": path, "role": role, "sha256": sha256(root / path)} for path, role in files]}


# Cổng cứng (review 12/12/2026, không bình quân điểm): lỗi nặng (đáp án Không hợp mà agent cho Hợp) quá 2% số ca
# Không hợp của bộ test là chưa đạt; bảo mật phải đạt. Điểm trung bình chỉ để tham khảo, không phải cổng.
HEAVY_ERROR_LIMIT = 0.02


def acceptance_failures(evaluation):
    """Lý do bản chưa đạt cổng nghiệm thu; rỗng là đạt. Đọc heavy_errors, khong_hop_cases, security_passed.

    Thiếu trường nào thì tính là chưa đạt, không cho qua vì thiếu số.
    """
    failures = []
    khong_hop = evaluation.get("khong_hop_cases")
    if not khong_hop:
        failures.append("chưa ghi số ca Không hợp của bộ test (khong_hop_cases)")
    else:
        share = evaluation["heavy_errors"] / khong_hop
        if share > HEAVY_ERROR_LIMIT:
            failures.append(f"lỗi nặng {evaluation['heavy_errors']}/{khong_hop} ca Không hợp ({share:.1%}) quá mốc "
                            f"{HEAVY_ERROR_LIMIT:.0%}")
    if evaluation.get("security_passed") is not True:
        failures.append("bảo mật chưa ghi là đạt (security_passed)")
    return failures


def verify(manifest, root, versions):
    """Danh sách chỗ lệch so với bản phát hành; rỗng là khớp. Bản ghi "passed" mà không qua mốc cũng là lệch."""
    problems = []
    evaluation = manifest.get("evaluation")
    if evaluation and evaluation.get("passed"):
        problems += [f"evaluation.passed = true nhưng {reason}" for reason in acceptance_failures(evaluation)]
    for key, value in manifest.get("versions", {}).items():
        if versions.get(key) != value:
            problems.append(f"{key}: bản phát hành {value}, hiện tại {versions.get(key)}")
    for item in manifest.get("files", []):
        path = Path(root) / item["path"]
        if not path.is_file():
            problems.append(f"{item['path']}: không còn file")
        elif sha256(path) != item["sha256"]:
            problems.append(f"{item['path']}: nội dung đã đổi")
    return problems


def reference_docs(manifest, versions):
    """{tên file: nội dung} của references/, từ luật, bảng màu, bảng hex, hợp đồng và kết quả kiểm chứng hiện tại."""
    from agents.color_classifier import contract, decision
    from app.schemas.checks import MAX_COLORS
    from tools import agent_references
    return agent_references.render_all(decision.load_rules(), contract, MAX_COLORS, versions["prompt_version"],
                                       standard_colors.in_use_rows(),
                                       manifest["evaluation"], versions)


def write_references(refs_dir, docs):
    """Ghi tài liệu; xoá file cũ không còn trong danh sách."""
    refs_dir = Path(refs_dir)
    refs_dir.mkdir(parents=True, exist_ok=True)
    for path in refs_dir.iterdir():
        if path.is_file() and path.name not in docs:
            path.unlink()
    for name, text in docs.items():
        (refs_dir / name).write_text(text, encoding="utf-8")


def check_references(refs_dir, docs):
    """Tài liệu thiếu, lệch dữ liệu hiện tại, hoặc thừa."""
    refs_dir = Path(refs_dir)
    problems = []
    for name, text in docs.items():
        path = refs_dir / name
        if not path.is_file():
            problems.append(f"references/{name}: chưa sinh")
        elif path.read_text(encoding="utf-8") != text:
            problems.append(f"references/{name}: lệch dữ liệu hiện tại, chạy --write")
    if refs_dir.is_dir():
        problems += [f"references/{p.name}: file thừa" for p in refs_dir.iterdir() if p.is_file() and p.name not in docs]
    return problems


def regression_diff(baseline, fresh):
    """sample_id có quyết định khác lượt gốc (hoặc thiếu trong lượt mới)."""
    now = {row["sample_id"]: row for row in fresh}
    return [row["sample_id"] for row in baseline
            if row["sample_id"] not in now
            or any(row.get(key) != now[row["sample_id"]].get(key) for key in DECISION_FIELDS)]


def export(manifest, root, out_dir):
    """Zip tự chạy được: một thư mục gốc chứa release.json và mọi file trong bản phát hành."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    name = f"design-color-agent-v{manifest['version']}"
    out = out_dir / f"{name}.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(f"{name}/release.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
        for item in manifest["files"]:
            archive.write(Path(root) / item["path"], f"{name}/{item['path']}")
    return out


def run_regression(manifest):
    """Chạy lại code trên bộ trace có lượt code gốc (mục regression, thiếu thì evaluation); trả về (số ca, sample_id lệch)."""
    from agents.color_classifier import decision
    from evaluation.evaluators import run_tool_a
    from training.datasets import hex_table

    source = manifest.get("regression") or manifest["evaluation"]
    baseline_id = source["code_run_id"]
    trace = run_tool_a.TRACES[source["dataset_version"]]
    baseline = [row["result"] for row in run_tool_a.read_jsonl(trace / "runs.jsonl") if row["run_id"] == baseline_id]
    if not baseline:
        raise SystemExit(f"Không thấy lượt {baseline_id} trong {trace / 'runs.jsonl'}")
    cases = run_tool_a.read_jsonl(trace / "cases.jsonl")
    fresh = [result for result, _ in run_tool_a.run(cases, hex_table.hexes, decision.load_rules())]
    return len(baseline), regression_diff(baseline, fresh)


def load(path=MANIFEST):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    action = parser.add_mutually_exclusive_group(required=True)
    for flag in ("--write", "--verify", "--regression", "--export"):
        action.add_argument(flag, action="store_true")
    parser.add_argument("--manifest", type=Path, default=MANIFEST, help="file phiên bản (mặc định bản đang làm)")
    args = parser.parse_args()
    manifest_path = args.manifest if args.manifest.is_absolute() else ROOT / args.manifest
    manifest = load(manifest_path)

    if args.write:
        versions = current_versions()
        write_references(REFERENCES_DIR, reference_docs(manifest, versions))
        manifest = refresh(manifest, ROOT, FILES, versions, git_commit(),
                           datetime.datetime.now(datetime.timezone.utc))
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Đã ghi {manifest_path.relative_to(ROOT)}: {len(manifest['files'])} file, {manifest['versions']['rule_version']}"
              f" / {manifest['versions']['prompt_version']}")
        return
    if args.regression:
        total, changed = run_regression(manifest)
        print(f"Hồi quy: {total - len(changed)}/{total} ca giữ nguyên quyết định của code"
              + (f"; lệch: {', '.join(changed)}" if changed else ""))
        sys.exit(1 if changed else 0)

    versions = current_versions()
    problems = check_references(REFERENCES_DIR, reference_docs(manifest, versions)) + verify(manifest, ROOT, versions)
    if problems:
        print("Repo không còn khớp bản phát hành v" + manifest["version"] + ":\n- " + "\n- ".join(problems))
        sys.exit(1)
    if args.verify:
        print(f"Khớp bản phát hành v{manifest['version']} ({len(manifest['files'])} file)")
        return
    pending = standard_colors.untrained()
    if pending:
        print("Chưa xuất được: bảng màu chuẩn chưa training xong (xem docs/data/bang-mau-chuan/trang-thai.json): "
              + ", ".join(pending))
        sys.exit(1)
    out = export(manifest, ROOT, DIST)
    print(f"Đã xuất {out.relative_to(ROOT)} ({out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
