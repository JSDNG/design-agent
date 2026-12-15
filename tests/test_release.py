"""Test đóng gói bản phát hành agent: file phiên bản, kiểm khớp, kiểm hồi quy, xuất zip. Không gọi mạng."""

import datetime
import json
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools import agent_references, release  # noqa: E402

NOW = datetime.datetime(2026, 12, 9, 14, tzinfo=datetime.timezone.utc)


def tree(folder):
    root = Path(folder)
    (root / "configs").mkdir()
    (root / "configs/rules.json").write_text('{"version": "v4.1"}', encoding="utf-8")
    (root / "run.py").write_text("print('agent')\n", encoding="utf-8")
    return root, [("configs/rules.json", "quyet_dinh"), ("run.py", "chay")]


class ManifestTest(unittest.TestCase):
    def test_manifest_records_versions_commit_and_hash_of_every_file(self):
        with tempfile.TemporaryDirectory() as folder:
            root, files = tree(folder)
            manifest = release.refresh({}, root, files, {"rule_version": "v4.1"}, "abc123", NOW)
        self.assertEqual(manifest["versions"], {"rule_version": "v4.1"})
        self.assertEqual(manifest["built_from_commit"], "abc123")
        self.assertEqual(manifest["built_at"], "2026-12-09T14:00:00Z")
        self.assertEqual([(f["path"], f["role"]) for f in manifest["files"]], files)
        self.assertTrue(all(len(f["sha256"]) == 64 for f in manifest["files"]))

    def test_refresh_keeps_the_hand_written_fields(self):
        with tempfile.TemporaryDirectory() as folder:
            root, files = tree(folder)
            old = {"version": "0.1.0", "status": "chạy thử, chưa duyệt", "evaluation": {"average": 9.2}}
            manifest = release.refresh(old, root, files, {}, "abc", NOW)
        self.assertEqual((manifest["version"], manifest["status"], manifest["evaluation"]),
                         ("0.1.0", "chạy thử, chưa duyệt", {"average": 9.2}))

    def test_missing_file_cannot_be_released(self):
        with tempfile.TemporaryDirectory() as folder:
            root, files = tree(folder)
            with self.assertRaisesRegex(FileNotFoundError, "thieu.py"):
                release.refresh({}, root, files + [("thieu.py", "chay")], {}, "abc", NOW)


class VerifyTest(unittest.TestCase):
    def test_untouched_tree_matches(self):
        with tempfile.TemporaryDirectory() as folder:
            root, files = tree(folder)
            manifest = release.refresh({}, root, files, {"rule_version": "v4.1"}, "abc", NOW)
            self.assertEqual(release.verify(manifest, root, {"rule_version": "v4.1"}), [])

    def test_edited_file_and_changed_version_are_reported(self):
        with tempfile.TemporaryDirectory() as folder:
            root, files = tree(folder)
            manifest = release.refresh({}, root, files, {"rule_version": "v4.1"}, "abc", NOW)
            (root / "configs/rules.json").write_text('{"version": "v5"}', encoding="utf-8")
            problems = release.verify(manifest, root, {"rule_version": "v5"})
        self.assertEqual(len(problems), 2)
        self.assertTrue(any("configs/rules.json" in p for p in problems))
        self.assertTrue(any("rule_version" in p for p in problems))


class AcceptanceTest(unittest.TestCase):
    """Cổng cứng theo review 12/12: lỗi nặng ≤ 2% số ca Không hợp và bảo mật đạt; không bình quân điểm."""

    def evaluation(self, heavy=1, khong_hop=55, security=True, average=9.5, passed=True):
        return {"average": average, "heavy_errors": heavy, "khong_hop_cases": khong_hop, "cases": 107,
                "security_passed": security, "passed": passed}

    def test_one_heavy_error_in_55_khong_hop_cases_passes(self):
        self.assertEqual(release.acceptance_failures(self.evaluation(heavy=1)), [])  # 1,8%

    def test_heavy_errors_count_against_khong_hop_cases_not_all_cases(self):
        [reason] = release.acceptance_failures(self.evaluation(heavy=2))  # 2/107 = 1,9% nhưng 2/55 = 3,6%
        self.assertIn("lỗi nặng 2/55 ca Không hợp", reason)

    def test_average_score_is_not_a_gate(self):
        self.assertEqual(release.acceptance_failures(self.evaluation(average=6.0)), [])

    def test_security_must_pass(self):
        [reason] = release.acceptance_failures(self.evaluation(security=False))
        self.assertIn("bảo mật", reason)

    def test_missing_gate_fields_fail_instead_of_passing_silently(self):
        failures = release.acceptance_failures({"heavy_errors": 0, "cases": 107, "passed": True})
        self.assertEqual(len(failures), 2)

    def test_verify_rejects_a_manifest_marked_passed_that_fails_the_gate(self):
        with tempfile.TemporaryDirectory() as folder:
            root, files = tree(folder)
            manifest = release.refresh({"evaluation": self.evaluation(heavy=14)}, root, files, {}, "abc", NOW)
            self.assertEqual(len(release.verify(manifest, root, {})), 1)
            manifest["evaluation"]["passed"] = False
            self.assertEqual(release.verify(manifest, root, {}), [])


class RegressionTest(unittest.TestCase):
    def test_only_cases_whose_decision_changed_are_listed(self):
        def row(sample, label, score):
            return {"sample_id": sample, "status": "completed", "label": label, "score": score,
                    "reason_codes": [], "decision_source": "code"}

        baseline = [row("a", "hop", 9.0), row("b", "khong_hop", 0.0)]
        fresh = [row("a", "hop", 9.0), row("b", "hop", 8.0)]
        self.assertEqual(release.regression_diff(baseline, fresh), ["b"])

    def test_case_missing_from_the_new_run_is_a_difference(self):
        baseline = [{"sample_id": "a", "status": "needs_vision"}]
        self.assertEqual(release.regression_diff(baseline, []), ["a"])


class ExportTest(unittest.TestCase):
    def test_zip_holds_the_manifest_and_every_listed_file(self):
        with tempfile.TemporaryDirectory() as folder:
            root, files = tree(folder)
            manifest = release.refresh({"version": "0.1.0"}, root, files, {}, "abc", NOW)
            out = release.export(manifest, root, Path(folder) / "dist")
            with zipfile.ZipFile(out) as archive:
                names = set(archive.namelist())
                top = "design-color-agent-v0.1.0/"
                self.assertEqual(json.loads(archive.read(top + "release.json"))["version"], "0.1.0")
        self.assertEqual(out.name, "design-color-agent-v0.1.0.zip")
        self.assertEqual(names, {top + "release.json", top + "configs/rules.json", top + "run.py"})


RULES = {"version": "v4.1", "reject_exposed": 0.5, "reject_delta": 12,
         "reject_small": {"printed_max": 0.03, "exposed_delta": "30", "exposed_min": 0.9},
         "accept_submerged": {"10": 0.05, "20": 0.2, "30": 0.4},
         "accept_enclosed": {"exposed_max": {"20": 0.01, "30": 0.05}, "submerged_max": {"10": 0.15, "20": 0.4}},
         "solid_background_bbox": 0.95}
EVALUATION = {"dataset_version": "trace-v0.2", "cases": 100, "passed": True, "average": 9.2, "khong_hop_cases": 40, "security_passed": True,
              "matched": "81/100",
              "decided_by_code": 56, "decided_by_gpt": 44, "heavy_errors": 1, "known_errors": ["Ca 021"]}
VERSIONS = {"rule_version": "v4.1", "prompt_version": "p4"}


STANDARD_ROWS = [
    {"brand": "Gildan", "style_code": "G18500", "product_type": "HOODIE", "color_code": "BLACK_GD", "color_name": "BLACK", "hex": "#25282a"},
    {"brand": "Gildan", "style_code": "G18500", "product_type": "HOODIE", "color_code": "SAND_GD", "color_name": "SAND", "hex": "#cabfad"},
    {"brand": "Gildan", "style_code": "G5000L", "product_type": "WOMEN'S TSHIRT", "color_code": "BLACK_GD", "color_name": "BLACK",
     "hex": "#25282a"},
    {"brand": "Comfort Color", "style_code": "C1717", "product_type": "TSHIRT", "color_code": "BLACK_CC",
     "color_name": "BLACK", "hex": "#2d2926"},
]


def docs(rules=RULES):
    from agents.color_classifier import contract

    return agent_references.render_all(rules, contract, 20, "p4", STANDARD_ROWS, EVALUATION, VERSIONS)


class ReferenceDocsTest(unittest.TestCase):
    def test_rule_thresholds_come_from_the_rules_file(self):
        text = docs()["luat.md"]
        self.assertIn("ΔE < 12", text)
        self.assertIn("ΔE < 10 ≤ 5%, ΔE < 20 ≤ 20%, ΔE < 30 ≤ 40%", text)
        self.assertIn("ΔE < 10 ≤ 15%", docs()["luat.md"])
        changed = {**RULES, "reject_exposed": 0.6}
        self.assertIn("≥ 60% phần in", docs(changed)["luat.md"])

    def test_v4_2_rules_describe_the_lightness_and_touching_lines(self):
        import json
        rules = json.loads((ROOT / "configs/rules-v4.2.json").read_text(encoding="utf-8"))
        text = docs(rules)["luat.md"]
        self.assertIn("# Luật quyết định v4.2", text)
        self.assertIn("| 1c |", text)
        self.assertIn("\\|ΔL*\\| < 15", text)
        rows = [line for line in text.splitlines() if line.startswith("| 1c |")]
        self.assertEqual(rows[0].replace("\\|", "").count("|"), 5)  # đúng 4 ô
        self.assertIn("chạm nền áo từ 15% đường biên", text)
        self.assertIn("ΔE < 10 ≤ 5%, ΔE < 20 ≤ 20%, ΔE < 30 ≤ 25%", text)

    def test_verification_doc_says_whether_the_release_passed(self):
        failed = {**EVALUATION, "cases": 107, "passed": False, "average": 8.4}
        text = agent_references.kiem_chung(failed, VERSIONS)
        self.assertIn("107 cặp", text)
        self.assertIn("Chưa đạt mốc nghiệm thu", text)
        self.assertNotIn("Chưa đạt", agent_references.kiem_chung(EVALUATION, VERSIONS))

    def test_verification_doc_for_a_blind_test_without_a_judge_score(self):
        blind = {key: value for key, value in EVALUATION.items() if key != "average"} | {
            "passed": False, "method": "Hai người chấm mù, người thứ ba phân xử cặp lệch.", "kappa": 0.32,
            "caught": "30/34", "hop_downgraded": "26/82"}
        text = agent_references.kiem_chung(blind, VERSIONS)
        self.assertIn("Hai người chấm mù", text)
        self.assertIn("| Kappa hai người chấm | 0.32 |", text)
        self.assertIn("| Hạ nhầm màu Hợp | 26/82 |", text)
        self.assertNotIn("6 trục", text)

    def test_hex_table_copies_every_style_and_colour_of_the_standard(self):
        text = docs()["bang-mau-hex.md"]
        self.assertIn("## G18500 — HOODIE (2 màu)", text)
        self.assertIn("# Gildan\n", text)
        self.assertIn("# Comfort Color\n", text)
        self.assertIn("## C1717 — TSHIRT (1 màu)", text)
        self.assertIn("| SAND | `#cabfad` |", text)
        self.assertIn("## G5000L — WOMEN'S TSHIRT (1 màu)", text)
        self.assertEqual(text.count("| BLACK | `#25282a` |"), 2)

    def test_contract_lists_every_reason_code_and_score_band(self):
        from agents.color_classifier import contract

        text = docs()["dau-vao-dau-ra.md"]
        self.assertTrue(all(f"`{code}`" in text for code in contract.REASON_CODES))
        self.assertIn("| `hop` | Hợp | 7–10 |", text)

    def test_docs_have_no_provisional_wording(self):
        for name, text in docs().items():
            for word in ("tạm", "chưa duyệt", "chưa chốt", "CẦN CHỐT"):
                self.assertNotIn(word, text, f"{name}: {word}")

    def test_file_names_match_the_release_list(self):
        self.assertEqual(set(docs()), set(release.REFERENCE_FILES))


class ReferenceFilesTest(unittest.TestCase):
    def test_stale_extra_and_missing_files_are_reported_and_write_fixes_them(self):
        with tempfile.TemporaryDirectory() as folder:
            refs = Path(folder) / "references"
            refs.mkdir()
            (refs / "cu.md").write_text("bản cũ", encoding="utf-8")
            (refs / "a.md").write_text("lệch", encoding="utf-8")
            wanted = {"a.md": "A", "b.md": "B"}
            self.assertEqual(len(release.check_references(refs, wanted)), 3)
            release.write_references(refs, wanted)
            self.assertEqual(release.check_references(refs, wanted), [])
            self.assertEqual(sorted(p.name for p in refs.iterdir()), ["a.md", "b.md"])


class CoverageTest(unittest.TestCase):
    def test_every_reference_doc_is_part_of_the_release(self):
        listed = {path for path, _ in release.FILES}
        wanted = {f"agents/color_classifier/references/{name}" for name in release.REFERENCE_FILES}
        self.assertEqual(sorted(wanted - listed), [])

    def test_release_lists_every_repo_module_the_api_and_cli_load(self):
        code = ("import os, sys, json; import app.api.main, tools.measure_design; root = os.getcwd(); "
                "print(json.dumps(sorted({os.path.relpath(m.__file__, root) for m in list(sys.modules.values()) "
                "if getattr(m, '__file__', None) and m.__file__.startswith(root) and '.venv' not in m.__file__})))")
        env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
        loaded = json.loads(subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env, capture_output=True,
                                           text=True, check=True).stdout)
        listed = {path for path, _ in release.FILES}
        self.assertEqual(sorted(set(loaded) - listed), [])

    def test_every_listed_file_exists(self):
        self.assertEqual([path for path, _ in release.FILES if not (ROOT / path).is_file()], [])


if __name__ == "__main__":
    unittest.main()
