"""Carregamento e seleção estável de sprites animados.

As imagens extraídas das folhas possuem dimensões diferentes. Antes de usar,
cada conjunto é normalizado em um canvas comum alinhado pelo centro inferior.
Isso remove o tremor visual entre frames e torna as animações previsíveis.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pygame

from paths import ASSETS_DIR

ROOT = ASSETS_DIR / "pixel_sprites"

_loaded = False
cache: dict[str, dict[str, Any]] = {
    "player": {},
    "princess": {},
    "enemies": {},
    "world": {},
}

PLAYER_KEYS = (
    "idle", "run", "jump", "crouch", "aim_up", "aim_diag_up",
    "aim_fwd", "aim_diag_down", "shoot", "reload", "melee", "hurt", "death",
)
PRINCESS_KEYS = ("idle", "run", "shoot", "cast", "hurt")
ENEMY_KEYS = (
    "soldier_idle", "soldier_move", "soldier_attack", "soldier_hurt",
    "sniper_idle", "sniper_attack", "sniper_hurt",
    "shield_idle", "shield_move", "shield_attack", "shield_hurt",
    "drone_idle", "drone_attack", "drone_hurt",
    "jug_idle", "jug_attack", "jug_hurt",
    "tank_idle", "tank_move", "tank_fire", "tank_hurt",
    "heli_idle", "heli_attack", "heli_hurt",
    "super_idle", "super_fire", "super_hurt",
)


def _load_sequence(folder: Path, prefix: str) -> list[pygame.Surface]:
    files = sorted(
        folder.glob(f"{prefix}_*.png"),
        key=lambda path: int(path.stem.rsplit("_", 1)[1]) if path.stem.rsplit("_", 1)[1].isdigit() else path.stem,
    )
    frames: list[pygame.Surface] = []
    for path in files:
        try:
            frames.append(pygame.image.load(str(path)).convert_alpha())
        except pygame.error:
            continue
    return frames


def _normalized(frames: list[pygame.Surface], canvas: tuple[int, int]) -> list[pygame.Surface]:
    out: list[pygame.Surface] = []
    width, height = canvas
    for frame in frames:
        image = pygame.Surface(canvas, pygame.SRCALPHA)
        rect = frame.get_rect()
        rect.midbottom = (width // 2, height - 2)
        image.blit(frame, rect)
        out.append(image)
    return out


def _canvas_for(groups: list[list[pygame.Surface]], padding: int = 6) -> tuple[int, int]:
    all_frames = [frame for frames in groups for frame in frames]
    if not all_frames:
        return (8, 8)
    return (
        max(frame.get_width() for frame in all_frames) + padding,
        max(frame.get_height() for frame in all_frames) + padding,
    )


def _normalize_actor(raw: dict[str, list[pygame.Surface]], keys: tuple[str, ...], padding: int = 6) -> dict[str, list[pygame.Surface]]:
    canvas = _canvas_for([raw.get(key, []) for key in keys], padding)
    return {key: _normalized(raw.get(key, []), canvas) for key in keys}


def ensure_loaded() -> None:
    global _loaded
    if _loaded:
        return

    player_raw = {key: _load_sequence(ROOT / "player", key) for key in PLAYER_KEYS}
    cache["player"].update(_normalize_actor(player_raw, PLAYER_KEYS, 8))

    princess_raw = {key: _load_sequence(ROOT / "princess", key) for key in PRINCESS_KEYS}
    cache["princess"].update(_normalize_actor(princess_raw, PRINCESS_KEYS, 8))

    enemy_raw = {key: _load_sequence(ROOT / "enemies", key) for key in ENEMY_KEYS}
    actor_groups = {
        "soldier": tuple(key for key in ENEMY_KEYS if key.startswith("soldier_")),
        "sniper": tuple(key for key in ENEMY_KEYS if key.startswith("sniper_")),
        "shield": tuple(key for key in ENEMY_KEYS if key.startswith("shield_")),
        "drone": tuple(key for key in ENEMY_KEYS if key.startswith("drone_")),
        "jug": tuple(key for key in ENEMY_KEYS if key.startswith("jug_")),
        "tank": tuple(key for key in ENEMY_KEYS if key.startswith("tank_")),
        "heli": tuple(key for key in ENEMY_KEYS if key.startswith("heli_")),
        "super": tuple(key for key in ENEMY_KEYS if key.startswith("super_")),
    }
    for keys in actor_groups.values():
        cache["enemies"].update(_normalize_actor(enemy_raw, keys, 6))

    world_folder = ROOT / "world"
    if world_folder.exists():
        for path in world_folder.glob("*.png"):
            try:
                cache["world"][path.stem] = pygame.image.load(str(path)).convert_alpha()
            except pygame.error:
                continue
    _loaded = True


def seq(name: str, group: str) -> list[pygame.Surface]:
    ensure_loaded()
    value = cache.get(group, {}).get(name, [])
    return value if isinstance(value, list) else []


def single(name: str) -> pygame.Surface | None:
    ensure_loaded()
    value = cache["world"].get(name)
    return value if isinstance(value, pygame.Surface) else None


def anim_frame(frames: list[pygame.Surface], t: float, fps: float = 8.0, *, loop: bool = True) -> pygame.Surface | None:
    if not frames:
        return None
    raw = max(0, int(max(0.0, t) * fps))
    index = raw % len(frames) if loop else min(len(frames) - 1, raw)
    return frames[index]


def progress_frame(frames: list[pygame.Surface], progress: float) -> pygame.Surface | None:
    if not frames:
        return None
    progress = max(0.0, min(1.0, progress))
    index = min(len(frames) - 1, int(progress * len(frames)))
    return frames[index]


def blit(
    surface: pygame.Surface,
    sprite: pygame.Surface | None,
    *,
    midbottom: tuple[int, int] | None = None,
    center: tuple[int, int] | None = None,
    flip: bool = False,
    scale: float | tuple[float, float] = 1.0,
    tint: tuple[int, int, int] | None = None,
    alpha: int | None = None,
) -> None:
    if sprite is None:
        return
    image = sprite
    if flip:
        image = pygame.transform.flip(image, True, False)
    if isinstance(scale, tuple):
        scale_x, scale_y = scale
    else:
        scale_x = scale_y = scale
    if scale_x != 1.0 or scale_y != 1.0:
        size = (max(1, round(image.get_width() * scale_x)), max(1, round(image.get_height() * scale_y)))
        image = pygame.transform.scale(image, size)
    if tint is not None or alpha is not None:
        image = image.copy()
        if tint is not None:
            image.fill((*tint, 0), special_flags=pygame.BLEND_RGBA_ADD)
        if alpha is not None:
            image.set_alpha(max(0, min(255, alpha)))
    rect = image.get_rect()
    if midbottom is not None:
        rect.midbottom = midbottom
    elif center is not None:
        rect.center = center
    surface.blit(image, rect)


def _player_aim_key(player: Any) -> str:
    if player.aim.y < -0.78:
        return "aim_up"
    if player.aim.y < -0.22:
        return "aim_diag_up"
    if player.aim.y > 0.30:
        return "aim_diag_down"
    return "aim_fwd"


def player_sprite(player: Any) -> tuple[pygame.Surface | None, bool]:
    """Seleciona o frame sem misturar estados incompatíveis.

    O tiro horizontal usa a sequência de disparo. Tiros verticais e diagonais
    preservam a pose de mira correta, evitando o antigo efeito em que a bala
    seguia o mouse enquanto o sprite apontava para frente.
    """
    ensure_loaded()
    flip = player.facing < 0
    if not player.alive:
        return anim_frame(seq("death", "player"), getattr(player, "death_time", 0.0), 6.5, loop=False), flip
    if player.flash > 0.01:
        progress = 1.0 - player.flash / 0.18
        return progress_frame(seq("hurt", "player"), progress), flip
    if player.melee_visual > 0:
        progress = 1.0 - player.melee_visual / 0.22
        return progress_frame(seq("melee", "player"), progress), flip
    if player.reloading:
        duration = max(0.001, player.weapon["reload_time"])
        progress = 1.0 - player.reload_timer / duration
        return progress_frame(seq("reload", "player"), progress), flip

    aim_key = _player_aim_key(player)
    recoil_duration = 0.16 if player.weapon["automatic"] else 0.22
    if player.recoil_visual > 0 and aim_key == "aim_fwd":
        progress = 1.0 - player.recoil_visual / recoil_duration
        return progress_frame(seq("shoot", "player"), progress), flip

    if player.crouching:
        frames = seq("crouch", "player")
        return anim_frame(frames, player.anim_time, 5.8), flip

    if not player.on_ground:
        frames = seq("jump", "player")
        if not frames:
            return None, flip
        if player.velocity.y < -360:
            index = 0
        elif player.velocity.y < -80:
            index = min(1, len(frames) - 1)
        elif player.velocity.y < 220:
            index = len(frames) // 2
        else:
            index = len(frames) - 1
        return frames[index], flip

    moving = abs(player.velocity.x) > 45
    if moving and aim_key == "aim_fwd":
        return anim_frame(seq("run", "player"), player.anim_time, 14.5), flip
    if moving:
        # As folhas não possuem pernas separadas para todas as direções.
        # Alternar lentamente as poses de mira mantém movimento sem tremer.
        return anim_frame(seq(aim_key, "player"), player.anim_time, 7.0), flip

    # Em repouso, mira livre permanece visualmente coerente com o cursor.
    return anim_frame(seq(aim_key, "player"), player.anim_time, 4.2), flip

def princess_sprite(princess: Any) -> tuple[pygame.Surface | None, bool]:
    ensure_loaded()
    flip = princess.facing < 0
    if princess.shield_visual > 0.05:
        progress = 1.0 - princess.shield_visual / 1.0
        return progress_frame(seq("cast", "princess"), progress), flip
    if princess.fire_timer > 0.18:
        progress = 1.0 - princess.fire_timer / 0.46
        return progress_frame(seq("shoot", "princess"), progress), flip
    if abs(getattr(princess, "velocity", pygame.Vector2()).x) > 18:
        return anim_frame(seq("run", "princess"), princess.anim_time, 13.0), flip
    return anim_frame(seq("idle", "princess"), princess.anim_time, 5.8), flip


def enemy_sprite(enemy: Any) -> tuple[pygame.Surface | None, bool, float]:
    ensure_loaded()
    flip = enemy.facing < 0
    base_map = {
        "soldier": "soldier",
        "sniper": "sniper",
        "shield": "shield",
        "drone": "drone",
        "juggernaut": "jug",
        "tank": "tank",
        "helicopter": "heli",
        "super_tank": "super",
    }
    base = base_map.get(enemy.kind, "soldier")
    scale = {
        "drone": 0.88,
        "juggernaut": 1.08,
        "tank": 1.08,
        "helicopter": 1.02,
        "super_tank": 1.15,
    }.get(enemy.kind, 1.0)

    if not enemy.alive:
        return None, flip, scale

    if enemy.hit_flash > 0.01:
        key = {
            "drone": "drone_hurt",
            "juggernaut": "jug_hurt",
            "tank": "tank_hurt",
            "helicopter": "heli_hurt",
            "super_tank": "super_hurt",
        }.get(enemy.kind, f"{base}_hurt")
        return progress_frame(seq(key, "enemies"), 1.0 - enemy.hit_flash / 0.12), flip, scale

    moving = abs(getattr(enemy, "velocity", pygame.Vector2()).x) > 12
    attack_window = 0.16
    attacking = enemy.recoil_visual > 0

    if enemy.kind == "drone":
        key = "drone_attack" if attacking else "drone_idle"
    elif enemy.kind == "juggernaut":
        key = "jug_attack" if attacking else "jug_idle"
    elif enemy.kind == "tank":
        key = "tank_fire" if attacking else ("tank_move" if moving else "tank_idle")
    elif enemy.kind == "helicopter":
        key = "heli_attack" if attacking else "heli_idle"
    elif enemy.kind == "super_tank":
        key = "super_fire" if attacking else "super_idle"
    elif enemy.kind == "sniper":
        key = "sniper_attack" if attacking else "sniper_idle"
    elif enemy.kind == "shield":
        key = "shield_attack" if attacking else ("shield_move" if moving else "shield_idle")
    else:
        key = "soldier_attack" if attacking else ("soldier_move" if moving else "soldier_idle")

    frames = seq(key, "enemies")
    if attacking:
        progress = 1.0 - enemy.recoil_visual / attack_window
        return progress_frame(frames, progress), flip, scale
    fps = 12.0 if moving else 5.4
    return anim_frame(frames, enemy.anim_time, fps), flip, scale
