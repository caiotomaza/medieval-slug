"""Funções de desenho para interface e texto."""

from __future__ import annotations

import pygame
from settings import COLORS, SCREEN_WIDTH, SCREEN_HEIGHT


class FontCache:
    def __init__(self) -> None:
        self.cache: dict[tuple[int, bool], pygame.font.Font] = {}

    def get(self, size: int, bold: bool = False) -> pygame.font.Font:
        key = (size, bold)
        if key not in self.cache:
            font = pygame.font.Font(None, size)
            font.set_bold(bold)
            self.cache[key] = font
        return self.cache[key]


FONTS = FontCache()


def draw_text(
    surface: pygame.Surface,
    text: str,
    pos: tuple[int, int],
    size: int = 28,
    color: tuple[int, int, int] = COLORS["white"],
    align: str = "topleft",
    bold: bool = False,
    shadow: bool = True,
) -> pygame.Rect:
    font = FONTS.get(size, bold)
    image = font.render(str(text), True, color)
    rect = image.get_rect()
    setattr(rect, align, pos)
    if shadow:
        shadow_image = font.render(str(text), True, COLORS["black"])
        shadow_rect = shadow_image.get_rect()
        setattr(shadow_rect, align, (pos[0] + 2, pos[1] + 2))
        surface.blit(shadow_image, shadow_rect)
    surface.blit(image, rect)
    return rect


def draw_panel(surface: pygame.Surface, rect: pygame.Rect, alpha: int = 220, border: bool = True) -> None:
    panel = pygame.Surface(rect.size, pygame.SRCALPHA)
    panel.fill((*COLORS["hud"], alpha))
    surface.blit(panel, rect)
    if border:
        pygame.draw.rect(surface, COLORS["yellow"], rect, 2)


def draw_bar(
    surface: pygame.Surface,
    rect: pygame.Rect,
    value: float,
    maximum: float,
    fill_color: tuple[int, int, int],
    label: str = "",
) -> None:
    pygame.draw.rect(surface, COLORS["black"], rect)
    inner = rect.inflate(-4, -4)
    pygame.draw.rect(surface, COLORS["hud2"], inner)
    ratio = 0.0 if maximum <= 0 else max(0.0, min(1.0, value / maximum))
    fill = inner.copy()
    fill.width = int(inner.width * ratio)
    pygame.draw.rect(surface, fill_color, fill)
    pygame.draw.rect(surface, COLORS["white"], rect, 2)
    if label:
        draw_text(surface, label, rect.center, 20, align="center", bold=True, shadow=True)


def wrap_text(text: str, font: pygame.font.Font, max_width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = word if not current else f"{current} {word}"
        if font.size(candidate)[0] <= max_width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def draw_wrapped_text(
    surface: pygame.Surface,
    text: str,
    rect: pygame.Rect,
    size: int = 28,
    color: tuple[int, int, int] = COLORS["white"],
    line_gap: int = 4,
) -> int:
    font = FONTS.get(size)
    y = rect.y
    for line in wrap_text(text, font, rect.width):
        draw_text(surface, line, (rect.x, y), size, color)
        y += font.get_linesize() + line_gap
    return y


def draw_scanlines(surface: pygame.Surface) -> None:
    # Efeito CRT discreto. A versão anterior escurecia demais a imagem.
    overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
    for y in range(0, SCREEN_HEIGHT, 6):
        pygame.draw.line(overlay, (0, 0, 0, 10), (0, y), (SCREEN_WIDTH, y))
    surface.blit(overlay, (0, 0))
