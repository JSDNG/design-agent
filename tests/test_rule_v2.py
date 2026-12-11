"""Test luật v2 ba vùng: phân vùng, cách suy mốc, chọn mẫu và kiểm chéo theo design."""

import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from training.backtracking import rule_v2  # noqa: E402


def measure(submerged, exposed):
    return {"submerged": submerged, "exposed": exposed}


def case(label, submerged, exposed, design="d"):
    return {"label": label, "design": design, "per_hex": [measure(submerged, exposed)]}


def row(case_id, url, style="Hoodie", color="BLACK", best="yes", back=""):
    return {"case_id": case_id, "design_front": url, "design_back": back, "product_style": style,
            "color_name": color, "in_best_seller": best}


class ZoneTest(unittest.TestCase):
    def test_three_zones(self):
        self.assertEqual(rule_v2.zone([measure(0.05, 0.0)]), rule_v2.ACCEPT)
        self.assertEqual(rule_v2.zone([measure(0.9, 0.8)]), rule_v2.REJECT)
        self.assertEqual(rule_v2.zone([measure(0.5, 0.1)]), rule_v2.ASK)

    def test_boundaries_are_inclusive(self):
        self.assertEqual(rule_v2.zone([measure(rule_v2.ACCEPT_SUBMERGED, 0.0)]), rule_v2.ACCEPT)
        self.assertEqual(rule_v2.zone([measure(1.0, rule_v2.REJECT_EXPOSED)]), rule_v2.REJECT)

    def test_hex_codes_that_disagree_go_to_gpt(self):
        self.assertEqual(rule_v2.zone([measure(0.05, 0.0), measure(0.6, 0.0)]), rule_v2.ASK)
        self.assertEqual(rule_v2.zone([measure(0.9, 0.9), measure(0.9, 0.1)]), rule_v2.ASK)


class CutsTest(unittest.TestCase):
    def test_cuts_keep_a_margin_from_both_labels(self):
        cases = [case("hop", 0.1, 0.03), case("hop", 0.7, 0.0), case("khong_hop", 0.58, 0.1),
                 case("khong_hop", 1.0, 1.0)]
        self.assertEqual(rule_v2.pick_cuts(cases), (0.2, 0.4))

    def test_cross_validation_never_trains_on_a_held_out_design(self):
        cases = [case("hop", 0.05, 0.0, design=f"g{n}") for n in range(30)]
        cases += [case("khong_hop", 0.9, 0.9, design=f"b{n}") for n in range(10)]
        totals, _ = rule_v2.cross_validate(cases, seeds=2)
        self.assertEqual(totals["khong_hop", rule_v2.ACCEPT], 0)
        self.assertEqual(sum(totals.values()), 2 * len(cases))

    def test_same_design_always_lands_in_one_fold(self):
        self.assertEqual(rule_v2.fold_of("abc", 3), rule_v2.fold_of("abc", 3))
        self.assertIn(rule_v2.fold_of("abc", 3), range(rule_v2.FOLDS))


REFERENCES = {"BLACK": ["#000000"], "WHITE": ["#ffffff"]}


def hexes(style, color):
    return REFERENCES.get(color, [])


class SampleTest(unittest.TestCase):
    def test_one_row_per_design_and_only_usable_rows(self):
        base = "https://zipimgs.com/"
        rows = [row("r1", base + "a"), row("r2", base + "a", color="WHITE"), row("r3", base + "b", best="no"),
                row("r4", base + "c", back=base + "x"), row("r5", base + "d", color="PINK"),
                row("r6", base + "held"), row("r7", "https://example.com/e"), row("r8", base + "f", style="Youth")]
        picked = rule_v2.sample_sold(rows, hexes, {base + "held"})
        self.assertEqual(sorted(r["design_front"] for r in picked), [base + "a", base + "f"])

    def test_target_is_split_across_garment_types(self):
        base = "https://zipimgs.com/"
        rows = [row(f"h{n}", f"{base}h{n}") for n in range(10)] + [row(f"y{n}", f"{base}y{n}", style="Youth") for n in range(10)]
        picked = rule_v2.sample_sold(rows, hexes, set(), target=6)
        self.assertEqual(sorted(r["product_style"] for r in picked), ["Hoodie"] * 3 + ["Youth"] * 3)


if __name__ == "__main__":
    unittest.main()
