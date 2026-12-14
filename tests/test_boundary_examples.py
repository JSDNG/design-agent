"""Test trang ảnh mẫu ranh giới cho anh Tân chốt (training/backtracking/boundary_examples.py)."""

import sys
import unittest
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from training.backtracking import boundary_examples  # noqa: E402


def measured(case_id, kind_inputs, label="hop", design=None, color="WHITE", delta=1.0):
    light, shirt_l, colourful, close = kind_inputs
    return {"case_id": case_id, "design": design or case_id, "label": label, "color_name": color,
            "light_close": light, "shirt_lightness": shirt_l, "colourful": colourful, "de_close": close,
            "mockup_delta": delta}


class KindTest(unittest.TestCase):
    def test_pale_print_on_a_light_shirt(self):
        self.assertEqual(boundary_examples.kind_of(measured("a", (0.6, 85, 0.1, 0.3))), "nhat_tren_sang")

    def test_colourful_print_on_a_coloured_or_dark_shirt(self):
        self.assertEqual(boundary_examples.kind_of(measured("b", (0.2, 45, 0.5, 0.3))), "hoa_tiet_tren_mau")

    def test_clear_cases_are_not_examples(self):
        self.assertIsNone(boundary_examples.kind_of(measured("c", (0.05, 85, 0.1, 0.02))))
        self.assertIsNone(boundary_examples.kind_of(measured("d", (0.2, 45, 0.5, 0.02))))


class ColourfulTest(unittest.TestCase):
    def test_share_of_saturated_printed_pixels(self):
        rgba = np.zeros((1, 4, 4), dtype=np.uint8)
        rgba[0, 0] = (220, 30, 30, 255)    # đỏ tươi
        rgba[0, 1] = (200, 200, 200, 255)  # xám
        rgba[0, 2] = (30, 160, 40, 255)    # xanh lá
        rgba[0, 3] = (255, 0, 0, 0)        # trong suốt, không tính
        self.assertAlmostEqual(boundary_examples.colourful_share(rgba), 2 / 3, places=3)


class PickTest(unittest.TestCase):
    def test_per_kind_mixes_human_labels_one_design_each(self):
        rows = [measured(f"a{n}", (0.6, 85, 0.1, 0.3), label=label, design=f"d{n}", color=f"C{n % 3}")
                for n, label in enumerate(["hop", "hop", "hop", "khong_hop", "khong_hop", "can_nhac", "hop"])]
        rows.append(measured("dup", (0.6, 85, 0.1, 0.3), label="khong_hop", design="d0"))
        picked = boundary_examples.pick(rows, per_kind=5)["nhat_tren_sang"]
        self.assertEqual(len(picked), 5)
        self.assertEqual(len({p["design"] for p in picked}), 5)
        labels = [p["label"] for p in picked]
        self.assertGreaterEqual(labels.count("khong_hop"), 2)
        self.assertGreaterEqual(labels.count("hop"), 2)

    def test_far_mockup_colour_is_left_out(self):
        rows = [measured("far", (0.6, 85, 0.1, 0.3), delta=12.0)]
        self.assertEqual(boundary_examples.pick(rows, per_kind=5)["nhat_tren_sang"], [])


if __name__ == "__main__":
    unittest.main()
