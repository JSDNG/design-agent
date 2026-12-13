"""Test số đo mảng chìm lộ ra nền áo."""

import sys
import unittest
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.contrast_analysis import exposed  # noqa: E402

WHITE, BLACK, GREEN, CLEAR = (255, 255, 255, 255), (0, 0, 0, 255), (0, 128, 0, 255), (0, 0, 0, 0)


def canvas(rows):
    return np.array(rows, dtype=np.uint8)


class ExposedShareTest(unittest.TestCase):
    def test_free_standing_element_in_shirt_colour_is_exposed(self):
        rgba = canvas([[CLEAR] * 7,
                       [CLEAR, WHITE, WHITE, CLEAR, GREEN, GREEN, CLEAR],
                       [CLEAR] * 7])
        self.assertEqual(exposed.exposed_share(rgba, "#ffffff", 10), 0.5)
        self.assertEqual(exposed.exposed_share(rgba, "#000000", 10), 0.0)

    def test_fill_enclosed_by_an_outline_keeps_its_shape(self):
        rgba = canvas([[BLACK] * 5,
                       [BLACK, WHITE, WHITE, WHITE, BLACK],
                       [BLACK] * 5])
        self.assertEqual(exposed.exposed_share(rgba, "#ffffff", 10), 0.0)

    def test_open_border_decides_how_much_contact_with_the_shirt_counts(self):
        # Mảng trắng 4 điểm, biên 10 cạnh. Mảng trên nét đen: 6 cạnh giáp nền áo, 4 giáp nét đen → lộ (≥ nửa).
        rgba = canvas([[CLEAR] * 6,
                       [CLEAR, WHITE, WHITE, WHITE, WHITE, CLEAR],
                       [CLEAR, BLACK, BLACK, BLACK, BLACK, CLEAR],
                       [CLEAR] * 6])
        self.assertEqual(exposed.exposed_share(rgba, "#ffffff", 10), 0.5)
        # Mảng gần như nằm trong nét đen: 2/10 cạnh giáp nền áo. Không lộ theo mặc định; ngưỡng 0,15 (mảng
        # "chạm áo" của luật v4.2) thì tính.
        mostly_inside = canvas([[BLACK] * 4 + [CLEAR] * 2,
                                [BLACK, WHITE, WHITE, WHITE, WHITE, CLEAR],
                                [BLACK] * 6])
        self.assertEqual(exposed.exposed_share(mostly_inside, "#ffffff", 10), 0.0)
        self.assertEqual(exposed.exposed_share(mostly_inside, "#ffffff", 10, open_border=0.15), round(4 / 15, 4))
        self.assertEqual(exposed.exposed_share(mostly_inside, "#ffffff", 10, open_border=0.25), 0.0)

    def test_open_border_out_of_range_is_rejected(self):
        with self.assertRaises(ValueError):
            exposed.exposed_share(canvas([[WHITE]]), "#ffffff", 10, open_border=0)

    def test_threshold_decides_what_counts_as_lost(self):
        cream = (250, 240, 225, 255)
        rgba = canvas([[CLEAR, cream, CLEAR]])
        self.assertEqual(exposed.exposed_share(rgba, "#ffffff", 3), 0.0)
        self.assertEqual(exposed.exposed_share(rgba, "#ffffff", 20), 1.0)

    def test_semi_transparent_pixel_is_blended_onto_the_shirt(self):
        rgba = canvas([[CLEAR, (0, 0, 0, 20), CLEAR]])
        self.assertEqual(exposed.exposed_share(rgba, "#ffffff", 10), 1.0)

    def test_submerged_share_counts_every_close_pixel_even_when_enclosed(self):
        rgba = canvas([[BLACK] * 5,
                       [BLACK, WHITE, WHITE, WHITE, BLACK],
                       [BLACK] * 5])
        self.assertEqual(exposed.submerged_share(rgba, "#ffffff", 10), 0.2)
        self.assertEqual(exposed.submerged_share(rgba, "#808080", 10), 0.0)

    def test_lightness_ignores_hue_difference(self):
        # Be (#c3b383, L* ≈ 73) trên hồng nhạt (#e4c6d4, L* ≈ 83): khác màu nhiều (ΔE ≈ 29) nhưng gần cùng độ sáng.
        beige = (0xc3, 0xb3, 0x83, 255)
        rgba = canvas([[CLEAR, beige, CLEAR]])
        self.assertEqual(exposed.submerged_share(rgba, "#e4c6d4", 20), 0.0)
        self.assertEqual(exposed.submerged_share(rgba, "#e4c6d4", 15, measure="lightness"), 1.0)
        self.assertEqual(exposed.exposed_share(rgba, "#e4c6d4", 15, measure="lightness"), 1.0)

    def test_lightness_map_is_the_absolute_lightness_gap(self):
        rgba = canvas([[WHITE, BLACK]])
        gap = exposed.lightness_map(rgba, "#ffffff")
        self.assertAlmostEqual(float(gap[0, 0]), 0.0, places=3)
        self.assertAlmostEqual(float(gap[0, 1]), 100.0, places=1)

    def test_unknown_measure_is_rejected(self):
        with self.assertRaises(ValueError):
            exposed.submerged_share(canvas([[WHITE]]), "#ffffff", 10, measure="hue")

    def test_empty_design_is_rejected(self):
        with self.assertRaises(ValueError):
            exposed.exposed_share(canvas([[CLEAR]]), "#ffffff", 10)

    def test_precomputed_distance_gives_the_same_share(self):
        # Đo nhiều mốc trên cùng màu áo: truyền bản đồ khoảng cách đã tính phải ra đúng số như tự tính.
        rgba = canvas([[CLEAR] * 7,
                       [CLEAR, WHITE, (250, 250, 250, 128), CLEAR, GREEN, BLACK, CLEAR],
                       [CLEAR, BLACK, BLACK, BLACK, BLACK, BLACK, CLEAR]])
        for measure in exposed.MEASURES:
            distance = exposed.distance_map(rgba, "#f0f0f0", measure)
            for threshold in (5, 20, 40):
                self.assertEqual(exposed.exposed_share(rgba, "#f0f0f0", threshold, measure, distance=distance),
                                 exposed.exposed_share(rgba, "#f0f0f0", threshold, measure))
                self.assertEqual(exposed.submerged_share(rgba, "#f0f0f0", threshold, measure, distance=distance),
                                 exposed.submerged_share(rgba, "#f0f0f0", threshold, measure))
                self.assertEqual(
                    exposed.exposed_share(rgba, "#f0f0f0", threshold, measure, open_border=0.15, distance=distance),
                    exposed.exposed_share(rgba, "#f0f0f0", threshold, measure, open_border=0.15))


if __name__ == "__main__":
    unittest.main()
