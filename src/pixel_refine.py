"""Pixel-art cleanup helpers for generated sprite PNGs.

The pipeline is intentionally conservative and idempotent: it removes edge
halos and isolated specks, snaps alpha to hard pixel-art edges, optionally
posterizes colors, and can add a one-pixel dark outline from neighboring color.
"""

from __future__ import annotations

import os
from collections import deque
from dataclasses import dataclass
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame


LOW_ALPHA = 56
OPAQUE_ALPHA = 96
OUTLINE_ALPHA = 255
COLOR_STEP = 8


@dataclass
class RefineStats:
    processed: int = 0
    changed: int = 0
    removed: int = 0
    darkened: int = 0
    outlined: int = 0
    quantized: int = 0

    def absorb(self, other: "RefineStats") -> None:
        self.processed += other.processed
        self.changed += other.changed
        self.removed += other.removed
        self.darkened += other.darkened
        self.outlined += other.outlined
        self.quantized += other.quantized


def init_pygame() -> None:
    if not pygame.get_init():
        pygame.init()
    if pygame.display.get_surface() is None:
        pygame.display.set_mode((1, 1))


def luma(color: pygame.Color) -> float:
    return color.r * 0.299 + color.g * 0.587 + color.b * 0.114


def spread(color: pygame.Color) -> int:
    return max(color.r, color.g, color.b) - min(color.r, color.g, color.b)


def is_visible(color: pygame.Color) -> bool:
    return color.a >= OPAQUE_ALPHA


def is_body_for_outline(color: pygame.Color) -> bool:
    if not is_visible(color):
        return False
    # Generated outline pixels are intentionally dark; don't let them grow a
    # second outline ring when the script is executed again.
    if max(color.r, color.g, color.b) <= 104 and luma(color) < 96:
        return False
    return True


def is_edge_background(color: pygame.Color) -> bool:
    if color.a <= 0:
        return False
    return luma(color) >= 184 and spread(color) <= 46


def snapshot(surface: pygame.Surface) -> list[list[pygame.Color]]:
    width, height = surface.get_size()
    return [[surface.get_at((x, y)) for x in range(width)] for y in range(height)]


def neighbors8(x: int, y: int, width: int, height: int) -> list[tuple[int, int]]:
    out: list[tuple[int, int]] = []
    for ny in range(max(0, y - 1), min(height, y + 2)):
        for nx in range(max(0, x - 1), min(width, x + 2)):
            if nx != x or ny != y:
                out.append((nx, ny))
    return out


def direct_neighbors(x: int, y: int, width: int, height: int) -> list[tuple[int, int]]:
    return [(nx, ny) for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)) if 0 <= nx < width and 0 <= ny < height]


def strip_edge_background(surface: pygame.Surface) -> int:
    width, height = surface.get_size()
    visited = [[False] * width for _ in range(height)]
    queue: deque[tuple[int, int]] = deque()

    def push(x: int, y: int) -> None:
        if visited[y][x]:
            return
        visited[y][x] = True
        if is_edge_background(surface.get_at((x, y))):
            queue.append((x, y))

    for x in range(width):
        push(x, 0)
        push(x, height - 1)
    for y in range(height):
        push(0, y)
        push(width - 1, y)

    removed = 0
    while queue:
        x, y = queue.popleft()
        color = surface.get_at((x, y))
        if color.a:
            surface.set_at((x, y), (0, 0, 0, 0))
            removed += 1
        for nx, ny in direct_neighbors(x, y, width, height):
            if not visited[ny][nx]:
                visited[ny][nx] = True
                if is_edge_background(surface.get_at((nx, ny))):
                    queue.append((nx, ny))
    return removed


def cleanup_halos(surface: pygame.Surface) -> tuple[int, int]:
    pixels = snapshot(surface)
    width, height = surface.get_size()
    to_clear: list[tuple[int, int]] = []
    to_darken: list[tuple[int, int, tuple[int, int, int, int]]] = []

    for y in range(height):
        for x in range(width):
            color = pixels[y][x]
            if color.a <= 0:
                continue
            visible_neighbors = [pixels[ny][nx] for nx, ny in neighbors8(x, y, width, height) if is_visible(pixels[ny][nx])]
            transparent_neighbors = len(visible_neighbors) < len(neighbors8(x, y, width, height))
            direct_visible = any(is_visible(pixels[ny][nx]) for nx, ny in direct_neighbors(x, y, width, height))

            if color.a < LOW_ALPHA:
                to_clear.append((x, y))
                continue
            if transparent_neighbors and len(visible_neighbors) <= 1 and (luma(color) > 82 or color.a < 220):
                to_clear.append((x, y))
                continue

            neutral_edge = transparent_neighbors and spread(color) <= 58 and luma(color) >= 150
            soft_edge = transparent_neighbors and color.a < 220 and luma(color) >= 120 and spread(color) <= 86
            if neutral_edge or soft_edge:
                if len(visible_neighbors) <= 3 and not direct_visible:
                    to_clear.append((x, y))
                else:
                    r = max(20, min(92, round(color.r * 0.34)))
                    g = max(20, min(92, round(color.g * 0.34)))
                    b = max(24, min(98, round(color.b * 0.38)))
                    to_darken.append((x, y, (r, g, b, OUTLINE_ALPHA)))

    for x, y in to_clear:
        surface.set_at((x, y), (0, 0, 0, 0))
    for x, y, color in to_darken:
        surface.set_at((x, y), color)
    return len(to_clear), len(to_darken)


def cleanup_halos_until_stable(surface: pygame.Surface, max_passes: int = 8) -> tuple[int, int]:
    total_removed = 0
    total_darkened = 0
    for _ in range(max_passes):
        removed, darkened = cleanup_halos(surface)
        total_removed += removed
        total_darkened += darkened
        if removed == 0 and darkened == 0:
            break
    return total_removed, total_darkened


def quantize_surface(surface: pygame.Surface) -> int:
    changed = 0
    width, height = surface.get_size()
    for y in range(height):
        for x in range(width):
            color = surface.get_at((x, y))
            if color.a <= 0:
                continue
            if color.a < LOW_ALPHA:
                new_color = (0, 0, 0, 0)
            else:
                new_color = (
                    min(255, round(color.r / COLOR_STEP) * COLOR_STEP),
                    min(255, round(color.g / COLOR_STEP) * COLOR_STEP),
                    min(255, round(color.b / COLOR_STEP) * COLOR_STEP),
                    255,
                )
            if tuple(color) != new_color:
                surface.set_at((x, y), new_color)
                changed += 1
    return changed


def outline_color(colors: list[pygame.Color]) -> tuple[int, int, int, int]:
    r = sum(color.r for color in colors) / len(colors)
    g = sum(color.g for color in colors) / len(colors)
    b = sum(color.b for color in colors) / len(colors)
    raw = (
        max(18, min(86, round(r * 0.30))),
        max(18, min(86, round(g * 0.30))),
        max(22, min(94, round(b * 0.34))),
    )
    return tuple(min(255, round(channel / COLOR_STEP) * COLOR_STEP) for channel in raw) + (OUTLINE_ALPHA,)


def add_pixel_outline(surface: pygame.Surface) -> int:
    pixels = snapshot(surface)
    width, height = surface.get_size()
    additions: list[tuple[int, int, tuple[int, int, int, int]]] = []

    for y in range(height):
        for x in range(width):
            if pixels[y][x].a > 0:
                continue
            direct = [pixels[ny][nx] for nx, ny in direct_neighbors(x, y, width, height) if is_body_for_outline(pixels[ny][nx])]
            nearby = [pixels[ny][nx] for nx, ny in neighbors8(x, y, width, height) if is_body_for_outline(pixels[ny][nx])]
            if direct or len(nearby) >= 2:
                additions.append((x, y, outline_color(direct or nearby)))

    for x, y, color in additions:
        surface.set_at((x, y), color)
    return len(additions)


def refine_png(path: Path, *, add_outline: bool = True, quantize: bool = True) -> RefineStats:
    init_pygame()
    stats = RefineStats(processed=1)
    original = path.read_bytes()
    surface = pygame.image.load(str(path)).convert_alpha()

    stats.removed += strip_edge_background(surface)
    removed, darkened = cleanup_halos_until_stable(surface)
    stats.removed += removed
    stats.darkened += darkened
    if quantize:
        stats.quantized += quantize_surface(surface)
    if add_outline:
        stats.outlined += add_pixel_outline(surface)
        removed, darkened = cleanup_halos_until_stable(surface)
        stats.removed += removed
        stats.darkened += darkened
        if quantize:
            stats.quantized += quantize_surface(surface)

    changed_pixels = stats.removed + stats.darkened + stats.outlined + stats.quantized
    if changed_pixels:
        temp = path.with_name(f"{path.stem}.tmp.png")
        pygame.image.save(surface, str(temp))
        if temp.read_bytes() != original:
            temp.replace(path)
            stats.changed = 1
        else:
            temp.unlink(missing_ok=True)
    return stats


def refine_tree(root: Path, *, add_outline: bool = True, quantize: bool = True) -> RefineStats:
    stats = RefineStats()
    for path in sorted(root.rglob("*.png")):
        stats.absorb(refine_png(path, add_outline=add_outline, quantize=quantize))
    return stats
