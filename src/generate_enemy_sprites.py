"""Extract clean enemy sprites from the original enemy/vehicle source sheet.

The source sheet mixes normal poses, projectiles, labels, and destroyed frames.
These manual frame boxes keep only readable in-game poses so enemies stay in
the same 2D pixel-art language as the player and princess sprites.
"""

from __future__ import annotations

import os
from collections import deque
from dataclasses import dataclass

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from paths import ASSETS_DIR


SHEET = ASSETS_DIR / "pixel_art" / "enemies_vehicle_sheet.png"
OUT_DIR = ASSETS_DIR / "pixel_sprites" / "enemies"


@dataclass(frozen=True)
class FrameGroup:
    prefix: str
    boxes: tuple[pygame.Rect, ...]


def r(x: int, y: int, w: int, h: int) -> pygame.Rect:
    return pygame.Rect(x, y, w, h)


GROUPS = [
    FrameGroup("soldier_idle", (r(105, 31, 58, 50), r(170, 31, 58, 50), r(238, 31, 58, 50), r(305, 31, 58, 50), r(372, 31, 58, 50))),
    FrameGroup("soldier_move", (r(105, 84, 68, 43), r(172, 84, 68, 43), r(239, 84, 68, 43), r(306, 84, 68, 43), r(373, 84, 68, 43))),
    FrameGroup("soldier_attack", (r(105, 128, 76, 50), r(178, 128, 76, 50), r(250, 128, 76, 50), r(322, 128, 78, 50), r(394, 128, 78, 50))),
    FrameGroup("soldier_hurt", (r(104, 176, 64, 48), r(171, 176, 64, 48), r(238, 176, 72, 48), r(311, 176, 75, 48), r(381, 176, 65, 48))),
    FrameGroup("sniper_idle", (r(105, 302, 57, 45), r(171, 302, 57, 45), r(238, 302, 57, 45), r(305, 302, 57, 45), r(372, 302, 57, 45))),
    FrameGroup("sniper_attack", (r(105, 388, 88, 40), r(195, 388, 88, 40), r(286, 388, 90, 40), r(377, 388, 100, 40), r(468, 388, 115, 40))),
    FrameGroup("sniper_hurt", (r(104, 432, 60, 46), r(175, 432, 60, 46), r(246, 432, 68, 46), r(321, 432, 76, 46), r(405, 432, 67, 46))),
    FrameGroup("shield_idle", (r(100, 550, 63, 45), r(168, 550, 63, 45), r(236, 550, 63, 45), r(304, 550, 64, 45), r(372, 550, 64, 45))),
    FrameGroup("shield_move", (r(100, 600, 63, 38), r(168, 600, 63, 38), r(236, 600, 63, 38), r(304, 600, 64, 38), r(372, 600, 64, 38))),
    FrameGroup("shield_attack", (r(100, 640, 65, 46), r(169, 640, 65, 46), r(238, 640, 65, 46), r(307, 640, 92, 46), r(414, 640, 92, 46))),
    FrameGroup("shield_hurt", (r(100, 690, 64, 46), r(168, 690, 64, 46), r(236, 690, 66, 46), r(307, 690, 76, 46), r(382, 690, 64, 46))),
    FrameGroup("drone_idle", (r(792, 36, 70, 44), r(875, 36, 70, 44), r(958, 36, 70, 44), r(1041, 36, 70, 44), r(1124, 36, 70, 44))),
    FrameGroup("drone_attack", (r(792, 128, 70, 43), r(875, 128, 70, 43), r(958, 128, 80, 43), r(1041, 128, 92, 43), r(1130, 128, 88, 43))),
    FrameGroup("drone_hurt", (r(792, 178, 72, 44), r(876, 178, 82, 44), r(960, 178, 82, 44), r(1044, 178, 82, 44), r(1128, 178, 82, 44))),
    FrameGroup("jug_idle", (r(790, 262, 78, 48), r(880, 262, 78, 48), r(970, 262, 78, 48), r(1060, 262, 78, 48), r(1150, 262, 78, 48))),
    FrameGroup("jug_attack", (r(790, 344, 95, 48), r(888, 344, 100, 48), r(984, 344, 103, 48), r(1076, 344, 120, 48), r(1182, 344, 135, 48))),
    FrameGroup("jug_hurt", (r(790, 400, 78, 44), r(880, 400, 78, 44), r(970, 400, 78, 44), r(1060, 400, 78, 44), r(1060, 400, 78, 44))),
    FrameGroup("tank_idle", (r(790, 498, 150, 42), r(958, 498, 150, 42), r(958, 498, 150, 42))),
    FrameGroup("tank_move", (r(790, 542, 155, 56), r(960, 542, 155, 56), r(1155, 542, 170, 56))),
    FrameGroup("tank_fire", (r(790, 592, 185, 54), r(970, 592, 190, 54), r(1165, 592, 190, 54))),
    FrameGroup("tank_hurt", (r(790, 650, 162, 48), r(964, 650, 164, 48), r(1155, 650, 170, 48))),
    FrameGroup("heli_idle", (r(780, 758, 170, 55), r(950, 758, 170, 55), r(1120, 758, 170, 55))),
    FrameGroup("heli_attack", (r(780, 840, 190, 46), r(780, 840, 190, 46), r(780, 840, 190, 46))),
    FrameGroup("heli_hurt", (r(780, 888, 180, 38), r(948, 888, 205, 38), r(948, 888, 205, 38))),
    FrameGroup("super_idle", (r(780, 1000, 235, 40), r(780, 1000, 235, 40), r(780, 1000, 235, 40))),
    FrameGroup("super_fire", (r(780, 994, 300, 46), r(780, 994, 300, 46), r(780, 994, 300, 46))),
    FrameGroup("super_hurt", (r(780, 1000, 235, 40), r(780, 1000, 235, 40), r(780, 1000, 235, 40))),
]


def setup() -> None:
    if not pygame.get_init():
        pygame.init()
    if pygame.display.get_surface() is None:
        pygame.display.set_mode((1, 1))


def is_background(color: pygame.Color) -> bool:
    if color.a == 0:
        return True
    spread = max(color.r, color.g, color.b) - min(color.r, color.g, color.b)
    return color.r >= 212 and color.g >= 212 and color.b >= 212 and spread <= 62


def transparent_crop(sheet: pygame.Surface, rect: pygame.Rect) -> pygame.Surface:
    crop = pygame.Surface(rect.size, pygame.SRCALPHA)
    crop.blit(sheet, (0, 0), rect)
    width, height = crop.get_size()
    queue: deque[tuple[int, int]] = deque()
    seen: set[tuple[int, int]] = set()

    for x in range(width):
        queue.append((x, 0))
        queue.append((x, height - 1))
    for y in range(height):
        queue.append((0, y))
        queue.append((width - 1, y))

    while queue:
        x, y = queue.popleft()
        if (x, y) in seen:
            continue
        seen.add((x, y))
        if not is_background(crop.get_at((x, y))):
            continue
        crop.set_at((x, y), (0, 0, 0, 0))
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= nx < width and 0 <= ny < height and (nx, ny) not in seen:
                queue.append((nx, ny))
    return crop


def component_rects(surface: pygame.Surface) -> list[tuple[int, pygame.Rect]]:
    width, height = surface.get_size()
    seen: set[tuple[int, int]] = set()
    found: list[tuple[int, pygame.Rect]] = []
    for y in range(height):
        for x in range(width):
            if (x, y) in seen or surface.get_at((x, y)).a == 0:
                continue
            stack = [(x, y)]
            seen.add((x, y))
            area = 0
            min_x = max_x = x
            min_y = max_y = y
            while stack:
                cx, cy = stack.pop()
                area += 1
                min_x = min(min_x, cx)
                max_x = max(max_x, cx)
                min_y = min(min_y, cy)
                max_y = max(max_y, cy)
                for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                    if 0 <= nx < width and 0 <= ny < height and (nx, ny) not in seen and surface.get_at((nx, ny)).a:
                        seen.add((nx, ny))
                        stack.append((nx, ny))
            found.append((area, pygame.Rect(min_x, min_y, max_x - min_x + 1, max_y - min_y + 1)))
    return found


def clean_components(surface: pygame.Surface) -> pygame.Surface:
    comps = component_rects(surface)
    if not comps:
        return surface
    primary_area, primary = max(comps, key=lambda item: item[0])
    keep_zone = primary.inflate(42, 36)
    keep_rects: list[pygame.Rect] = []
    for area, rect in comps:
        flat_shadow = rect.height <= 5 and rect.width >= 14
        too_small = area < max(18, primary_area * 0.018)
        too_far = not rect.colliderect(keep_zone)
        if rect == primary or (not flat_shadow and not too_small and not too_far):
            keep_rects.append(rect)

    cleaned = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
    for rect in keep_rects:
        cleaned.blit(surface, rect, rect)
    return cleaned


def trim(surface: pygame.Surface, padding: int = 3) -> pygame.Surface:
    width, height = surface.get_size()
    min_x, min_y = width, height
    max_x = max_y = -1
    for y in range(height):
        for x in range(width):
            if surface.get_at((x, y)).a:
                min_x = min(min_x, x)
                max_x = max(max_x, x)
                min_y = min(min_y, y)
                max_y = max(max_y, y)
    if max_x < min_x or max_y < min_y:
        return pygame.Surface((8, 8), pygame.SRCALPHA)
    box = pygame.Rect(
        max(0, min_x - padding),
        max(0, min_y - padding),
        min(width, max_x + padding + 1) - max(0, min_x - padding),
        min(height, max_y + padding + 1) - max(0, min_y - padding),
    )
    out = pygame.Surface(box.size, pygame.SRCALPHA)
    out.blit(surface, (0, 0), box)
    return out


def save_frames(prefix: str, frames: tuple[pygame.Surface, ...]) -> int:
    written = 0
    for index, frame in enumerate(frames):
        pygame.image.save(frame, str(OUT_DIR / f"{prefix}_{index:02d}.png"))
        written += 1
    return written


def main() -> None:
    setup()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    sheet = pygame.image.load(str(SHEET)).convert_alpha()
    written = 0
    for group in GROUPS:
        frames = tuple(trim(clean_components(transparent_crop(sheet, box))) for box in group.boxes)
        written += save_frames(group.prefix, frames)
    print(f"enemy_sprites_extracted={written}")


if __name__ == "__main__":
    main()
