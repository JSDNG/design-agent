"""Test lệnh hiệu chỉnh AI chấm câu lý do (training/backtracking/reason_judge.py), review 12/12 bước 3."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from training.backtracking import reason_judge  # noqa: E402


def answer(case_id, label, reasons=("Chữ đen chìm trên áo đen",), status="completed"):
    return {"case_id": case_id, "status": status, "label": label, "reasons": list(reasons),
            "color_id": "BLACK", "product_style": "G18000"}


class SelectTest(unittest.TestCase):
    def test_half_matching_half_not_only_answers_with_reasons(self):
        answers = ([answer(f"m{n}", "khong_hop") for n in range(5)] + [answer(f"x{n}", "can_nhac") for n in range(5)]
                   + [answer("h", "hop", reasons=()), answer("e", None, reasons=(), status="error")])
        labels = {**{f"m{n}": "khong_hop" for n in range(5)}, **{f"x{n}": "hop" for n in range(5)}, "h": "hop",
                  "e": "hop"}
        picked = reason_judge.select(answers, labels, total=6)
        self.assertEqual(len(picked), 6)
        self.assertEqual(sum(p["case_id"].startswith("m") for p in picked), 3)
        self.assertNotIn("h", [p["case_id"] for p in picked])

    def test_selection_is_stable(self):
        answers = [answer(f"m{n}", "khong_hop") for n in range(8)]
        labels = {f"m{n}": "khong_hop" for n in range(8)}
        self.assertEqual(reason_judge.select(answers, labels, total=4), reason_judge.select(answers[::-1], labels, total=4))


class PromptTest(unittest.TestCase):
    def test_prompt_is_the_block_of_the_rules_file_with_the_case_filled_in(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "p.md")
            path.write_text("# x\n\n## Lời dặn\n\n```text\nÁo {color_id}. Nhãn {label_name}. Lý do:\n{reasons}\n```\n",
                            encoding="utf-8")
            prompt = reason_judge.build_prompt(answer("a", "khong_hop", ("Một", "Hai")), path)
        self.assertEqual(prompt, "Áo BLACK. Nhãn Không hợp. Lý do:\n- Một\n- Hai\n")

    def test_missing_rules_file_stops_before_any_call(self):
        with self.assertRaises(SystemExit) as stopped:
            reason_judge.build_prompt(answer("a", "khong_hop"), Path("/khong/co.md"))
        self.assertIn("giao-viec-cham-ly-do.md", str(stopped.exception))


class AgreementTest(unittest.TestCase):
    def test_counts_agreement_on_cases_both_judged_against_the_target(self):
        human = {"a": "dung", "b": "sai", "c": "dung", "d": "dung"}
        ai = {"a": "dung", "b": "dung", "c": "dung"}
        report = reason_judge.agreement(human, ai)
        self.assertEqual((report["shared"], report["same"]), (3, 2))
        self.assertEqual(report["disagree"], ["b"])
        self.assertFalse(report["trusted"])  # 67% và chưa đủ 30 ca

    def test_trusted_needs_both_the_rate_and_enough_cases(self):
        human = {f"c{n}": "dung" for n in range(30)}
        ai = dict(human, c0="sai", c1="sai", c2="sai", c3="sai")  # 26/30 = 86,7%
        self.assertTrue(reason_judge.agreement(human, ai)["trusted"])
        ai["c4"] = "sai"  # 25/30 = 83,3%
        self.assertFalse(reason_judge.agreement(human, ai)["trusted"])


if __name__ == "__main__":
    unittest.main()
