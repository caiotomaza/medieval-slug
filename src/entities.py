"""Entidades jogáveis e hostis de Medieval Slug."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Iterable

import pygame
import spritebank

from data import WEAPONS, WEAPON_ORDER
from settings import COLORS, GRAVITY, GROUND_Y, MAX_FALL_SPEED
from ui import draw_text

Vec2 = pygame.Vector2


def clamp(value: float, minimum: float, maximum: float) -> float:
    return max(minimum, min(maximum, value))


def sign(value: float) -> int:
    return -1 if value < 0 else 1


def draw_actor_shadow(surface: pygame.Surface, center_x: int, base_y: int, width: int, alpha: int = 70) -> None:
    """Sombra simples que ancora o sprite no chão sem poluir a cena."""
    shadow = pygame.Surface((max(12, width), 14), pygame.SRCALPHA)
    pygame.draw.ellipse(shadow, (10, 12, 16, alpha), shadow.get_rect())
    surface.blit(shadow, (center_x - shadow.get_width() // 2, base_y - 7))


def draw_enemy_flash(surface: pygame.Surface, center: tuple[int, int], size: int, intensity: float) -> None:
    intensity = clamp(intensity, 0.0, 1.0)
    if intensity <= 0:
        return
    radius = max(18, int(size * (0.45 + intensity * 0.42)))
    alpha = int(160 * intensity)
    flash = pygame.Surface((radius * 2 + 8, radius * 2 + 8), pygame.SRCALPHA)
    cx = flash.get_width() // 2
    cy = flash.get_height() // 2
    pygame.draw.circle(flash, (255, 244, 166, alpha), (cx, cy), radius)
    pygame.draw.circle(flash, (255, 255, 255, int(alpha * 0.78)), (cx, cy), max(7, radius // 3))
    arm = int(radius * 0.82)
    pygame.draw.rect(flash, (255, 255, 255, int(alpha * 0.80)), (cx - arm, cy - 3, arm * 2, 6))
    pygame.draw.rect(flash, (255, 230, 92, int(alpha * 0.72)), (cx - 3, cy - arm, 6, arm * 2))
    small = max(2, radius // 8)
    for ox, oy in ((-arm, -arm // 2), (arm - small, -arm // 3), (-arm // 2, arm - small), (arm // 2, arm // 2)):
        pygame.draw.rect(flash, (255, 255, 255, int(alpha * 0.66)), (cx + ox, cy + oy, small, small))
    surface.blit(flash, (center[0] - cx, center[1] - cy))


@dataclass
class DamageResult:
    killed: bool = False
    blocked: bool = False
    amount: float = 0.0
    shield_broken: bool = False


class Bullet:
    def __init__(
        self,
        pos: Vec2,
        velocity: Vec2,
        damage: float,
        friendly: bool,
        color: tuple[int, int, int],
        pierce: int = 0,
        ttl: float = 1.8,
        radius: int = 4,
        elemental: int = 0,
        explosive: bool = False,
    ) -> None:
        self.pos = Vec2(pos)
        self.prev_pos = Vec2(pos)
        self.velocity = Vec2(velocity)
        self.damage = damage
        self.friendly = friendly
        self.color = color
        self.pierce = pierce
        self.ttl = ttl
        self.radius = radius
        self.elemental = elemental
        self.explosive = explosive
        self.alive = True
        self.hit_ids: set[int] = set()

    @property
    def rect(self) -> pygame.Rect:
        return pygame.Rect(int(self.pos.x - self.radius), int(self.pos.y - self.radius), self.radius * 2, self.radius * 2)

    def update(self, dt: float) -> None:
        self.prev_pos.update(self.pos)
        self.pos += self.velocity * dt
        self.ttl -= dt
        if self.ttl <= 0:
            self.alive = False

    def draw(self, surface: pygame.Surface, camera_x: float) -> None:
        start = (int(self.prev_pos.x - camera_x), int(self.prev_pos.y))
        end = (int(self.pos.x - camera_x), int(self.pos.y))
        pygame.draw.line(surface, self.color, start, end, max(2, self.radius))
        pygame.draw.circle(surface, COLORS["white"], end, max(1, self.radius // 2))


class Particle:
    def __init__(
        self,
        pos: Vec2,
        color: tuple[int, int, int],
        velocity: Vec2 | None = None,
        life: float = 0.5,
        size: float = 5.0,
        gravity: float = 500.0,
    ) -> None:
        self.pos = Vec2(pos)
        self.velocity = Vec2(velocity or (random.uniform(-140, 140), random.uniform(-220, -30)))
        self.color = color
        self.life = life
        self.max_life = life
        self.size = size
        self.gravity = gravity
        self.alive = True

    def update(self, dt: float) -> None:
        self.velocity.y += self.gravity * dt
        self.pos += self.velocity * dt
        self.life -= dt
        if self.life <= 0:
            self.alive = False

    def draw(self, surface: pygame.Surface, camera_x: float) -> None:
        ratio = max(0.0, self.life / self.max_life)
        radius = max(1, int(self.size * ratio))
        alpha = max(25, min(230, int(230 * ratio)))
        particle = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
        pygame.draw.rect(particle, (*self.color, alpha), particle.get_rect(), border_radius=max(1, radius // 2))
        surface.blit(particle, (int(self.pos.x - camera_x - radius), int(self.pos.y - radius)))


class FloatingText:
    def __init__(self, text: str, pos: Vec2, color: tuple[int, int, int], life: float = 0.9) -> None:
        self.text = text
        self.pos = Vec2(pos)
        self.color = color
        self.life = life
        self.max_life = life
        self.alive = True

    def update(self, dt: float) -> None:
        self.pos.y -= 45 * dt
        self.life -= dt
        if self.life <= 0:
            self.alive = False

    def draw(self, surface: pygame.Surface, camera_x: float) -> None:
        draw_text(surface, self.text, (int(self.pos.x - camera_x), int(self.pos.y)), 22, self.color, align="center", bold=True)


class Pickup:
    COLORS_BY_KIND = {
        "ammo": COLORS["yellow"],
        "armor": COLORS["armor"],
        "health": COLORS["red"],
        "point": COLORS["purple"],
        "weapon": COLORS["orange"],
    }

    def __init__(self, x: float, y: float, kind: str, amount: int = 1, weapon_key: str | None = None) -> None:
        self.pos = Vec2(x, y)
        self.velocity = Vec2(random.uniform(-70, 70), -260)
        self.kind = kind
        self.amount = amount
        self.weapon_key = weapon_key
        size = (48, 34) if kind == "weapon" else (30, 30)
        self.rect = pygame.Rect(0, 0, *size)
        self.rect.center = (round(x), round(y))
        self.alive = True
        self.life = 18.0
        self.bob = random.random() * math.tau

    def update(self, dt: float, platforms: Iterable[pygame.Rect]) -> None:
        self.life -= dt
        if self.life <= 0:
            self.alive = False
            return
        self.velocity.y += GRAVITY * 0.55 * dt
        old_bottom = self.rect.bottom
        self.pos += self.velocity * dt
        self.rect.center = (round(self.pos.x), round(self.pos.y))
        for platform in platforms:
            if self.rect.colliderect(platform) and old_bottom <= platform.top + 12 and self.velocity.y >= 0:
                self.rect.bottom = platform.top
                self.pos.y = self.rect.centery
                self.velocity.y *= -0.18
                if abs(self.velocity.y) < 35:
                    self.velocity.y = 0
                break
        self.bob += dt * 4

    def draw(self, surface: pygame.Surface, camera_x: float) -> None:
        y_off = int(math.sin(self.bob) * 3)
        if self.kind == "weapon":
            weapon = WEAPONS.get(self.weapon_key or "", WEAPONS["glock"])
            color = weapon["color"]
            cx = self.rect.centerx - int(camera_x)
            cy = self.rect.centery + y_off
            glow = pygame.Surface((86, 58), pygame.SRCALPHA)
            pygame.draw.ellipse(glow, (*color, 46), glow.get_rect())
            surface.blit(glow, (cx - 43, cy - 29))
            pygame.draw.rect(surface, (35, 38, 44), (cx - 27, cy + 6, 54, 10), border_radius=3)
            pygame.draw.rect(surface, color, (cx - 23, cy - 5, 38, 8), border_radius=2)
            pygame.draw.rect(surface, COLORS["stone"], (cx - 4, cy + 2, 13, 15), border_radius=2)
            pygame.draw.rect(surface, COLORS["black"], (cx + 13, cy - 8, 16, 5), border_radius=2)
            pygame.draw.line(surface, COLORS["white"], (cx - 20, cy - 8), (cx + 22, cy - 8), 2)
            draw_text(surface, "ARMA", (cx, cy - 32), 15, COLORS["yellow"], align="center", bold=True)
            return
        names = {"ammo": "pickup_ammo", "armor": "pickup_shield", "health": "pickup_medkit", "point": "coin"}
        sprite = spritebank.single(names.get(self.kind, "coin"))
        if sprite is not None:
            spritebank.blit(surface, sprite, midbottom=(self.rect.centerx - int(camera_x), self.rect.bottom + y_off), scale=0.9)
            return
        rect = self.rect.move(-int(camera_x), y_off)
        pygame.draw.rect(surface, self.COLORS_BY_KIND[self.kind], rect, border_radius=4)


class Player:
    WIDTH = 42
    HEIGHT = 76
    CROUCH_HEIGHT = 48

    def __init__(self, x: float, upgrades: dict[str, int]) -> None:
        self.upgrades = upgrades
        self.pos = Vec2(x, GROUND_Y - self.HEIGHT)
        self.velocity = Vec2()
        self.rect = pygame.Rect(round(self.pos.x), round(self.pos.y), self.WIDTH, self.HEIGHT)
        self.on_ground = False
        self.crouching = False
        self.facing = 1
        self.aim = Vec2(1, 0)
        self.base_speed = 330.0
        self.jump_speed = 860.0
        self.max_health = 100 + 15 * upgrades.get("vitality", 0)
        self.max_armor = 100 + 20 * upgrades.get("armor", 0)
        self.health = float(self.max_health)
        self.armor = float(self.max_armor)
        self.invulnerable = 0.0
        self.flash = 0.0
        self.reloading = False
        self.reload_timer = 0.0
        self.fire_cooldown = 0.0
        self.melee_cooldown = 0.0
        self.melee_visual = 0.0
        self.selected_weapon = "glock"
        self.unlocked: list[str] = ["glock"]
        self.magazines = {key: WEAPONS[key]["mag_size"] for key in WEAPON_ORDER}
        self.reserves = {key: WEAPONS[key]["start_reserve"] for key in WEAPON_ORDER}
        self.score = 0
        self.kills = 0
        self.alive = True
        self.just_landed = False
        self.anim_time = 0.0
        self.death_time = 0.0
        self.recoil_visual = 0.0
        self.idle_seed = random.random() * math.tau

    def configure_for_stage(self, stage_number: int, refill: bool = True, grant_weapons: bool = True) -> str | None:
        newly_unlocked = None
        if grant_weapons:
            for key in WEAPON_ORDER:
                if WEAPONS[key]["unlock_stage"] <= stage_number and key not in self.unlocked:
                    self.unlock_weapon(key, equip=True, refill=False)
                    newly_unlocked = key
        if refill:
            self.health = min(self.max_health, self.health + self.max_health * 0.35)
            self.armor = min(self.max_armor, self.armor + self.max_armor * 0.45)
            for key in self.unlocked:
                self.magazines[key] = WEAPONS[key]["mag_size"]
                cap = WEAPONS[key]["reserve_cap"]
                if cap >= 0:
                    self.reserves[key] = max(self.reserves[key], int(cap * 0.45))
        return newly_unlocked

    @property
    def weapon(self) -> dict:
        return WEAPONS[self.selected_weapon]

    @property
    def center(self) -> Vec2:
        return Vec2(self.rect.center)

    def set_weapon(self, key: str) -> bool:
        if key not in self.unlocked:
            return False
        self.selected_weapon = key
        self.reloading = False
        self.reload_timer = 0
        return True

    def unlock_weapon(self, key: str, equip: bool = True, refill: bool = True) -> bool:
        if key not in WEAPONS:
            return False
        was_new = key not in self.unlocked
        if was_new:
            self.unlocked.append(key)
            self.unlocked.sort(key=WEAPON_ORDER.index)
        if refill:
            weapon = WEAPONS[key]
            self.magazines[key] = weapon["mag_size"]
            cap = weapon["reserve_cap"]
            if cap >= 0:
                self.reserves[key] = min(cap, max(self.reserves[key], weapon["start_reserve"]))
        if equip:
            self.set_weapon(key)
        return was_new

    def cycle_weapon(self, direction: int) -> None:
        if len(self.unlocked) <= 1:
            return
        index = self.unlocked.index(self.selected_weapon)
        self.set_weapon(self.unlocked[(index + direction) % len(self.unlocked)])

    def update(
        self,
        dt: float,
        move_x: float,
        aim_x: float,
        aim_y: float,
        jump_pressed: bool,
        crouch_held: bool,
        platforms: Iterable[pygame.Rect],
        stage_length: float,
    ) -> bool:
        if not self.alive:
            self.death_time += dt
            return False
        self.invulnerable = max(0.0, self.invulnerable - dt)
        self.flash = max(0.0, self.flash - dt)
        self.fire_cooldown = max(0.0, self.fire_cooldown - dt)
        self.melee_cooldown = max(0.0, self.melee_cooldown - dt)
        self.melee_visual = max(0.0, self.melee_visual - dt)
        self.recoil_visual = max(0.0, self.recoil_visual - dt)
        self.anim_time += dt
        self.just_landed = False

        if self.reloading:
            self.reload_timer -= dt
            if self.reload_timer <= 0:
                self.finish_reload()

        if abs(move_x) > 0.1:
            self.facing = sign(move_x)
        self.crouching = bool(crouch_held and self.on_ground)
        self._update_hitbox_height()

        if abs(aim_x) < 0.1:
            aim_x = self.facing
        raw_aim = Vec2(aim_x, aim_y)
        if raw_aim.length_squared() > 0.01:
            self.aim = raw_aim.normalize()
            if abs(self.aim.x) > 0.2:
                self.facing = sign(self.aim.x)

        speed = self.base_speed * self.weapon["move_mult"]
        if self.crouching:
            speed *= 0.35
        if self.reloading:
            speed *= 0.78
        self.velocity.x = move_x * speed

        jumped = False
        if jump_pressed and self.on_ground and not self.crouching:
            self.velocity.y = -self.jump_speed
            self.on_ground = False
            jumped = True

        self._move_and_collide(dt, platforms, stage_length)
        return jumped

    def _update_hitbox_height(self) -> None:
        target_height = self.CROUCH_HEIGHT if self.crouching else self.HEIGHT
        if self.rect.height != target_height:
            bottom = self.rect.bottom
            self.rect.height = target_height
            self.rect.bottom = bottom
            self.pos.y = self.rect.y

    def _move_and_collide(self, dt: float, platforms: Iterable[pygame.Rect], stage_length: float) -> None:
        platform_list = list(platforms)
        self.pos.x += self.velocity.x * dt
        self.rect.x = round(self.pos.x)
        for platform in platform_list:
            if self.rect.colliderect(platform):
                if self.velocity.x > 0:
                    self.rect.right = platform.left
                elif self.velocity.x < 0:
                    self.rect.left = platform.right
                self.pos.x = self.rect.x
        self.pos.x = clamp(self.pos.x, 0, stage_length - self.rect.width)
        self.rect.x = round(self.pos.x)

        previous_bottom = self.rect.bottom
        self.velocity.y = min(MAX_FALL_SPEED, self.velocity.y + GRAVITY * dt)
        self.pos.y += self.velocity.y * dt
        self.rect.y = round(self.pos.y)
        self.on_ground = False
        for platform in platform_list:
            if self.rect.colliderect(platform):
                if self.velocity.y > 0 and previous_bottom <= platform.top + 18:
                    self.rect.bottom = platform.top
                    self.pos.y = self.rect.y
                    if self.velocity.y > 500:
                        self.just_landed = True
                    self.velocity.y = 0
                    self.on_ground = True
                elif self.velocity.y < 0 and self.rect.top < platform.bottom:
                    self.rect.top = platform.bottom
                    self.pos.y = self.rect.y
                    self.velocity.y = 0
        if self.rect.top > 820:
            self.take_damage(999, bypass_armor=True)

    def begin_reload(self) -> bool:
        if self.reloading or not self.alive:
            return False
        weapon = self.weapon
        if self.magazines[self.selected_weapon] >= weapon["mag_size"]:
            return False
        reserve = self.reserves[self.selected_weapon]
        if reserve == 0:
            return False
        self.reloading = True
        self.reload_timer = weapon["reload_time"]
        return True

    def finish_reload(self) -> None:
        weapon = self.weapon
        key = self.selected_weapon
        needed = weapon["mag_size"] - self.magazines[key]
        reserve = self.reserves[key]
        if reserve < 0:
            loaded = needed
        else:
            loaded = min(needed, reserve)
            self.reserves[key] -= loaded
        self.magazines[key] += loaded
        self.reloading = False
        self.reload_timer = 0

    def try_shoot(self, pressed: bool, held: bool) -> list[Bullet]:
        if not self.alive or self.reloading or self.melee_visual > 0.12:
            return []
        weapon = self.weapon
        should_fire = held if weapon["automatic"] else pressed
        if not should_fire or self.fire_cooldown > 0:
            return []
        key = self.selected_weapon
        if self.magazines[key] <= 0:
            self.begin_reload()
            return []

        self.magazines[key] -= 1
        self.fire_cooldown = weapon["fire_interval"]
        self.recoil_visual = max(self.recoil_visual, 0.16 if weapon["automatic"] else 0.22)
        direction = Vec2(self.aim)
        if direction.length_squared() < 0.5:
            direction = Vec2(self.facing, 0)
        muzzle = self.center + direction * 34
        bullets: list[Bullet] = []
        spread_reduction = 1.0 - 0.18 * self.upgrades.get("recoil", 0)
        elemental = self.upgrades.get("elemental", 0)
        for _ in range(weapon["pellets"]):
            spread = random.uniform(-weapon["spread"], weapon["spread"]) * spread_reduction
            velocity = direction.rotate(spread) * weapon["bullet_speed"]
            damage = float(weapon["damage"])
            if elemental and random.random() < 0.07 * elemental:
                damage *= 1.5
            bullets.append(
                Bullet(
                    muzzle,
                    velocity,
                    damage,
                    True,
                    weapon["color"],
                    weapon["pierce"],
                    ttl=1.5 if key == "shotgun" else 2.0,
                    radius=5 if key == "shotgun" else 4,
                    elemental=elemental,
                )
            )
        if self.magazines[key] <= 0:
            self.begin_reload()
        return bullets

    def melee(self) -> tuple[pygame.Rect, float] | None:
        if self.melee_cooldown > 0 or self.reloading or not self.alive:
            return None
        self.melee_cooldown = 0.42
        self.melee_visual = 0.22
        rect = pygame.Rect(0, 0, 66, 54)
        rect.centery = self.rect.centery
        if self.facing > 0:
            rect.left = self.rect.right - 5
        else:
            rect.right = self.rect.left + 5
        return rect, 48.0

    def take_damage(self, amount: float, bypass_armor: bool = False) -> float:
        if self.invulnerable > 0 or not self.alive:
            return 0.0
        original = amount
        if not bypass_armor and self.armor > 0:
            absorbed = min(self.armor, amount)
            self.armor -= absorbed
            amount -= absorbed
        if amount > 0:
            self.health -= amount
        self.invulnerable = 0.55
        self.flash = 0.18
        if self.health <= 0:
            self.health = 0
            self.alive = False
            self.death_time = 0.0
        return original

    def collect(self, pickup: Pickup) -> str:
        if pickup.kind == "weapon":
            key = pickup.weapon_key if pickup.weapon_key in WEAPONS else "glock"
            was_new = self.unlock_weapon(key, equip=True, refill=True)
            weapon = WEAPONS[key]
            if was_new:
                return f"ARMA: {weapon['name']}"
            cap = weapon["reserve_cap"]
            if cap >= 0:
                self.reserves[key] = min(cap, self.reserves[key] + max(10, weapon["mag_size"]))
            self.magazines[key] = weapon["mag_size"]
            return f"{weapon['name']} PRONTA"
        if pickup.kind == "armor":
            self.armor = min(self.max_armor, self.armor + 25 * pickup.amount)
            return "+ COLETE"
        if pickup.kind == "health":
            self.health = min(self.max_health, self.health + 24 * pickup.amount)
            return "+ VIDA"
        if pickup.kind == "ammo":
            changed = False
            for key in self.unlocked:
                cap = WEAPONS[key]["reserve_cap"]
                if cap < 0:
                    continue
                before = self.reserves[key]
                gain = max(8, int(cap * 0.12 * pickup.amount))
                self.reserves[key] = min(cap, self.reserves[key] + gain)
                changed = changed or self.reserves[key] > before
            return "+ MUNIÇÃO" if changed else "MUNIÇÃO CHEIA"
        return "+ PONTO RÚNICO"

    def draw(self, surface: pygame.Surface, camera_x: float) -> None:
        sprite, flip = spritebank.player_sprite(self)
        if sprite is not None:
            x = int(self.rect.centerx - camera_x)
            y = self.rect.bottom
            if self.on_ground and self.alive:
                draw_actor_shadow(surface, x, y + 2, 48, 68)
            bob = 0
            scale_x = 1.0
            scale_y = 1.0
            if self.alive and self.on_ground and not self.crouching:
                if abs(self.velocity.x) > 45:
                    bob = int(math.sin(self.anim_time * 18.0) * 2)
                    scale_x += 0.018
                    scale_y -= 0.018
                else:
                    bob = int(math.sin(self.anim_time * 4.0 + self.idle_seed) * 2)
            if self.just_landed:
                scale_x += 0.10
                scale_y -= 0.08
            elif self.alive and not self.on_ground and self.velocity.y < -80:
                scale_x -= 0.04
                scale_y += 0.06
            recoil = min(1.0, self.recoil_visual / 0.22)
            recoil_x = int(-self.aim.x * recoil * 9)
            tint = COLORS["white"] if self.flash > 0.04 else None
            spritebank.blit(surface, sprite, midbottom=(x + recoil_x, y + bob), flip=flip, scale=(scale_x, scale_y), tint=tint)
            if self.reloading:
                ratio = 1 - self.reload_timer / max(0.001, self.weapon["reload_time"])
                pygame.draw.arc(surface, COLORS["yellow"], (x - 20, self.rect.y - 26, 40, 40), -math.pi / 2, -math.pi / 2 + ratio * math.tau, 5)
            return
        # Fallback minimal draw
        pygame.draw.rect(surface, (98, 132, 80), self.rect.move(-int(camera_x), 0), border_radius=6)



ENEMY_STATS = {
    "soldier": {"hp": 52, "speed": 95, "damage": 11, "score": 100, "fire": 1.25, "range": 620},
    "sniper": {"hp": 44, "speed": 0, "damage": 24, "score": 190, "fire": 2.25, "range": 1050},
    "shield": {"hp": 120, "speed": 58, "damage": 13, "score": 220, "fire": 1.45, "range": 520},
    "drone": {"hp": 65, "speed": 125, "damage": 12, "score": 180, "fire": 1.15, "range": 760},
    "juggernaut": {"hp": 260, "speed": 45, "damage": 18, "score": 420, "fire": 0.55, "range": 670},
    "tank": {"hp": 850, "speed": 28, "damage": 26, "score": 1800, "fire": 1.35, "range": 920},
    "helicopter": {"hp": 1050, "speed": 70, "damage": 23, "score": 2400, "fire": 0.72, "range": 1100},
    "super_tank": {"hp": 1900, "speed": 22, "damage": 30, "score": 6000, "fire": 0.82, "range": 1200},
}

class Enemy:
    def __init__(self, x: float, kind: str, stage_number: int, elite: bool = False) -> None:
        self.kind = kind
        stats = ENEMY_STATS[kind]
        scale = 1.0 + (stage_number - 1) * 0.055
        if elite:
            scale *= 1.35
        self.max_health = stats["hp"] * scale
        self.health = self.max_health
        self.speed = stats["speed"] * (1 + (stage_number - 1) * 0.018)
        self.damage = stats["damage"] * (1 + (stage_number - 1) * 0.035)
        self.score_value = int(stats["score"] * scale)
        self.fire_interval = max(0.26, stats["fire"] * (1 - (stage_number - 1) * 0.02))
        self.attack_range = stats["range"]
        self.elite = elite
        self.alive = True
        self.dead_processed = False
        self.facing = -1
        self.fire_timer = random.uniform(0.1, self.fire_interval)
        self.hit_flash = 0.0
        self.phase = 1
        self.hover_t = random.random() * math.tau
        self.lock_timer = 0.0
        self.last_damage_dir = 0
        self.anim_time = random.random() * 2.0
        self.death_time = 0.0
        self.recoil_visual = 0.0
        if kind == "shield":
            self.shield_hits = 3

        if kind == "drone":
            size = (58, 34)
            y = random.randint(235, 420)
        elif kind == "tank":
            size = (150, 84)
            y = GROUND_Y - size[1]
        elif kind == "helicopter":
            size = (180, 76)
            y = 185
        elif kind == "super_tank":
            size = (230, 124)
            y = GROUND_Y - size[1]
        elif kind == "juggernaut":
            size = (64, 92)
            y = GROUND_Y - size[1]
        else:
            size = (46, 76)
            y = GROUND_Y - size[1]
        self.pos = Vec2(x, y)
        self.velocity = Vec2()
        self.base_y = y
        self.rect = pygame.Rect(round(x), round(y), *size)

    @property
    def center(self) -> Vec2:
        return Vec2(self.rect.center)

    @property
    def is_boss(self) -> bool:
        return self.kind in {"tank", "helicopter", "super_tank"}

    def update(self, dt: float, player: Player, enemy_bullets: list[Bullet]) -> None:
        if not self.alive:
            return
        previous_pos = Vec2(self.pos)
        self.hit_flash = max(0.0, self.hit_flash - dt)
        self.recoil_visual = max(0.0, self.recoil_visual - dt)
        self.fire_timer -= dt
        self.hover_t += dt
        self.anim_time += dt
        delta = player.center - self.center
        distance = delta.length()
        if abs(delta.x) > 1:
            self.facing = sign(delta.x)

        if self.kind == "drone":
            target_x = player.pos.x + 260 * (-self.facing)
            self.pos.x += clamp(target_x - self.pos.x, -self.speed, self.speed) * dt
            target_y = clamp(player.rect.centery - 170 + math.sin(self.hover_t * 2) * 45, 180, 440)
            self.pos.y += clamp(target_y - self.pos.y, -self.speed, self.speed) * dt
            if distance < self.attack_range:
                self._try_fire(player, enemy_bullets, bullet_speed=520)
        elif self.kind == "sniper":
            if distance < self.attack_range:
                self._try_fire(player, enemy_bullets, bullet_speed=780, radius=5)
        elif self.kind == "helicopter":
            target_x = player.pos.x + 410 * (-self.facing)
            self.pos.x += clamp(target_x - self.pos.x, -self.speed, self.speed) * dt
            self.pos.y = self.base_y + math.sin(self.hover_t * 1.7) * 65
            if distance < self.attack_range:
                self._try_fire(player, enemy_bullets, bullet_speed=570, radius=6, spread=12)
                if random.random() < dt * 0.35:
                    enemy_bullets.append(Bullet(self.center, Vec2(random.uniform(-80, 80), 330), self.damage * 1.35, False, COLORS["orange"], ttl=3.0, radius=8, explosive=True))
        elif self.kind in {"tank", "super_tank"}:
            keep_distance = 470 if self.kind == "tank" else 540
            if abs(delta.x) > keep_distance:
                self.pos.x += self.facing * self.speed * dt
            if distance < self.attack_range:
                radius = 9 if self.kind == "super_tank" else 8
                self._try_fire(player, enemy_bullets, bullet_speed=470, radius=radius, spread=5, explosive=True)
                if self.kind == "super_tank" and self.health < self.max_health * 0.55:
                    self.phase = 2
                    if random.random() < dt * 1.1:
                        for angle in (-30, 0, 30):
                            direction = Vec2(self.facing, -0.45).normalize().rotate(angle)
                            enemy_bullets.append(Bullet(self.center + Vec2(0, -25), direction * 600, self.damage * 0.72, False, COLORS["red"], ttl=3.0, radius=6))
        else:
            desired = 360 if self.kind in {"soldier", "shield", "juggernaut"} else 450
            if abs(delta.x) > desired and abs(delta.x) < 950:
                self.pos.x += self.facing * self.speed * dt
            if distance < self.attack_range:
                if self.kind == "juggernaut":
                    self._try_fire(player, enemy_bullets, bullet_speed=560, spread=10)
                else:
                    self._try_fire(player, enemy_bullets, bullet_speed=610, spread=4)

        self.velocity = (self.pos - previous_pos) / max(dt, 0.0001)
        self.rect.topleft = (round(self.pos.x), round(self.pos.y))

    def _try_fire(
        self,
        player: Player,
        enemy_bullets: list[Bullet],
        bullet_speed: float,
        radius: int = 4,
        spread: float = 0,
        explosive: bool = False,
    ) -> None:
        if self.fire_timer > 0:
            return
        direction = player.center - self.center
        if direction.length_squared() == 0:
            return
        direction = direction.normalize().rotate(random.uniform(-spread, spread))
        origin = self.center + direction * max(22, self.rect.width * 0.25)
        enemy_bullets.append(
            Bullet(origin, direction * bullet_speed, self.damage, False, COLORS["red"], ttl=3.2, radius=radius, explosive=explosive)
        )
        self.recoil_visual = max(self.recoil_visual, 0.16)
        self.fire_timer = self.fire_interval

    def take_damage(self, damage: float, bullet_velocity: Vec2 | None = None) -> DamageResult:
        if not self.alive:
            return DamageResult()
        blocked = False
        shield_broken = False
        if self.kind == "shield" and bullet_velocity is not None:
            front_hit = sign(bullet_velocity.x) == -self.facing
            if front_hit:
                if getattr(self, "shield_hits", 3) > 0:
                    self.shield_hits -= 1
                    damage *= 0.22
                    blocked = True
                    if self.shield_hits <= 0:
                        shield_broken = True
        if self.kind == "juggernaut":
            damage *= 0.74
        self.health -= damage
        self.hit_flash = 0.18
        if bullet_velocity is not None:
            self.last_damage_dir = sign(bullet_velocity.x)
        killed = self.health <= 0
        if killed:
            self.health = 0
            self.alive = False
            self.death_time = 0.0
        return DamageResult(killed=killed, blocked=blocked, amount=damage, shield_broken=shield_broken)

    def draw(self, surface: pygame.Surface, camera_x: float) -> None:
        x = int(self.rect.centerx - camera_x)
        if not self.alive:
            duration = 0.75 if self.is_boss else 0.42
            intensity = max(0.0, 1.0 - self.death_time / duration)
            draw_enemy_flash(surface, (x, self.rect.centery), max(self.rect.width, self.rect.height), intensity)
            return

        sprite, flip, scale = spritebank.enemy_sprite(self)
        if sprite is not None:
            y = self.rect.bottom
            if self.kind not in {"drone", "helicopter"}:
                shadow_width = min(150, max(36, int(self.rect.width * 0.88)))
                draw_actor_shadow(surface, x, y + 2, shadow_width, 62 if not self.is_boss else 82)
            elif self.kind == "drone":
                draw_actor_shadow(surface, x, GROUND_Y + 3, 34, 34)
            elif self.kind == "helicopter":
                draw_actor_shadow(surface, x, GROUND_Y + 4, 90, 28)
            if self.kind == "drone":
                y = self.rect.centery + self.rect.height // 2
                hover = int(math.sin(self.hover_t * 4.5) * 2)
                tint = COLORS["white"] if self.hit_flash > 0.04 else None
                spritebank.blit(surface, sprite, center=(x, self.rect.centery + hover), flip=flip, scale=scale, tint=tint)
            elif self.kind == "helicopter":
                tint = COLORS["white"] if self.hit_flash > 0.04 else None
                recoil_x = int(-self.facing * min(1.0, self.recoil_visual / 0.16) * 8)
                spritebank.blit(surface, sprite, center=(x + recoil_x, self.rect.centery), flip=flip, scale=scale, tint=tint)
            else:
                moving = abs(self.velocity.x) > 12
                bob = int(math.sin(self.anim_time * 13.0) * 2) if moving and self.alive else 0
                recoil_x = int(-self.facing * min(1.0, self.recoil_visual / 0.16) * 7)
                stretch_x = 1.04 if moving and self.alive else 1.0
                stretch_y = 0.97 if moving and self.alive else 1.0
                if self.hit_flash > 0.04:
                    stretch_x += 0.04
                    stretch_y -= 0.03
                tint = COLORS["white"] if self.hit_flash > 0.04 else None
                spritebank.blit(surface, sprite, midbottom=(x + recoil_x, y + bob), flip=flip, scale=(scale * stretch_x, scale * stretch_y), tint=tint)
            if self.hit_flash > 0:
                draw_enemy_flash(surface, (x, self.rect.centery), max(self.rect.width, self.rect.height), self.hit_flash / 0.18)
            if self.is_boss or self.health < self.max_health:
                bar = pygame.Rect(int(self.rect.centerx - camera_x - self.rect.width * 0.45), self.rect.y - 14, int(self.rect.width * 0.9), 7)
                pygame.draw.rect(surface, COLORS["black"], bar)
                fill = bar.inflate(-2, -2)
                fill.width = int(fill.width * max(0, self.health / self.max_health))
                pygame.draw.rect(surface, COLORS["red"], fill)
            return
        pygame.draw.rect(surface, (68, 86, 62), self.rect.move(-int(camera_x), 0), border_radius=4)



class Hazard:
    def __init__(self, x: float, kind: str) -> None:
        self.kind = kind
        self.alive = True
        self.triggered = False
        self.timer = random.uniform(1.2, 2.4) if kind == "orbital" else 0.0
        self.cooldown = 0.0
        if kind == "mine":
            self.rect = pygame.Rect(round(x), GROUND_Y - 14, 34, 14)
        elif kind == "wire":
            self.rect = pygame.Rect(round(x), GROUND_Y - 34, 92, 34)
        else:
            self.rect = pygame.Rect(round(x), GROUND_Y - 220, 150, 220)

    def update(self, dt: float, player: Player) -> bool:
        """Retorna True quando há explosão/impacto visual."""
        self.cooldown = max(0.0, self.cooldown - dt)
        if self.kind == "mine":
            if not self.triggered and self.rect.inflate(18, 12).colliderect(player.rect):
                self.triggered = True
                player.take_damage(36)
                self.alive = False
                return True
        elif self.kind == "wire":
            if self.rect.colliderect(player.rect) and self.cooldown <= 0:
                player.take_damage(12)
                player.velocity.x *= 0.3
                self.cooldown = 0.65
                return True
        else:
            self.timer -= dt
            if self.timer <= 0:
                self.triggered = True
                if self.rect.colliderect(player.rect):
                    player.take_damage(42)
                self.timer = random.uniform(2.0, 3.1)
                return True
            if self.triggered and self.timer < 2.6:
                self.triggered = False
        return False

    def draw(self, surface: pygame.Surface, camera_x: float) -> None:
        rect = self.rect.move(-int(camera_x), 0)
        if self.kind == "mine":
            spritebank.blit(surface, spritebank.single("mine"), midbottom=(rect.centerx, rect.bottom + 4), scale=0.8)
        elif self.kind == "wire":
            spritebank.blit(surface, spritebank.single("barbed_wire"), midbottom=(rect.centerx, rect.bottom + 4), scale=0.85)
        else:
            if self.timer < 0.7:
                alpha = int(90 + 120 * (1 - self.timer / 0.7))
                beam = pygame.Surface(rect.size, pygame.SRCALPHA)
                beam.fill((255, 60, 45, alpha))
                surface.blit(beam, rect)
                pygame.draw.line(surface, COLORS["white"], (rect.centerx, rect.y), (rect.centerx, rect.bottom), 4)
            else:
                spritebank.blit(surface, spritebank.single("blue_flame"), midbottom=(rect.centerx, rect.bottom + 4), scale=0.5)


class Princess:
    def __init__(self, player: Player) -> None:
        self.pos = Vec2(player.pos.x - 90, GROUND_Y - 72)
        self.velocity = Vec2()
        self.rect = pygame.Rect(round(self.pos.x), round(self.pos.y), 42, 72)
        self.fire_timer = 0.0
        self.magic_timer = 4.0
        self.facing = 1
        self.shield_visual = 0.0
        self.anim_time = 0.0

    @property
    def center(self) -> Vec2:
        return Vec2(self.rect.center)

    def update(self, dt: float, player: Player, enemies: list[Enemy], bullets: list[Bullet]) -> str | None:
        previous_pos = Vec2(self.pos)
        self.fire_timer = max(0.0, self.fire_timer - dt)
        self.magic_timer -= dt
        self.shield_visual = max(0.0, self.shield_visual - dt)
        self.anim_time += dt
        target_x = player.pos.x - player.facing * 92
        self.pos.x += clamp(target_x - self.pos.x, -300, 300) * dt
        self.pos.y = GROUND_Y - self.rect.height
        self.velocity = (self.pos - previous_pos) / max(dt, 0.0001)
        self.rect.topleft = (round(self.pos.x), round(self.pos.y))

        living = [enemy for enemy in enemies if enemy.alive and abs(enemy.center.x - self.center.x) < 900]
        if living and self.fire_timer <= 0:
            target = min(living, key=lambda enemy: (enemy.center - self.center).length_squared())
            direction = target.center - self.center
            if direction.length_squared() > 0:
                direction = direction.normalize()
                self.facing = sign(direction.x)
                for spread in (-4, 0, 4):
                    bullets.append(Bullet(self.center + direction * 26, direction.rotate(spread) * 980, 12, True, COLORS["pink"], pierce=0, elemental=1))
                self.fire_timer = 0.46

        if self.magic_timer <= 0:
            self.magic_timer = random.uniform(8.0, 11.0)
            if player.health < player.max_health * 0.55:
                player.health = min(player.max_health, player.health + 18)
                return "Lyra conjurou Cura de Campo"
            player.armor = min(player.max_armor, player.armor + 20)
            self.shield_visual = 1.0
            return "Lyra reforçou o escudo rúnico"
        return None

    def draw(self, surface: pygame.Surface, camera_x: float) -> None:
        sprite, flip = spritebank.princess_sprite(self)
        if sprite is not None:
            x = int(self.rect.centerx - camera_x)
            draw_actor_shadow(surface, x, self.rect.bottom + 2, 42, 58)
            moving = abs(self.velocity.x) > 18
            bob = int(math.sin(self.anim_time * (14.0 if moving else 4.2)) * (2 if moving else 1))
            stretch = (1.03, 0.98) if moving else (1.0, 1.0)
            tint = COLORS["armor"] if self.shield_visual > 0.65 else None
            spritebank.blit(surface, sprite, midbottom=(x, self.rect.bottom + bob), flip=flip, scale=stretch, tint=tint)
        else:
            pygame.draw.rect(surface, (103, 55, 135), self.rect.move(-int(camera_x), 0), border_radius=6)
        if self.shield_visual > 0:
            rect = self.rect.move(-int(camera_x), 0)
            pygame.draw.circle(surface, COLORS["armor"], rect.center, 47, 3)
            pygame.draw.circle(surface, COLORS["pink"], rect.center, 32, 1)
