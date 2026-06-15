"""Renderização procedural em pixel art para cenários e plataformas.

A arte de cenário é construída em uma superfície de 320x180 e ampliada por
nearest-neighbor. Isso mantém linhas estáveis, evita emendas no chão e permite
criar dez fundos distintos sem depender de folhas de tiles mal recortadas.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass

import pygame

from paths import ASSETS_DIR
from settings import GROUND_Y, SCREEN_HEIGHT, SCREEN_WIDTH

LOW_W = SCREEN_WIDTH // 4
LOW_H = SCREEN_HEIGHT // 4
PIXEL = 4
HORIZON = GROUND_Y // PIXEL

Color = tuple[int, int, int]


@dataclass(frozen=True)
class ThemePalette:
    sky_top: Color
    sky_bottom: Color
    far: Color
    mid: Color
    near: Color
    ground_top: Color
    ground_fill: Color
    ground_dark: Color
    accent: Color
    ambient: Color


@dataclass(frozen=True)
class SceneProfile:
    kind: str
    cloudiness: int = 3
    smoke: int = 0
    embers: bool = False
    stars: bool = False
    rain: bool = False
    moon: bool = False


PALETTES: dict[str, ThemePalette] = {
    "village": ThemePalette((73, 139, 195), (154, 202, 218), (111, 142, 119), (77, 105, 85), (55, 75, 59), (87, 143, 72), (108, 73, 46), (66, 44, 31), (244, 197, 79), (235, 229, 199)),
    "forest": ThemePalette((43, 83, 108), (105, 149, 135), (47, 86, 72), (34, 70, 52), (23, 53, 40), (62, 122, 67), (79, 61, 43), (48, 37, 29), (156, 198, 103), (178, 207, 178)),
    "trenches": ThemePalette((68, 78, 91), (126, 119, 103), (73, 77, 74), (62, 59, 53), (43, 41, 39), (92, 91, 67), (88, 66, 45), (51, 39, 30), (210, 117, 54), (186, 180, 158)),
    "bridge": ThemePalette((66, 124, 170), (155, 196, 211), (86, 106, 119), (70, 79, 91), (45, 52, 64), (119, 121, 127), (87, 90, 99), (52, 55, 64), (210, 81, 61), (219, 218, 205)),
    "yard": ThemePalette((88, 116, 149), (166, 167, 159), (91, 98, 108), (68, 72, 82), (45, 48, 56), (117, 118, 123), (87, 86, 86), (52, 52, 55), (218, 116, 51), (218, 211, 191)),
    "road": ThemePalette((126, 82, 111), (222, 151, 103), (127, 107, 90), (91, 78, 63), (59, 55, 45), (116, 133, 76), (105, 72, 48), (62, 44, 32), (247, 168, 63), (237, 218, 181)),
    "dungeon": ThemePalette((20, 23, 37), (46, 43, 57), (42, 42, 55), (34, 34, 46), (25, 26, 35), (83, 86, 99), (56, 58, 70), (34, 35, 44), (76, 158, 224), (145, 143, 165)),
    "walls": ThemePalette((73, 58, 92), (185, 92, 64), (81, 71, 86), (64, 58, 72), (43, 42, 54), (118, 115, 124), (82, 80, 91), (48, 48, 58), (235, 93, 51), (228, 192, 157)),
    "tower": ThemePalette((18, 22, 43), (58, 52, 80), (48, 46, 67), (37, 36, 55), (26, 26, 41), (89, 91, 105), (60, 62, 76), (35, 36, 49), (105, 118, 231), (148, 154, 201)),
    "throne": ThemePalette((26, 21, 38), (73, 42, 52), (54, 44, 59), (43, 36, 50), (28, 26, 35), (99, 92, 107), (64, 59, 72), (37, 34, 43), (192, 62, 103), (188, 162, 179)),
}

PROFILES: tuple[SceneProfile, ...] = (
    SceneProfile("village_dawn", cloudiness=4, smoke=2),
    SceneProfile("deep_forest", cloudiness=2, moon=True),
    SceneProfile("trenches_storm", cloudiness=6, smoke=6, rain=True),
    SceneProfile("great_bridge", cloudiness=3),
    SceneProfile("siege_yard", cloudiness=4, smoke=5),
    SceneProfile("sunset_road", cloudiness=4, smoke=2),
    SceneProfile("dungeon_halls", smoke=1),
    SceneProfile("burning_walls", cloudiness=4, smoke=7, embers=True),
    SceneProfile("arcane_tower", stars=True, moon=True),
    SceneProfile("ruined_throne", smoke=3, embers=True),
)


def _mix(a: Color, b: Color, amount: float) -> Color:
    amount = max(0.0, min(1.0, amount))
    return tuple(round(x + (y - x) * amount) for x, y in zip(a, b))


def _band_gradient(surface: pygame.Surface, top: Color, bottom: Color, bands: int = 12) -> None:
    height = surface.get_height()
    for index in range(bands):
        t = index / max(1, bands - 1)
        color = _mix(top, bottom, t)
        y0 = index * height // bands
        y1 = (index + 1) * height // bands
        pygame.draw.rect(surface, color, (0, y0, surface.get_width(), y1 - y0))


def _cloud(surface: pygame.Surface, x: int, y: int, color: Color, width: int = 30) -> None:
    pygame.draw.rect(surface, color, (x + 4, y + 4, width - 8, 6))
    pygame.draw.rect(surface, color, (x + 9, y, 9, 10))
    pygame.draw.rect(surface, color, (x + width - 17, y + 2, 10, 8))
    pygame.draw.rect(surface, color, (x, y + 7, width, 5))


def _mountains(surface: pygame.Surface, offset: int, base_y: int, color: Color, step: int, height: int, seed: int) -> None:
    for index in range(-2, LOW_W // step + 4):
        x = index * step - offset
        jitter = ((index * 17 + seed * 11) % 13) - 6
        peak_x = x + step // 2 + jitter
        peak_y = base_y - height - ((index * 9 + seed * 7) % 15)
        pygame.draw.polygon(surface, color, [(x, base_y), (peak_x, peak_y), (x + step, base_y)])
        if height > 30:
            cap = _mix(color, (235, 235, 226), 0.28)
            pygame.draw.polygon(surface, cap, [(peak_x, peak_y), (peak_x - 6, peak_y + 8), (peak_x + 3, peak_y + 6), (peak_x + 8, peak_y + 11)])


def _house(surface: pygame.Surface, x: int, base_y: int, wall: Color, roof: Color, glow: Color, variant: int = 0) -> None:
    width = 34 + variant * 4
    height = 27 + (variant % 2) * 5
    pygame.draw.rect(surface, wall, (x + 3, base_y - height, width, height))
    pygame.draw.polygon(surface, roof, [(x, base_y - height + 2), (x + width // 2 + 3, base_y - height - 13), (x + width + 6, base_y - height + 2)])
    pygame.draw.rect(surface, (70, 46, 32), (x + width // 2, base_y - 13, 7, 13))
    pygame.draw.rect(surface, glow, (x + 8, base_y - 20, 5, 6))
    pygame.draw.rect(surface, (72, 47, 31), (x + width - 8, base_y - height - 7, 4, 10))
    pygame.draw.line(surface, (73, 48, 32), (x + 4, base_y - 8), (x + width + 2, base_y - 8), 2)


def _tree(surface: pygame.Surface, x: int, base_y: int, trunk: Color, leaf: Color, dark: Color, variant: int = 0) -> None:
    height = 36 + variant * 5
    pygame.draw.rect(surface, trunk, (x + 9, base_y - height + 18, 5, height - 18))
    pygame.draw.rect(surface, dark, (x + 2, base_y - height + 8, 20, 17))
    pygame.draw.rect(surface, leaf, (x + 6, base_y - height + 2, 13, 18))
    pygame.draw.rect(surface, leaf, (x, base_y - height + 13, 25, 9))
    pygame.draw.rect(surface, dark, (x + 4, base_y - height + 22, 7, 5))


def _dead_tree(surface: pygame.Surface, x: int, base_y: int, color: Color) -> None:
    pygame.draw.line(surface, color, (x + 10, base_y), (x + 10, base_y - 42), 4)
    pygame.draw.line(surface, color, (x + 10, base_y - 30), (x - 1, base_y - 42), 3)
    pygame.draw.line(surface, color, (x + 10, base_y - 24), (x + 22, base_y - 35), 3)
    pygame.draw.line(surface, color, (x + 10, base_y - 38), (x + 18, base_y - 48), 2)


def _castle(surface: pygame.Surface, x: int, base_y: int, color: Color, dark: Color, glow: Color, scale: int = 1) -> None:
    width = 50 * scale
    height = 37 * scale
    pygame.draw.rect(surface, color, (x, base_y - height, width, height))
    for tower_x in (x + 2, x + width - 14 * scale):
        pygame.draw.rect(surface, color, (tower_x, base_y - height - 13 * scale, 12 * scale, height + 13 * scale))
        for tooth in range(3):
            pygame.draw.rect(surface, color, (tower_x + tooth * 4 * scale, base_y - height - 17 * scale, 3 * scale, 5 * scale))
    pygame.draw.rect(surface, dark, (x + width // 2 - 5 * scale, base_y - 14 * scale, 10 * scale, 14 * scale))
    pygame.draw.rect(surface, glow, (x + 9 * scale, base_y - 25 * scale, 3 * scale, 6 * scale))
    pygame.draw.rect(surface, glow, (x + width - 12 * scale, base_y - 25 * scale, 3 * scale, 6 * scale))


def _windmill(surface: pygame.Surface, x: int, base_y: int, body: Color, blade: Color, angle: float) -> None:
    pygame.draw.rect(surface, body, (x + 8, base_y - 38, 11, 38))
    hub = pygame.Vector2(x + 13, base_y - 38)
    for degrees in (0, 90, 180, 270):
        direction = pygame.Vector2(0, -18).rotate(degrees + angle)
        end = hub + direction
        pygame.draw.line(surface, blade, hub, end, 2)
        side = pygame.Vector2(4, 0).rotate(degrees + angle)
        pygame.draw.polygon(surface, blade, [hub + direction * 0.45, end, end + side, hub + direction * 0.55 + side])


def _bridge(surface: pygame.Surface, x: int, base_y: int, color: Color, dark: Color) -> None:
    pygame.draw.rect(surface, color, (x, base_y - 12, 76, 12))
    for arch in range(3):
        pygame.draw.arc(surface, dark, (x + 3 + arch * 25, base_y - 18, 23, 29), math.pi, math.tau, 3)
    for post in range(0, 77, 19):
        pygame.draw.rect(surface, dark, (x + post, base_y - 17, 3, 5))


def _interior_arches(surface: pygame.Surface, palette: ThemePalette, camera_x: float, variant: int, elapsed: float) -> None:
    offset = int(camera_x * 0.16 / PIXEL) % 60
    for index in range(-1, 7):
        x = index * 60 - offset
        pygame.draw.rect(surface, palette.mid, (x, 36, 50, HORIZON - 36))
        pygame.draw.arc(surface, palette.near, (x + 7, 49, 36, 58), math.pi, math.tau, 4)
        pygame.draw.rect(surface, palette.near, (x + 7, 78, 36, HORIZON - 78))
        for row in range(49, HORIZON, 9):
            shift = ((row // 9) % 2) * 5
            for bx in range(x + shift, x + 50, 10):
                pygame.draw.line(surface, palette.far, (bx, row), (bx + 8, row), 1)
        if (index + variant) % 2 == 0:
            banner = (80, 38, 88) if variant != 9 else (111, 35, 58)
            pygame.draw.rect(surface, banner, (x + 15, 45, 20, 31))
            pygame.draw.polygon(surface, banner, [(x + 15, 76), (x + 25, 83), (x + 35, 76)])
            pygame.draw.rect(surface, palette.accent, (x + 23, 51, 4, 17))
        flame = palette.accent
        fy = 88 + int(math.sin(elapsed * 5 + index) * 1)
        pygame.draw.rect(surface, (87, 59, 40), (x + 45, fy + 4, 2, 8))
        pygame.draw.rect(surface, flame, (x + 44, fy, 4, 6))


def _stars(surface: pygame.Surface, seed: int, elapsed: float) -> None:
    rng = random.Random(seed)
    for index in range(35):
        x = rng.randrange(0, LOW_W)
        y = rng.randrange(5, 85)
        brightness = 150 + int(70 * (0.5 + 0.5 * math.sin(elapsed * 1.8 + index)))
        color = (brightness, brightness, min(255, brightness + 25))
        surface.set_at((x, y), color)


class SceneRenderer:
    def __init__(self) -> None:
        self.low = pygame.Surface((LOW_W, LOW_H))
        self._bg_dir = ASSETS_DIR / "backgrounds"
        self._static_backgrounds: dict[int, pygame.Surface | None] = {}

    def _load_static_background(self, stage_index: int) -> pygame.Surface | None:
        stage_index = max(0, min(9, stage_index))
        if stage_index in self._static_backgrounds:
            return self._static_backgrounds[stage_index]
        pattern = f"stage_{stage_index + 1:02d}_*.png"
        matches = sorted(self._bg_dir.glob(pattern)) if self._bg_dir.exists() else []
        image = None
        if matches:
            try:
                image = pygame.image.load(str(matches[0])).convert()
            except pygame.error:
                image = None
        self._static_backgrounds[stage_index] = image
        return image

    def palette(self, theme: str) -> ThemePalette:
        return PALETTES.get(theme, PALETTES["village"])

    def profile(self, stage_index: int) -> SceneProfile:
        return PROFILES[max(0, min(len(PROFILES) - 1, stage_index))]

    def draw_background(self, target: pygame.Surface, theme: str, camera_x: float, stage_index: int, elapsed: float) -> None:
        static_bg = self._load_static_background(stage_index)
        if static_bg is not None:
            scaled = pygame.transform.scale(static_bg, (SCREEN_WIDTH, SCREEN_HEIGHT))
            target.blit(scaled, (0, 0))
            return

        palette = self.palette(theme)
        profile = self.profile(stage_index)
        surface = self.low
        _band_gradient(surface, palette.sky_top, palette.sky_bottom, 12)

        if profile.stars:
            _stars(surface, 9000 + stage_index, elapsed)

        if profile.moon:
            pygame.draw.circle(surface, palette.ambient, (270, 24), 10)
            pygame.draw.circle(surface, palette.sky_top, (274, 21), 9)
        elif theme not in {"dungeon", "tower", "throne"}:
            pygame.draw.circle(surface, palette.accent, (266, 24), 12)

        if theme not in {"dungeon", "tower", "throne"}:
            cloud_offset = int(camera_x * 0.025 / PIXEL)
            for index in range(profile.cloudiness):
                x = (index * 73 - cloud_offset + stage_index * 17) % 390 - 35
                y = 12 + (index * 13 + stage_index * 5) % 38
                cloud_color = palette.ambient if not profile.rain else _mix(palette.ambient, palette.far, 0.55)
                _cloud(surface, x, y, cloud_color, 25 + (index % 3) * 5)

        far_offset = int(camera_x * 0.06 / PIXEL) % 110
        mid_offset = int(camera_x * 0.14 / PIXEL) % 85
        near_offset = int(camera_x * 0.25 / PIXEL) % 70

        if profile.kind in {"dungeon_halls", "arcane_tower", "ruined_throne"}:
            _interior_arches(surface, palette, camera_x, stage_index, elapsed)
            if profile.kind == "arcane_tower":
                for index in range(4):
                    x = index * 92 - int(camera_x * 0.05 / PIXEL) % 92
                    pygame.draw.rect(surface, (38, 48, 75), (x + 25, 18, 25, 42))
                    pygame.draw.polygon(surface, palette.accent, [(x + 28, 56), (x + 37, 25), (x + 47, 56)])
            elif profile.kind == "ruined_throne":
                pygame.draw.rect(surface, (77, 58, 70), (116, 52, 88, 78))
                pygame.draw.rect(surface, (37, 31, 42), (139, 77, 42, 53))
                pygame.draw.polygon(surface, palette.accent, [(160, 70), (147, 93), (173, 93)])
        else:
            _mountains(surface, far_offset, HORIZON - 17, palette.far, 106, 45, stage_index)
            _mountains(surface, mid_offset, HORIZON - 3, palette.mid, 76, 31, stage_index + 19)

            if profile.kind == "village_dawn":
                for index in range(-1, 7):
                    x = index * 61 - near_offset
                    _house(surface, x, HORIZON - 4, (113, 79, 54), (93, 46, 43), palette.accent, index % 2)
                _windmill(surface, 230 - int(camera_x * 0.20 / PIXEL) % 320, HORIZON - 4, (96, 69, 47), palette.ambient, elapsed * 40)
            elif profile.kind == "deep_forest":
                for layer, factor in ((palette.mid, 0.20), (palette.near, 0.29)):
                    offset = int(camera_x * factor / PIXEL) % 39
                    for index in range(-1, 10):
                        _tree(surface, index * 39 - offset, HORIZON - 2, (65, 48, 34), layer, palette.far, (index + stage_index) % 2)
                for index in range(3):
                    _dead_tree(surface, 50 + index * 110 - near_offset, HORIZON - 1, (52, 43, 35))
            elif profile.kind == "trenches_storm":
                pygame.draw.rect(surface, (66, 55, 45), (0, HORIZON - 14, LOW_W, 14))
                for x in range(-near_offset, LOW_W + 20, 18):
                    pygame.draw.line(surface, (47, 42, 38), (x, HORIZON - 14), (x + 9, HORIZON), 2)
                    pygame.draw.line(surface, (80, 65, 48), (x + 3, HORIZON - 19), (x + 3, HORIZON - 8), 2)
                for index in range(4):
                    _dead_tree(surface, 30 + index * 88 - near_offset, HORIZON - 2, (51, 45, 40))
            elif profile.kind == "great_bridge":
                for index in range(-1, 6):
                    _castle(surface, index * 83 - near_offset, HORIZON - 10, palette.near, palette.mid, palette.accent)
                pygame.draw.rect(surface, (49, 103, 137), (0, HORIZON - 7, LOW_W, 13))
                for index in range(-1, 6):
                    _bridge(surface, index * 78 - near_offset, HORIZON - 3, palette.ground_fill, palette.ground_dark)
            elif profile.kind == "siege_yard":
                for index in range(-1, 6):
                    _castle(surface, index * 78 - near_offset, HORIZON - 3, palette.near, palette.mid, palette.accent)
                for index in range(4):
                    x = 20 + index * 93 - int(camera_x * 0.30 / PIXEL) % 93
                    pygame.draw.line(surface, (50, 45, 42), (x, HORIZON - 3), (x + 22, HORIZON - 45), 3)
                    pygame.draw.line(surface, (50, 45, 42), (x + 22, HORIZON - 45), (x + 41, HORIZON - 45), 2)
            elif profile.kind == "sunset_road":
                for index in range(-1, 7):
                    x = index * 64 - near_offset
                    if index % 2:
                        _dead_tree(surface, x + 22, HORIZON - 2, (64, 49, 39))
                    else:
                        _house(surface, x, HORIZON - 4, (101, 73, 53), (77, 44, 42), palette.accent, 0)
                pygame.draw.rect(surface, (103, 78, 54), (0, HORIZON - 4, LOW_W, 4))
            elif profile.kind == "burning_walls":
                for index in range(-1, 6):
                    _castle(surface, index * 82 - near_offset, HORIZON - 2, palette.near, palette.mid, palette.accent)
                for index in range(7):
                    x = (index * 53 - near_offset) % 340
                    flame_y = HORIZON - 15 - (index % 3) * 7
                    pygame.draw.rect(surface, (177, 55, 36), (x, flame_y, 5, 12))
                    pygame.draw.rect(surface, palette.accent, (x + 1, flame_y - 4, 3, 8))

        # Fumaça distante, deterministicamente animada.
        smoke_color = _mix(palette.far, (145, 145, 151), 0.45)
        smoke_offset = int(camera_x * 0.04 / PIXEL)
        for index in range(profile.smoke):
            x = (index * 57 - smoke_offset + stage_index * 21) % 350 - 18
            y = 38 + (index * 19 + stage_index * 7) % 58
            drift = int(math.sin(elapsed * 0.55 + index) * 3)
            pygame.draw.rect(surface, smoke_color, (x + drift, y, 13, 5))
            pygame.draw.rect(surface, smoke_color, (x + 4 + drift, y - 5, 8, 8))
            pygame.draw.rect(surface, smoke_color, (x + 9 + drift, y - 9, 6, 6))

        if profile.rain:
            rain_offset = int(elapsed * 35) % 16
            rain_color = _mix(palette.ambient, (164, 187, 202), 0.55)
            for x in range(-20, LOW_W + 20, 17):
                y = (x * 7 + rain_offset * 9) % 105
                pygame.draw.line(surface, rain_color, (x, y), (x - 3, y + 8), 1)

        scaled = pygame.transform.scale(surface, (SCREEN_WIDTH, SCREEN_HEIGHT))
        target.blit(scaled, (0, 0))

    def draw_platform(self, target: pygame.Surface, world_rect: pygame.Rect, camera_x: float, theme: str, is_ground: bool) -> None:
        """Desenha chão contínuo ou plataforma com bordas estáveis e sem emendas."""
        palette = self.palette(theme)
        screen_rect = pygame.Rect(round(world_rect.x - camera_x), world_rect.y, world_rect.width, world_rect.height)
        viewport = pygame.Rect(-64, 0, SCREEN_WIDTH + 128, SCREEN_HEIGHT + 160)
        visible = screen_rect.clip(viewport)
        if visible.width <= 0 or visible.height <= 0:
            return

        stone_theme = theme in {"bridge", "yard", "dungeon", "walls", "tower", "throne"}
        wood_theme = not is_ground and theme in {"village", "forest", "trenches", "road"}

        if wood_theme:
            plank_h = min(16, visible.height)
            pygame.draw.rect(target, (106, 72, 44), (visible.x, screen_rect.y, visible.width, plank_h))
            pygame.draw.rect(target, (62, 42, 31), (visible.x, screen_rect.y + plank_h - 4, visible.width, 4))
            cell = 42
            first = ((max(world_rect.left, int(camera_x) - 64)) // cell) * cell
            for world_x in range(first, min(world_rect.right, int(camera_x) + SCREEN_WIDTH + 64), cell):
                x = round(world_x - camera_x)
                pygame.draw.line(target, (65, 43, 31), (x, screen_rect.y + 2), (x, screen_rect.y + plank_h - 3), 3)
                pygame.draw.circle(target, (181, 132, 73), (x + 8, screen_rect.y + 6), 2)
            pygame.draw.rect(target, palette.ground_dark, (visible.x, screen_rect.y + plank_h, visible.width, max(0, visible.height - plank_h)))
            for support_x in range(screen_rect.left + 24, screen_rect.right - 8, 92):
                if -20 <= support_x <= SCREEN_WIDTH + 20:
                    pygame.draw.rect(target, (74, 48, 33), (support_x, screen_rect.bottom - 2, 8, 44))
                    pygame.draw.line(target, (60, 40, 30), (support_x + 4, screen_rect.bottom + 7), (support_x + 30, screen_rect.bottom + 34), 5)
            return

        # Chão e plataformas de terra/pedra usam uma faixa superior limpa e corpo sólido.
        top_h = 18 if is_ground else 14
        pygame.draw.rect(target, palette.ground_fill, visible)
        pygame.draw.rect(target, palette.ground_top, (visible.x, screen_rect.y, visible.width, min(top_h, visible.height)))
        pygame.draw.rect(target, palette.ground_dark, (visible.x, screen_rect.y + top_h - 4, visible.width, 4))

        cell = 32 if is_ground else 28
        world_start = max(world_rect.left, int(camera_x) - 64)
        first = (world_start // cell) * cell
        top_limit = min(world_rect.right, int(camera_x) + SCREEN_WIDTH + 64)
        for world_x in range(first, top_limit, cell):
            x = round(world_x - camera_x)
            rng = random.Random(world_x * 17 + len(theme) * 101)
            if stone_theme:
                pygame.draw.line(target, palette.ground_dark, (x, screen_rect.y + 3), (x + cell - 4, screen_rect.y + 3), 2)
                pygame.draw.line(target, palette.ground_dark, (x + cell - 3, screen_rect.y + 2), (x + cell - 3, screen_rect.y + top_h - 3), 2)
                if rng.random() < 0.23:
                    pygame.draw.line(target, palette.ambient, (x + 8, screen_rect.y + 7), (x + 14, screen_rect.y + 10), 1)
            else:
                for tuft in range(2):
                    gx = x + 5 + tuft * 12 + rng.randrange(-2, 3)
                    gh = rng.choice((4, 5, 6))
                    pygame.draw.line(target, palette.ground_top, (gx, screen_rect.y + 1), (gx + rng.choice((-2, 0, 2)), screen_rect.y - gh), 2)
                if rng.random() < 0.16:
                    pygame.draw.circle(target, palette.accent, (x + rng.randrange(8, 25), screen_rect.y - 4), 2)

        # Textura interna discreta. Nunca repete tiles completos em toda a profundidade.
        row_h = 34
        y_start = screen_rect.y + top_h + 13
        y_end = min(screen_rect.bottom, SCREEN_HEIGHT + 80)
        for row, y in enumerate(range(y_start, y_end, row_h)):
            shift = (row % 2) * 19
            for world_x in range(first - shift, top_limit, 48):
                x = round(world_x - camera_x)
                if x < visible.left - 40 or x > visible.right + 20:
                    continue
                if stone_theme:
                    pygame.draw.rect(target, palette.ground_dark, (x, y, 37, 3))
                    pygame.draw.rect(target, _mix(palette.ground_fill, palette.ambient, 0.16), (x + 4, y - 7, 28, 3))
                    pygame.draw.line(target, palette.ground_dark, (x + 37, y - 8), (x + 37, y + 3), 2)
                else:
                    pygame.draw.rect(target, palette.ground_dark, (x + 4, y, 10, 4))
                    pygame.draw.rect(target, _mix(palette.ground_fill, palette.ground_top, 0.16), (x + 24, y - 8, 14, 4))

        if not is_ground:
            pygame.draw.rect(target, palette.ground_dark, (screen_rect.left, screen_rect.y, 5, min(visible.height, 28)))
            pygame.draw.rect(target, palette.ground_dark, (screen_rect.right - 5, screen_rect.y, 5, min(visible.height, 28)))

    def draw_ambient_overlay(self, target: pygame.Surface, theme: str, elapsed: float, stage_index: int = 0) -> None:
        profile = self.profile(stage_index)
        if theme in {"dungeon", "tower", "throne"}:
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            overlay.fill((28, 21, 44, 22 + int(5 * math.sin(elapsed * 0.7))))
            target.blit(overlay, (0, 0))
        elif theme == "walls":
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            overlay.fill((108, 37, 24, 15))
            target.blit(overlay, (0, 0))

        if profile.embers:
            rng = random.Random(731 + stage_index)
            for index in range(18):
                x = (rng.randrange(SCREEN_WIDTH) + int(elapsed * (12 + index % 5))) % SCREEN_WIDTH
                y = (rng.randrange(180, SCREEN_HEIGHT) - int(elapsed * (18 + index % 7))) % (SCREEN_HEIGHT - 100) + 80
                pygame.draw.rect(target, (241, 125 + index % 60, 52), (x, y, 3, 3))
