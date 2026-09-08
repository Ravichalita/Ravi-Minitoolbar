"""Run with LibreOffice's Python to validate real UNO interfaces and enums."""
import sys
import time
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'mini_toolbar_extension/pythonpath'))
import MiniToolbarService as service
from MiniToolbarGeometry import clamp_position, selection_anchor
from com.sun.star.awt import Point
from com.sun.star.awt.FontSlant import ITALIC
from com.sun.star.beans.PropertyState import AMBIGUOUS_VALUE, DIRECT_VALUE


def toolbar():
    with patch.object(service, 'set_paths'), patch.object(service.MiniToolbarExtension, '_load_cfg',
            return_value={'enabled': True, 'theme': 'dark', 'language': 'pt'}):
        return service.MiniToolbarExtension(Mock())


class GeometryTests(unittest.TestCase):
    def test_negative_monitor_and_bottom_flip(self):
        self.assertEqual(clamp_position((-2200, 970), (-1920, 0, 1920, 1000), 528, 34,
                                       anchor=(-1900, 944, 60, 20)), (-1916, 904))

    def test_drag_does_not_flip(self):
        self.assertEqual(clamp_position((100, 999), (0, 0, 1000, 1000), 528, 34), (100, 962))

    def test_rtl_same_line_and_reverse_multiline(self):
        self.assertEqual(selection_anchor((300, 100, 20, 20), (100, 101, 10, 19)), (100, 100, 220, 20))
        self.assertEqual(selection_anchor((300, 100, 20, 20), (100, 200, 10, 19), False), (300, 100, 20, 20))

    def test_real_pixel_bounds_no_second_zoom(self):
        bar = toolbar()
        bar._frame_ui_rect = lambda *args: (-1920, 0, 1920, 1000)
        bar._half_w = lambda: 264
        node = Mock()
        node.getSelectionStart.return_value, node.getSelectionEnd.return_value = 0, 3
        node.getCharacterCount.return_value = 3
        node.getCaretPosition.return_value = 3
        node.getLocationOnScreen.return_value = Point(-1800, 300)
        node.getCharacterBounds.side_effect = [NS(X=20, Y=10, Width=20, Height=30), NS(X=80,Y=10,Width=20,Height=30)]
        result = bar._a11y_pos(node)
        self.assertEqual((result.X, result.Y), (-2004, 346))

    def test_tree_budget_bounds_child_retrieval(self):
        bar = toolbar()
        root = Mock()
        root.getAccessibleRole.return_value = 40  # PANEL must remain traversable
        root.getSelectionStart.side_effect = AttributeError()
        root.getAccessibleChildCount.return_value = 1_000_000
        root.getAccessibleChild.side_effect = RuntimeError('defunct')
        found, visits = bar._find_selected_a11y_node(root, max_visits=60)
        self.assertIsNone(found)
        self.assertEqual(visits, 60)
        self.assertEqual(root.getAccessibleChild.call_count, 59)

    def test_table_cell_is_not_pruned(self):
        bar = toolbar()
        bar._a11y_pos = lambda node: Point(100, 100)
        node = Mock()
        node.getAccessibleRole.return_value = 59
        node.getSelectionStart.return_value, node.getSelectionEnd.return_value = 0, 1
        node.getCaretPosition.return_value = 1
        self.assertIs(bar._find_selected_a11y_node(node)[0], node)


class SelectionTests(unittest.TestCase):
    def test_mouse_drag_defers_selection_work_until_release(self):
        from com.sun.star.awt.MouseButton import LEFT
        bar, ctrl = toolbar(), Mock()
        bar._queue_selection_update, bar._hide = Mock(), Mock()
        bar._cursor_screen_point = Mock(return_value=Point(700, 500))
        event = NS(Source=Mock(), Buttons=LEFT)
        handler = service.DocumentInputHandler(bar, ctrl)
        self.assertFalse(handler.mousePressed(event))
        bar.selectionChanged(NS(Source=ctrl))
        bar._queue_selection_update.assert_not_called()
        self.assertFalse(handler.mouseReleased(event))
        bar._queue_selection_update.assert_called_once_with(ctrl)
        self.assertFalse(bar._document_mouse_down)

    def test_document_input_handlers_are_detached(self):
        bar, ctrl, handler, win = toolbar(), Mock(), Mock(), Mock()
        bar._input_handlers[id(ctrl)] = handler
        bar._detach_controller(ctrl, (win,))
        ctrl.removeMouseClickHandler.assert_called_once_with(handler)
        ctrl.removeKeyHandler.assert_called_once_with(handler)
        win.removeWindowListener.assert_called_once_with(handler)
        self.assertFalse(bar._input_handlers)

    def test_window_move_repositions_without_stale_mouse(self):
        bar, ctrl = toolbar(), Mock()
        bar.last_frame = ctrl.getFrame()
        bar.mouse_at = time.monotonic()
        bar._queue_selection_update, bar._hide = Mock(), Mock()
        service.DocumentInputHandler(bar, ctrl).windowMoved(NS())
        bar._hide.assert_called_once()
        bar._queue_selection_update.assert_called_once_with(ctrl)
        self.assertEqual(bar.mouse_at, 0)

    def test_selection_does_not_read_text(self):
        bar, ctrl = toolbar(), Mock()
        sel, part = ctrl.getSelection.return_value, Mock()
        sel.supportsService.return_value, sel.getCount.return_value = True, 1
        sel.getByIndex.return_value = part
        part.getText.return_value.compareRegionStarts.return_value = 1
        self.assertTrue(bar._get_text_selection(ctrl)[1])
        part.getString.assert_not_called()
        part.getText.return_value.compareRegionStarts.return_value = 0
        self.assertFalse(bar._get_text_selection(ctrl)[1])

    def test_event_burst_queues_once_and_uses_latest(self):
        bar = toolbar()
        bar._callback_service = Mock()
        controls = [Mock() for _ in range(100)]
        for ctrl in controls:
            bar.selectionChanged(NS(Source=ctrl))
        bar._callback_service.addCallback.assert_called_once()
        bar._desktop = Mock()
        bar._desktop.getCurrentComponent.return_value.getCurrentController.return_value = controls[-1]
        bar._get_text_selection = lambda ctrl: (True, True)
        bar._show_toolbar = Mock()
        bar._flush_selection_update()
        bar._show_toolbar.assert_called_once_with(controls[-1])

    def test_disable_cancels_pending_and_detaches_every_document(self):
        bar = toolbar()
        ctrl1, ctrl2, win1, win2 = [Mock() for _ in range(4)]
        bar.active_docs = {1: (ctrl1, (win1,)), 2: (ctrl2, (win2,))}
        bar._pending_selection_ctrl = ctrl1
        bar._unregister()
        for ctrl in (ctrl1, ctrl2):
            ctrl.removeSelectionChangeListener.assert_called_once_with(bar)
        for win in (win1, win2):
            win.removeKeyListener.assert_called_once_with(bar)
        self.assertFalse(bar.active_docs)
        self.assertIsNone(bar._pending_selection_ctrl)

    def test_disabled_and_busy_events_are_ignored(self):
        bar = toolbar()
        bar._queue_selection_update = Mock()
        bar._cfg['enabled'] = False
        bar.selectionChanged(NS(Source=Mock()))
        bar._cfg['enabled'], bar._busy = True, True
        bar.selectionChanged(NS(Source=Mock()))
        bar._queue_selection_update.assert_not_called()

    def test_document_keyboard_invalidates_mouse_and_escape_cancels(self):
        from com.sun.star.awt.Key import ESCAPE
        bar = toolbar()
        bar.mouse_at = time.monotonic()
        bar._pending_selection_ctrl = Mock()
        bar._hide = Mock()
        bar.keyPressed(NS(Source=Mock(), KeyCode=ESCAPE))
        self.assertEqual(bar.mouse_at, 0)
        self.assertIsNone(bar._pending_selection_ctrl)


class FormattingTests(unittest.TestCase):
    def test_mixed_values_and_enum_italic(self):
        bar, source = toolbar(), Mock()
        source.getPropertyValues.return_value = ('Arial', ITALIC)
        source.getPropertyStates.return_value = (AMBIGUOUS_VALUE, DIRECT_VALUE)
        values = bar._read_format_values(source, ('CharFontName', 'CharPosture'))
        self.assertIsNone(values['CharFontName'])
        bar.dialog = Mock()
        controls = {}
        def get_control(name):
            if name not in controls:
                controls[name] = Mock()
            return controls[name]
        bar.dialog.getControl.side_effect = get_control
        bar._update_button_states(Mock(), values)
        self.assertEqual(controls['Ital'].getModel().BackgroundColor, service.THEMES['dark']['active_bg'])

    def test_nan_infinity_and_out_of_range_sizes_never_format(self):
        bar = toolbar()
        bar.dialog, bar._apply_combo_property = Mock(), Mock()
        for invalid in ('nan', 'inf', '-inf', '0', '-2', '1000', 'abc'):
            bar.dialog.getControl.return_value.getText.return_value = invalid
            self.assertFalse(bar._on_size_changed())
        bar._apply_combo_property.assert_not_called()
        bar.dialog.getControl.return_value.getText.return_value = '10,5'
        bar._on_size_changed()
        bar._apply_combo_property.assert_called_once_with('SizeCombo', 'CharHeight', 10.5)

    def test_programmatic_combo_change_cannot_mutate_document(self):
        bar = toolbar()
        bar._syncing_ui = True
        self.assertFalse(bar._on_size_changed())
        self.assertFalse(bar._on_font_changed())

    def test_transparent_highlight_and_automatic_color(self):
        bar = toolbar()
        ctrl, sel, part = Mock(), Mock(), Mock()
        bar._get_ctrl = lambda: ctrl
        bar._get_text_selection = lambda ctrl: (sel, True)
        bar._refresh_toolbar_state = Mock()
        sel.getCount.return_value = 1
        sel.getByIndex.return_value = part
        bar.color_mode = 'highlight'
        bar._apply_color(-1)
        part.setPropertyValue.assert_any_call('CharBackTransparent', True)
        bar.color_mode = 'font'
        bar._apply_color(-1)
        part.setPropertyValue.assert_any_call('CharColor', -1)


if __name__ == '__main__':
    unittest.main()
