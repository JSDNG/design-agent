"""Test lọc file raw thành CSV ca Hợp, không tải file."""

import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "training/datasets")]

from training.datasets import build_case_list  # noqa: E402

SCOPE = {("Hoodie", "BLACK"), ("Hoodie", "DARK CHOCOLATE")}


def row(qty, color="black", supplier="BLACK", front="https://x.test/a.png"):
    return {"shirt_type": "Hoodie", "color_norm": color, "design_front": front, "design_back": "NULL",
            "qty_ff": str(qty), "supplier_color_names": supplier, "sample_mockup": "NULL"}


def build(rows, sleeves=(), reviewed=()):
    refs = {"BLACK": ["#000000", "#111111"], "DARK CHOCOLATE": ["#382f2d"]}
    return build_case_list.build(rows, str.upper, SCOPE, refs, {"BLACK": "dark", "DARK CHOCOLATE": "dark"},
                                 set(sleeves), set(reviewed))


class CaseListTest(unittest.TestCase):
    def test_keeps_every_raw_row_with_enough_orders(self):
        cases = build([row(3), row(2), row(5, color="white")])
        self.assertEqual([(c["case_id"], c["order_count"], c["in_best_seller"]) for c in cases],
                         [("r00001", 3, "yes"), ("r00003", 5, "no")])

    def test_fills_attributes_by_the_agreed_rules(self):
        (case,) = build([row(3, color="dark chocolate", supplier="Dark Chocolate")])
        self.assertEqual((case["team"], case["color_tone"], case["label"]), ("dragon", "dark", "hop"))
        self.assertEqual((case["design_back"], case["print_method"], case["mockup_check"]), ("", "DTG", "not_reviewed"))

    def test_color_follows_supplier_name_then_falls_back(self):
        (first, second) = build([row(3, color="x", supplier="Black,BLACK(comfort)"), row(3, supplier="UNKNOWN")])
        self.assertEqual((first["color_name"], second["color_name"]), ("BLACK", "BLACK"))

    def test_mockup_results_survive_a_rebuild(self):
        key = build_case_list.design_key("https://x.test/a.png")
        old = build([row(3)], sleeves=[key], reviewed=[key])
        self.assertEqual(build_case_list.mockup_results(old), ({key}, {key}))
        self.assertEqual(build_case_list.mockup_results(build([row(3)])), (set(), set()))

    def test_sleeve_mockup_means_dtf(self):
        key = build_case_list.design_key("https://x.test/a.png")
        (case,) = build([row(3)], sleeves=[key])
        self.assertEqual((case["print_method"], case["mockup_check"], case["color_hex"]), ("DTF", "sleeve", "#000000;#111111"))

    def test_reviewed_without_sleeve_is_dtg(self):
        key = build_case_list.design_key("https://x.test/a.png")
        (case,) = build([row(3)], reviewed=[key])
        self.assertEqual((case["print_method"], case["mockup_check"]), ("DTG", "no_sleeve_seen"))


if __name__ == "__main__":
    unittest.main()
