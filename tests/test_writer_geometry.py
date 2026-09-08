"""Writer positioning regression tests; no UNO installation or UI required."""
import importlib.util
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "writer_geometry_under_test",
    ROOT / "mini_toolbar_extension/pythonpath/MiniToolbarGeometry.py")
geometry = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(geometry)


def view_data(cursor_x=3000, cursor_y=4500, zoom=100,
              left=0, top=0, right=15000, bottom=9000):
    return ";".join(map(str, (
        cursor_x, cursor_y, zoom, left, top, right, bottom, 0, 0)))


class WriterViewGeometryTests(unittest.TestCase):
    def test_cursor_is_mapped_to_editing_surface(self):
        self.assertEqual(
            geometry.writer_view_anchor(view_data(), (100, 200, 1000, 600)),
            (300, 500, 1, 20))

    def test_horizontal_and_vertical_scroll_are_subtracted(self):
        before = geometry.writer_view_anchor(view_data(), (100, 200, 1000, 600))
        scrolled = view_data(cursor_x=9000, cursor_y=22500,
                             left=6000, top=18000, right=21000, bottom=27000)
        self.assertEqual(
            geometry.writer_view_anchor(scrolled, (100, 200, 1000, 600)), before)

    def test_zoom_changes_viewport_without_a_second_zoom_multiplier(self):
        enlarged = view_data(cursor_x=3000, cursor_y=3000, zoom=200,
                             right=7500, bottom=4500)
        self.assertEqual(
            geometry.writer_view_anchor(enlarged, (100, 200, 1000, 600), 40),
            (500, 600, 1, 40))
        # The ratio is authoritative even if the zoom field differs.
        self.assertEqual(
            geometry.writer_view_anchor(enlarged.replace(";200;", ";100;"),
                                        (100, 200, 1000, 600), 40),
            (500, 600, 1, 40))

    def test_display_dpi_is_taken_from_real_editing_pixels(self):
        self.assertEqual(
            geometry.writer_view_anchor(view_data(), (100, 200, 1500, 900), 30),
            (400, 650, 1, 30))

    def test_monitor_can_have_negative_x_and_y(self):
        self.assertEqual(
            geometry.writer_view_anchor(view_data(), (-1920, -1080, 1000, 600)),
            (-1720, -780, 1, 20))

    def test_zero_cursor_is_valid_at_viewport_origin(self):
        self.assertEqual(
            geometry.writer_view_anchor(view_data(0, 0), (100, 200, 1000, 600)),
            (100, 200, 1, 20))

    def test_cursor_outside_viewport_is_rejected(self):
        for x, y in ((-1, 4500), (3000, -1), (15000, 4500), (3000, 9000)):
            with self.subTest(x=x, y=y):
                self.assertIsNone(geometry.writer_view_anchor(
                    view_data(x, y), (100, 200, 1000, 600)))

    def test_malformed_view_data_is_rejected(self):
        for invalid in (None, 12, [], "", "1;2;3", view_data() + ";0",
                        "bad;4500;100;0;0;15000;9000;0;0"):
            with self.subTest(invalid=invalid):
                self.assertIsNone(geometry.writer_view_anchor(invalid, (0, 0, 1000, 600)))

    def test_nonfinite_values_in_every_field_are_rejected(self):
        for index in range(9):
            for invalid in ("nan", "inf", "-inf"):
                fields = view_data().split(";")
                fields[index] = invalid
                with self.subTest(index=index, invalid=invalid):
                    self.assertIsNone(geometry.writer_view_anchor(
                        ";".join(fields), (0, 0, 1000, 600)))

    def test_invalid_viewport_and_zoom_are_rejected(self):
        for invalid in (view_data(right=0), view_data(right=-1), view_data(bottom=0),
                        view_data(bottom=-1), view_data(zoom=0), view_data(zoom=-100)):
            with self.subTest(invalid=invalid):
                self.assertIsNone(geometry.writer_view_anchor(invalid, (0, 0, 1000, 600)))

    def test_invalid_editing_rect_and_line_height_are_rejected(self):
        for rect in (None, (), (0, 0, 1000), (0, 0, 0, 600), (0, 0, 1000, -1),
                     (float("nan"), 0, 1000, 600), (0, 0, float("inf"), 600)):
            with self.subTest(rect=rect):
                self.assertIsNone(geometry.writer_view_anchor(view_data(), rect))
        for height in (None, "invalid", 0, -1, float("nan"), float("inf")):
            with self.subTest(height=height):
                self.assertIsNone(geometry.writer_view_anchor(
                    view_data(), (0, 0, 1000, 600), height))


class SelectionPlacementTests(unittest.TestCase):
    def test_above_is_preferred_even_when_below_fits(self):
        self.assertEqual(
            geometry.clamp_position((250, 526), (0, 0, 1000, 1000), 528, 34,
                                    anchor=(500, 500, 60, 20)),
            (250, 460))

    def test_top_edge_flips_below_selection(self):
        self.assertEqual(
            geometry.clamp_position((250, -20), (0, 0, 1000, 1000), 528, 34,
                                    anchor=(500, 20, 60, 20)),
            (250, 46))

    def test_manual_drag_keeps_y_and_only_clamps_edges(self):
        self.assertEqual(
            geometry.clamp_position((250, 500), (0, 0, 1000, 1000), 528, 34),
            (250, 500))
        self.assertEqual(
            geometry.clamp_position((250, 999), (0, 0, 1000, 1000), 528, 34),
            (250, 962))

    def test_small_window_still_contains_position(self):
        self.assertEqual(
            geometry.clamp_position((0, 0), (-100, -100, 100, 30), 528, 34,
                                    anchor=(-90, -90, 20, 10)),
            (-96, -96))


if __name__ == "__main__":
    unittest.main()
