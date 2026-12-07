"""Restored UI widgets for LEGENDARY_POKER (Pygame 2.x)."""
from __future__ import annotations

import pygame
from constants import (BUTTON_GREEN, BUTTON_DISABLED, BUTTON_HOVER,
                       WHITE, BLACK, GOLD, GRAY, LIGHT_GRAY)


class Button:
    """Clickable button; disabled buttons never trigger an action."""

    def __init__(self, rect: pygame.Rect, text: str, enabled: bool = True):
        self.rect = pygame.Rect(rect)
        self.text = text
        self.enabled = enabled

    def handle_event(self, event: pygame.event.Event) -> bool:
        return bool(self.enabled and event.type == pygame.MOUSEBUTTONDOWN
                    and event.button == 1 and self.rect.collidepoint(event.pos))

    def draw(self, surface: pygame.Surface, font: pygame.font.Font) -> None:
        hovered = self.rect.collidepoint(pygame.mouse.get_pos())
        color = (BUTTON_DISABLED if not self.enabled else
                 BUTTON_HOVER if hovered else BUTTON_GREEN)
        pygame.draw.rect(surface, color, self.rect, border_radius=8)
        pygame.draw.rect(surface, GOLD if self.enabled else GRAY,
                         self.rect, width=1, border_radius=8)
        label = font.render(self.text, True, WHITE)
        if label.get_width() > self.rect.width - 8:
            width = max(1, self.rect.width - 8)
            height = max(1, round(label.get_height() * width / label.get_width()))
            label = pygame.transform.smoothscale(label, (width, height))
        surface.blit(label, label.get_rect(center=self.rect.center))


class TextInput:
    """Unsigned integer input used for initial chips and street bets."""

    def __init__(self, rect: pygame.Rect, text: str = "", max_length: int = 9):
        self.rect = pygame.Rect(rect)
        self.text = str(text)
        self.active = False
        self.max_length = max_length

    def handle_event(self, event: pygame.event.Event) -> bool:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.active = self.rect.collidepoint(event.pos)
            return self.active
        if event.type != pygame.KEYDOWN or not self.active:
            return False
        if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_TAB):
            self.active = False
        elif event.key == pygame.K_BACKSPACE:
            self.text = self.text[:-1]
        else:
            char = getattr(event, "unicode", "")
            if len(char) == 1 and char in "0123456789" and len(self.text) < self.max_length:
                self.text += char
            else:
                return False
        return True

    def value(self, default: int = 0) -> int:
        if not self.text or any(c not in "0123456789" for c in self.text):
            return default
        try:
            return int(self.text)
        except ValueError:
            return default

    def draw(self, surface: pygame.Surface, font: pygame.font.Font,
             placeholder: str = "") -> None:
        pygame.draw.rect(surface, WHITE, self.rect, border_radius=6)
        pygame.draw.rect(surface, GOLD if self.active else GRAY,
                         self.rect, width=2, border_radius=6)
        value = self.text or placeholder
        label = font.render(value, True, BLACK if self.text else LIGHT_GRAY)
        inner = self.rect.inflate(-12, -6)
        old_clip = surface.get_clip()
        surface.set_clip(old_clip.clip(inner))
        try:
            x = max(inner.left, inner.right - label.get_width())
            if label.get_width() > inner.width:
                x = inner.right - label.get_width()
            surface.blit(label, (x, inner.centery - label.get_height() // 2))
        finally:
            surface.set_clip(old_clip)
