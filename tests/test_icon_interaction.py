"""Regression checks for the borderless controls' activation semantics."""
import unittest
from types import SimpleNamespace as NS
from unittest.mock import Mock
from test_toolbar import service, toolbar
from com.sun.star.awt.MouseButton import LEFT, RIGHT
from com.sun.star.awt.Key import RETURN, SPACE, ESCAPE


class IconInteractionTests(unittest.TestCase):
    def test_popup_only_activates_after_left_release_inside(self):
        action, paint, control = Mock(), Mock(), Mock()
        control.getPosSize.return_value = NS(Width=24, Height=24)
        listener = service.IconAction(action, paint)
        event = NS(Source=control, Buttons=RIGHT, X=10, Y=10)
        listener.mousePressed(event)
        listener.mouseReleased(event)
        action.assert_not_called()
        event.Buttons = LEFT
        listener.mousePressed(event)
        event.X = 30
        listener.mouseReleased(event)
        action.assert_not_called()
        event.X = 10
        listener.mousePressed(event)
        listener.mouseReleased(event)
        listener.mouseReleased(event)
        action.assert_called_once_with()

    def test_popup_keyboard_activates_once_and_escape_is_not_an_action(self):
        action = Mock()
        listener = service.IconAction(action, Mock())
        for key in (RETURN, SPACE, ESCAPE):
            event = NS(KeyCode=key)
            listener.keyPressed(event)
            listener.keyReleased(event)
        self.assertEqual(action.call_count, 2)

    def test_hover_exit_preserves_focus_indicator(self):
        paint = Mock()
        listener = service.IconAction(Mock(), paint)
        listener.focusGained(NS())
        listener.mouseEntered(NS())
        listener.mouseExited(NS())
        paint.assert_called_with(False, True)
        listener.focusLost(NS())
        paint.assert_called_with(False, False)

    def test_toolbar_keyboard_keeps_commands_on_image_controls(self):
        bar = toolbar()
        bar._btn_commands['Bold'] = '.uno:Bold'
        bar._on_btn_click = Mock()
        bar._is_toolbar_source = lambda source: True
        control = Mock()
        control.getModel.return_value.Name = 'Bold'
        bar.keyPressed(NS(Source=control, KeyCode=SPACE))
        bar.keyReleased(NS(Source=control, KeyCode=SPACE))
        bar._on_btn_click.assert_called_once_with('.uno:Bold')


if __name__ == '__main__':
    unittest.main()
