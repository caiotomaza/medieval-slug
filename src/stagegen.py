"""Layouts determinísticos para as dez fases.

Os layouts são deliberadamente simples: chão contínuo, plataformas legíveis e
cenografia com espaçamento mínimo. A prioridade é manter combate e movimento
claros, sem objetos cobrindo o jogador ou hazards surgindo em locais confusos.
"""
from __future__ import annotations

from dataclasses import dataclass
import random

import pygame

from settings import GROUND_Y


@dataclass(frozen=True)
class Decoration:
    x: int
    name: str
    scale: float = 1.0
    layer: str = "back"  # back | front
    y_offset: int = 0
    mirror: bool = False


# Cada entrada: (posição relativa dentro do setor, altura, largura).
# As fases usam composições distintas, mas todas respeitam o alcance do salto.
STAGE_PLATFORM_PATTERNS: tuple[tuple[tuple[int, int, int], ...], ...] = (
    ((680, 500, 230), (1320, 458, 280), (2050, 505, 210), (2780, 452, 290), (3650, 495, 240)),
    ((620, 485, 250), (1230, 425, 230), (1880, 485, 300), (2650, 430, 240), (3420, 492, 270), (4220, 440, 220)),
    ((760, 510, 210), (1480, 470, 260), (2230, 510, 190), (2940, 458, 270), (3820, 505, 220), (4540, 465, 240)),
    ((640, 485, 270), (1280, 430, 300), (2030, 480, 240), (2730, 422, 310), (3600, 475, 260), (4480, 420, 290)),
    ((820, 505, 220), (1570, 450, 260), (2360, 500, 230), (3150, 452, 270), (4020, 495, 240)),
    ((690, 505, 240), (1370, 455, 280), (2150, 510, 210), (2880, 448, 290), (3750, 500, 230), (4650, 450, 260)),
    ((580, 492, 270), (1190, 430, 250), (1880, 490, 290), (2580, 425, 250), (3290, 485, 280), (4160, 430, 240)),
    ((650, 480, 270), (1320, 415, 300), (2100, 475, 250), (2820, 405, 310), (3700, 470, 270), (4710, 415, 280)),
    ((570, 505, 235), (1110, 445, 235), (1690, 382, 230), (2310, 455, 250), (2960, 392, 235), (3650, 470, 260), (4450, 410, 240)),
    ((650, 500, 260), (1320, 438, 280), (2070, 492, 260), (2780, 430, 300), (3600, 485, 250), (4280, 425, 270)),
)


STAGE_PROP_POOLS: tuple[tuple[str, ...], ...] = (
    ("cart", "barrel", "crate", "bench", "well", "tree", "banner_purple"),
    ("tree", "pine", "dead_tree", "crate", "barrel", "torch"),
    ("crate", "barrel", "barbed_wire", "dead_tree", "torch", "banner_purple"),
    ("torch", "banner_purple", "crate", "barrel", "bench"),
    ("crate", "barrel", "cart", "banner_purple", "torch", "bench"),
    ("cart", "crate", "barrel", "dead_tree", "tree", "bench"),
    ("torch", "blue_flame", "crate", "barrel", "banner_purple"),
    ("banner_purple", "torch", "crate", "barrel", "blue_flame"),
    ("blue_flame", "torch", "banner_purple", "crate", "barrel"),
    ("banner_purple", "blue_flame", "torch", "crate", "barrel"),
)

PROP_SCALE: dict[str, float] = {
    "cart": 0.70,
    "barrel": 0.68,
    "crate": 0.66,
    "bench": 0.72,
    "well": 0.72,
    "tree": 0.76,
    "pine": 0.78,
    "dead_tree": 0.76,
    "banner_purple": 0.68,
    "torch": 0.70,
    "blue_flame": 0.62,
    "barbed_wire": 0.70,
}

BACK_ONLY = {"tree", "pine", "dead_tree", "banner_purple", "torch", "blue_flame", "well"}
FRONT_ALLOWED = {"crate", "barrel", "bench", "cart"}


def build_platforms(stage_length: int, theme: str, stage_index: int) -> list[pygame.Rect]:
    del theme  # o índice define o layout; o tema é usado somente na renderização.
    index = max(0, min(9, stage_index))
    platforms = [pygame.Rect(-500, GROUND_Y, stage_length + 1000, 300)]
    pattern = STAGE_PLATFORM_PATTERNS[index]

    for item_index, (x, y, width) in enumerate(pattern):
        if x > stage_length - 480:
            continue
        # Variação pequena e determinística. Não altera a dificuldade do salto.
        shift = ((index * 31 + item_index * 47) % 43) - 21
        platforms.append(pygame.Rect(x + shift, y, width, 28))

    # Fases longas recebem uma segunda composição deslocada, sem sobreposição.
    if stage_length > 5600:
        extra_start = 4700
        for item_index, (_, y, width) in enumerate(pattern[:2]):
            x = extra_start + item_index * 620
            if x < stage_length - 420:
                platforms.append(pygame.Rect(x, y - 12 + item_index * 18, min(width, 260), 28))

    return sorted(platforms, key=lambda rect: (rect.y, rect.x))


def _decoration_offset(name: str, stage_index: int) -> int:
    if name == "banner_purple":
        return -22
    if name in {"torch", "blue_flame"} and stage_index >= 6:
        return -44
    return 0


def build_decorations(stage_length: int, theme: str, stage_index: int) -> list[Decoration]:
    del theme
    index = max(0, min(9, stage_index))
    rng = random.Random(42000 + index * 977)
    pool = STAGE_PROP_POOLS[index]
    decorations: list[Decoration] = []

    # Elementos de fundo: espaçados e nunca gigantes demais.
    cursor = 260
    while cursor < stage_length - 320:
        cursor += rng.randint(330, 500)
        name = rng.choice(pool)
        layer = "back"
        if name in FRONT_ALLOWED and rng.random() < 0.24:
            layer = "front"
        if name in BACK_ONLY:
            layer = "back"
        decorations.append(
            Decoration(
                x=cursor + rng.randint(-45, 45),
                name=name,
                scale=PROP_SCALE.get(name, 0.68) * rng.uniform(0.94, 1.05),
                layer=layer,
                y_offset=_decoration_offset(name, index),
                mirror=bool(rng.getrandbits(1)),
            )
        )

    # Pequenos agrupamentos criam identidade sem encher a tela.
    group_positions = (900, 2450, 4050)
    for group_index, base_x in enumerate(group_positions):
        if base_x >= stage_length - 300:
            continue
        first = rng.choice(tuple(name for name in pool if name not in {"tree", "pine", "dead_tree"}))
        second = rng.choice(("crate", "barrel"))
        decorations.append(Decoration(base_x, first, PROP_SCALE.get(first, 0.68), "back", _decoration_offset(first, index), group_index % 2 == 0))
        decorations.append(Decoration(base_x + 76, second, PROP_SCALE[second] * 0.94, "front" if group_index == 1 else "back", 0, False))

    # Um marco visual específico por fase.
    landmarks: tuple[tuple[str, int, float, int], ...] = (
        ("well", 620, 0.82, 0),
        ("dead_tree", 720, 0.88, 0),
        ("barbed_wire", 820, 0.82, 0),
        ("banner_purple", 660, 0.82, -24),
        ("cart", 720, 0.82, 0),
        ("cart", 680, 0.80, 0),
        ("blue_flame", 590, 0.72, -44),
        ("banner_purple", 630, 0.82, -25),
        ("blue_flame", 650, 0.74, -44),
        ("banner_purple", 600, 0.86, -26),
    )
    name, x, scale, y_offset = landmarks[index]
    decorations.append(Decoration(x, name, scale, "back", y_offset, False))

    # Remove objetos quase sobrepostos, mantendo os marcos.
    decorations.sort(key=lambda item: (item.layer, item.x))
    filtered: list[Decoration] = []
    last_by_layer = {"back": -9999, "front": -9999}
    for item in decorations:
        min_gap = 56 if item.layer == "back" else 92
        if item.x - last_by_layer[item.layer] < min_gap and item.x not in {landmarks[index][1]}:
            continue
        filtered.append(item)
        last_by_layer[item.layer] = item.x
    return sorted(filtered, key=lambda item: item.x)
