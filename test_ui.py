"""Widget event tests. Default uses real pygame; --stub uses a minimal double.
Run: python test_ui.py -v  OR  python test_ui.py --stub -v
The stub mode verifies event logic only, not Pygame rendering.
"""
import sys
import types
import unittest
from unittest.mock import patch

STUB = '--stub' in sys.argv
if STUB:
    sys.argv.remove('--stub')
    pygame = types.ModuleType('pygame')
    class Rect:
        def __init__(self, rect):
            self.x, self.y, self.w, self.h = (rect.x, rect.y, rect.w, rect.h) if isinstance(rect, Rect) else rect
        def collidepoint(self, pos):
            x, y = pos
            return self.x <= x < self.x + self.w and self.y <= y < self.y + self.h
    pygame.Rect = Rect
    for i, key in enumerate(('MOUSEBUTTONDOWN','KEYDOWN','K_RETURN','K_KP_ENTER','K_TAB','K_BACKSPACE')):
        setattr(pygame, key, i+1)
    pygame.event = types.SimpleNamespace(Event=lambda kind, **attrs: types.SimpleNamespace(type=kind, **attrs))
    sys.modules['pygame'] = pygame
    # Color constants are irrelevant to these event-only tests. Use real constants if present.
    try:
        import constants
    except ModuleNotFoundError:
        constants = types.ModuleType('constants')
        for key in ('BUTTON_GREEN','BUTTON_DISABLED','BUTTON_HOVER','WHITE','BLACK','GOLD','GRAY','LIGHT_GRAY'):
            setattr(constants, key, (0,0,0))
        sys.modules['constants'] = constants
else:
    import pygame

from ui import Button, TextInput


def click(x=15, y=15, button=1):
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(x,y), button=button)


def key(char='', code=0):
    return pygame.event.Event(pygame.KEYDOWN, key=code, unicode=char)


class TestUI(unittest.TestCase):
    def setUp(self):
        self.button = Button(pygame.Rect((10,10,100,30)), 'OK')
        self.field = TextInput(pygame.Rect((10,10,100,30)), '')

    def test_01_inside_click(self):
        self.assertTrue(self.button.handle_event(click()))

    def test_02_outside_click(self):
        self.assertFalse(self.button.handle_event(click(150, 150)))

    def test_03_disabled_button(self):
        self.button.enabled = False
        self.assertFalse(self.button.handle_event(click()))

    def test_04_non_left_click(self):
        self.assertFalse(self.button.handle_event(click(button=3)))

    def test_05_focus_and_digits(self):
        self.assertFalse(self.field.handle_event(key('9')))
        self.field.handle_event(click())
        for c in '100':
            self.field.handle_event(key(c))
        self.assertEqual(self.field.value(0), 100)
        self.field.handle_event(click(150,150))
        self.assertFalse(self.field.active)

    def test_06_reject_invalid_input(self):
        self.field.handle_event(click())
        for c in ('a','-','.', '²'):
            self.assertFalse(self.field.handle_event(key(c)))
        self.assertEqual(self.field.text, '')

    def test_07_backspace_and_default(self):
        self.field.handle_event(click())
        self.field.handle_event(key('7'))
        self.field.handle_event(key(code=pygame.K_BACKSPACE))
        self.assertEqual(self.field.value(40), 40)
        self.assertEqual(self.field.value(0), 0)

    def test_08_length_and_enter(self):
        self.field.handle_event(click())
        for _ in range(12):
            self.field.handle_event(key('9'))
        self.assertEqual(len(self.field.text), 9)
        self.field.handle_event(key(code=pygame.K_RETURN))
        self.assertFalse(self.field.active)


if __name__ == '__main__':
    print('Mode: Pygame test double (event logic only)' if STUB else 'Mode: real Pygame events', flush=True)
    unittest.main()
