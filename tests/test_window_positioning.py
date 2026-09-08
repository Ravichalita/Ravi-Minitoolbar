"""Regression coverage for real VCL wrapper and owned-dialog behavior."""
import unittest
from types import SimpleNamespace as NS
from unittest.mock import Mock

from test_toolbar import toolbar
from com.sun.star.awt import Point


def window(rect, children=()):
    win = Mock()
    win.getPosSize.return_value = NS(X=rect[0], Y=rect[1], Width=rect[2], Height=rect[3])
    win.getWindows.return_value = children
    win.isVisible.return_value = True
    return win


class WindowPositionTests(unittest.TestCase):
    def test_distinct_vcl_wrappers_resolve_editor_without_sidebar_or_rulers(self):
        editor = window((0, 26, 1359, 601))
        content = window((0, 0, 1376, 627), (
            editor, window((1359, 0, 17, 627)), window((0, 0, 1359, 26))))
        component = window((0, 78, 1424, 627), (content, window((1376, 0, 48, 627))))
        # Same underlying VCL rectangle, but a different UNO wrapper.
        component_peer = window((0, 78, 1424, 627))
        root = window((112, 135, 1424, 750), (component_peer, window((0, 0, 1424, 78))))
        root.getInfo.return_value = NS(LeftInset=0, TopInset=23)
        frame, bar = Mock(), toolbar()
        frame.getContainerWindow.return_value = root
        frame.getComponentWindow.return_value = component
        bar._origin_hwnd = Mock(return_value=Point(112, 135))
        self.assertEqual(bar._frame_ui_rect(frame), (112, 262, 1359, 601))

    def test_native_owner_offset_is_subtracted_only_once(self):
        bar = toolbar()
        dialog = window((300, 200, 480, 32))
        bar._dialog_owner_origin = Mock(return_value=None)
        bar._screen_rect = Mock(return_value=(412, 335, 480, 32))
        bar._position_dialog(dialog, Point(650, 500), 480, 32)
        dialog.setPosSize.assert_called_once_with(538, 365, 480, 32, 15)

    def test_moved_owner_does_not_reuse_stale_popup_offset(self):
        bar = toolbar()
        dialog = window((300, 200, 480, 32))
        bar._screen_rect = Mock(return_value=(300, 223, 480, 32))
        bar._dialog_owner_origin = Mock(return_value=Point(138, 161))
        bar._position_dialog(dialog, Point(482, 392), 480, 32)
        dialog.setPosSize.assert_called_once_with(344, 231, 480, 32, 15)

    def test_writer_view_cursor_tracks_selection_without_accessibility_or_mouse(self):
        bar, ctrl = toolbar(), Mock()
        bar._frame_ui_rect = Mock(return_value=(112, 262, 1359, 601))
        bar._line_h = Mock(return_value=16)
        ctrl.getViewData.return_value = '6225;1418;100;0;0;20370;9000;0;0'
        first = bar._target_view_cursor(ctrl)
        self.assertEqual(bar._selection_anchor_rect, (527, 357, 1, 16))
        ctrl.getViewData.return_value = '9000;4700;100;0;0;20370;9000;0;0'
        second = bar._target_view_cursor(ctrl)
        self.assertGreater(second.X, first.X)
        self.assertGreater(second.Y, first.Y)
        self.assertLess(second.Y, bar._selection_anchor_rect[1])

    def test_missing_anchor_hides_instead_of_showing_fixed_corner(self):
        bar, ctrl = toolbar(), Mock()
        bar.dialog = Mock()
        bar._ensure_dialog = bar._refresh_toolbar_state = Mock()
        bar._frame_ui_rect = Mock(return_value=None)
        bar._target_a11y = bar._target_view_cursor = bar._target_mouse = Mock(return_value=None)
        bar._hide = Mock()
        bar._show_toolbar(ctrl)
        bar._hide.assert_called_once()
        bar.dialog.setPosSize.assert_not_called()
        self.assertIsNone(bar._placement_bounds)


if __name__ == '__main__':
    unittest.main()
