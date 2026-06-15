"""Loop, estados, geração de fases e apresentação de Medieval Slug."""

from __future__ import annotations

import math
import random

import pygame
import spritebank

from audio import AudioManager
from data import STAGES, STORY_ENDING, UPGRADES, WEAPONS, WEAPON_ORDER
from entities import Bullet, Enemy, FloatingText, Hazard, Particle, Pickup, Player, Princess, Vec2
from savegame import load_save, write_save
from settings import COLORS, FPS, GROUND_Y, SCREEN_HEIGHT, SCREEN_WIDTH, TITLE, VERSION
from ui import FONTS, draw_bar, draw_panel, draw_scanlines, draw_text, draw_wrapped_text
from stagegen import Decoration, build_decorations, build_platforms
from visuals import SceneRenderer
from paths import ASSETS_DIR

QUICK_WEAPON_ORDER = WEAPON_ORDER[:5]
STICK_DEADZONE = 0.22
TRIGGER_DEADZONE = 0.35


class Game:
    def __init__(self, headless: bool = False) -> None:
        pygame.init()
        pygame.font.init()
        flags = 0
        if not headless:
            flags = pygame.SCALED
        try:
            self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), flags)
        except pygame.error:
            self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption(f"{TITLE} v{VERSION}")
        icon_path = ASSETS_DIR / "icon.png"
        if icon_path.exists():
            try:
                pygame.display.set_icon(pygame.image.load(str(icon_path)))
            except pygame.error:
                pass
        self.clock = pygame.time.Clock()
        self.running = True
        self.fullscreen = False
        self.save = load_save()
        self.audio = AudioManager(bool(self.save["settings"].get("sfx", True)))
        self.state = "menu"
        self.previous_state = "menu"
        self.menu_index = 0
        self.stage_select_index = max(0, int(self.save["highest_stage"]) - 1)
        self.help_page = 0
        self.diary_index = 0
        self.pause_index = 0
        self.menu_time = 0.0
        self.message = ""
        self.message_timer = 0.0
        self.intro_timer = 0.0
        self.stage_end_timer = 0.0
        self.game_over_timer = 0.0
        self.victory_time = 0.0
        self.screen_shake = 0.0
        self.shake_strength = 0.0
        self.stage_index = 0
        self.stage: dict = STAGES[0]
        self.stage_length = 0
        self.camera_x = 0.0
        self.player: Player | None = None
        self.princess: Princess | None = None
        self.enemies: list[Enemy] = []
        self.player_bullets: list[Bullet] = []
        self.enemy_bullets: list[Bullet] = []
        self.pickups: list[Pickup] = []
        self.particles: list[Particle] = []
        self.floating_texts: list[FloatingText] = []
        self.hazards: list[Hazard] = []
        self.platforms: list[pygame.Rect] = []
        self.decorations: list[Decoration] = []
        self.scene_renderer = SceneRenderer()
        self.boss: Enemy | None = None
        self.stage_complete = False
        self.session_score = 0
        self.total_kills = 0
        self._pressed: set[str] = set()
        self._mouse_pressed: set[int] = set()
        self._nav_ready_at = 0
        self.joysticks: list[pygame.joystick.Joystick] = []
        self._init_joysticks()
        self.audio.play_music("menu_theme", 0.25)

    def _init_joysticks(self) -> None:
        pygame.joystick.init()
        self.joysticks.clear()
        for index in range(pygame.joystick.get_count()):
            try:
                joystick = pygame.joystick.Joystick(index)
                joystick.init()
                self.joysticks.append(joystick)
            except pygame.error:
                continue

    def run(self, max_frames: int | None = None) -> None:
        frames = 0
        while self.running:
            dt = min(0.033, self.clock.tick(FPS) / 1000.0)
            self._pressed.clear()
            self._mouse_pressed.clear()
            self._handle_events()
            self.update(dt)
            self.draw()
            pygame.display.flip()
            frames += 1
            if max_frames is not None and frames >= max_frames:
                break
        pygame.quit()

    def _handle_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_F11:
                    self._toggle_fullscreen()
                    continue
                mapping = {
                    pygame.K_RETURN: "confirm",
                    pygame.K_KP_ENTER: "confirm",
                    pygame.K_ESCAPE: "escape",
                    pygame.K_UP: "up",
                    pygame.K_w: "up",
                    pygame.K_DOWN: "down",
                    pygame.K_s: "down",
                    pygame.K_LEFT: "left",
                    pygame.K_a: "left",
                    pygame.K_RIGHT: "right",
                    pygame.K_d: "right",
                    pygame.K_SPACE: "jump",
                    pygame.K_j: "shoot",
                    pygame.K_r: "reload",
                    pygame.K_k: "melee",
                    pygame.K_q: "prev_weapon",
                    pygame.K_e: "next_weapon",
                    pygame.K_p: "pause",
                }
                action = mapping.get(event.key)
                if action:
                    self._pressed.add(action)
                if pygame.K_1 <= event.key <= pygame.K_5:
                    self._pressed.add(f"weapon_{event.key - pygame.K_0}")
            elif event.type == pygame.MOUSEBUTTONDOWN:
                self._mouse_pressed.add(event.button)
            elif event.type == pygame.JOYDEVICEADDED or event.type == pygame.JOYDEVICEREMOVED:
                self._init_joysticks()
            elif event.type == pygame.JOYBUTTONDOWN:
                # Mapeamento padrão Xbox/SDL: A, B, X, Y, LB, RB, Start.
                button_map = {0: "jump", 2: "shoot", 3: "melee", 4: "prev_weapon", 5: "next_weapon", 6: "escape", 7: "pause"}
                if event.button == 1:
                    button_map[1] = "reload" if self.state == "playing" else "escape"
                action = button_map.get(event.button)
                if action:
                    self._pressed.add(action)
            elif event.type == pygame.JOYHATMOTION:
                x, y = event.value
                if y > 0:
                    self._pressed.add("up")
                elif y < 0:
                    self._pressed.add("down")
                if x > 0:
                    self._pressed.add("right")
                elif x < 0:
                    self._pressed.add("left")

    def _toggle_fullscreen(self) -> None:
        self.fullscreen = not self.fullscreen
        flags = pygame.FULLSCREEN | pygame.SCALED if self.fullscreen else pygame.SCALED
        try:
            self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), flags)
        except pygame.error:
            self.fullscreen = False
            self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))

    def _primary_joystick(self) -> pygame.joystick.Joystick | None:
        return self.joysticks[0] if self.joysticks else None

    def _axis(self, joy: pygame.joystick.Joystick, index: int, deadzone: float = STICK_DEADZONE) -> float:
        if index >= joy.get_numaxes():
            return 0.0
        try:
            value = joy.get_axis(index)
        except pygame.error:
            return 0.0
        if abs(value) < deadzone:
            return 0.0
        return max(-1.0, min(1.0, value))

    def _button(self, joy: pygame.joystick.Joystick, index: int) -> bool:
        if index >= joy.get_numbuttons():
            return False
        try:
            return bool(joy.get_button(index))
        except pygame.error:
            return False

    def _right_stick(self, joy: pygame.joystick.Joystick) -> tuple[float, float]:
        candidates = ((2, 3), (3, 4))
        best = (0.0, 0.0)
        best_len = 0.0
        for x_axis, y_axis in candidates:
            x = self._axis(joy, x_axis)
            y = self._axis(joy, y_axis)
            length = x * x + y * y
            if length > best_len:
                best = (x, y)
                best_len = length
        return best

    def _right_trigger_held(self, joy: pygame.joystick.Joystick) -> bool:
        axis_index = 5 if joy.get_numaxes() > 5 else 4
        return self._axis(joy, axis_index, TRIGGER_DEADZONE) > TRIGGER_DEADZONE

    def update(self, dt: float) -> None:
        self.menu_time += dt
        self.message_timer = max(0.0, self.message_timer - dt)
        self.screen_shake = max(0.0, self.screen_shake - dt)
        if self.state == "menu":
            self._update_menu()
        elif self.state == "stage_select":
            self._update_stage_select()
        elif self.state in {"help", "help_pause"}:
            self._update_help()
        elif self.state == "playing":
            self._update_playing(dt)
        elif self.state == "paused":
            self._update_pause()
        elif self.state == "diary":
            self._update_diary()
        elif self.state == "game_over":
            self._update_game_over(dt)
        elif self.state == "victory":
            self._update_victory(dt)

    # ------------------------------------------------------------------
    # Menus
    # ------------------------------------------------------------------
    def _nav_delta(self) -> int:
        if "up" in self._pressed or "left" in self._pressed:
            return -1
        if "down" in self._pressed or "right" in self._pressed:
            return 1
        now = pygame.time.get_ticks()
        if now < self._nav_ready_at:
            return 0
        joy = self._primary_joystick()
        if joy is not None:
            try:
                if joy.get_numhats() > 0:
                    hx, hy = joy.get_hat(0)
                    if hy > 0 or hx < 0:
                        self._nav_ready_at = now + 170
                        return -1
                    if hy < 0 or hx > 0:
                        self._nav_ready_at = now + 170
                        return 1
                axis_y = self._axis(joy, 1, 0.62)
                axis_x = self._axis(joy, 0, 0.62)
                if axis_y < 0 or axis_x < 0:
                    self._nav_ready_at = now + 170
                    return -1
                if axis_y > 0 or axis_x > 0:
                    self._nav_ready_at = now + 170
                    return 1
            except pygame.error:
                pass
        return 0

    def _confirm(self) -> bool:
        return "confirm" in self._pressed or 1 in self._mouse_pressed or "jump" in self._pressed or "shoot" in self._pressed

    def _update_menu(self) -> None:
        options = ["Continuar campanha", "Nova campanha", "Selecionar fase", "Controles", "Som", "Sair"]
        delta = self._nav_delta()
        if delta:
            self.menu_index = (self.menu_index + delta) % len(options)
            self.audio.play("menu", 0.35)
        if not self._confirm():
            return
        choice = self.menu_index
        self.audio.play("menu", 0.45)
        if choice == 0:
            self.session_score = 0
            self.total_kills = 0
            self.start_stage(int(self.save["highest_stage"]) - 1, fresh_player=True)
        elif choice == 1:
            self.session_score = 0
            self.total_kills = 0
            self.start_stage(0, fresh_player=True)
        elif choice == 2:
            self.stage_select_index = min(9, int(self.save["highest_stage"]) - 1)
            self.state = "stage_select"
        elif choice == 3:
            self.help_page = 0
            self.state = "help"
        elif choice == 4:
            enabled = self.audio.toggle()
            if enabled:
                self.audio.play_music("menu_theme", 0.25)
            self.save["settings"]["sfx"] = enabled
            write_save(self.save)
            self.set_message("Som ativado" if enabled else "Som desativado")
        else:
            self.running = False

    def _update_stage_select(self) -> None:
        delta = self._nav_delta()
        if delta:
            self.stage_select_index = (self.stage_select_index + delta) % 10
            self.audio.play("menu", 0.3)
        if "escape" in self._pressed:
            self.state = "menu"
        elif self._confirm() and self.stage_select_index < int(self.save["highest_stage"]):
            self.session_score = 0
            self.total_kills = 0
            self.start_stage(self.stage_select_index, fresh_player=True)

    def _update_help(self) -> None:
        delta = self._nav_delta()
        if delta:
            self.help_page = (self.help_page + delta) % 2
        if "escape" in self._pressed or self._confirm():
            self.state = "paused" if self.state == "help_pause" else "menu"

    def _update_pause(self) -> None:
        options = ["Continuar", "Reiniciar fase", "Controles", "Menu principal"]
        delta = self._nav_delta()
        if delta:
            self.pause_index = (self.pause_index + delta) % len(options)
            self.audio.play("menu", 0.3)
        if "escape" in self._pressed or "pause" in self._pressed:
            self.state = "playing"
            return
        if self._confirm():
            if self.pause_index == 0:
                self.state = "playing"
            elif self.pause_index == 1:
                self.start_stage(self.stage_index, fresh_player=True)
            elif self.pause_index == 2:
                self.previous_state = "paused"
                self.help_page = 0
                self.state = "help_pause"
            else:
                self.state = "menu"
                self.audio.play_music("menu_theme", 0.25)

    def _update_diary(self) -> None:
        keys = list(UPGRADES)
        delta = self._nav_delta()
        if delta:
            self.diary_index = (self.diary_index + delta) % len(keys)
            self.audio.play("menu", 0.3)
        if self._confirm():
            key = keys[self.diary_index]
            current = int(self.save["upgrades"][key])
            if self.save["upgrade_points"] > 0 and current < UPGRADES[key]["max_level"]:
                self.save["upgrades"][key] = current + 1
                self.save["upgrade_points"] -= 1
                write_save(self.save)
                self.audio.play("pickup", 0.6)
                self.set_message(f"{UPGRADES[key]['name']} melhorado")
            elif self.save["upgrade_points"] <= 0:
                self._continue_after_diary()
        if "escape" in self._pressed:
            self._continue_after_diary()

    def _continue_after_diary(self) -> None:
        if self.stage_index >= 9:
            self.state = "victory"
            self.victory_time = 0.0
            self.audio.play("victory", 0.8)
        else:
            # Mantém o jogador e o arsenal, mas aplica os novos máximos.
            previous_health_ratio = 1.0
            previous_armor_ratio = 1.0
            if self.player:
                previous_health_ratio = self.player.health / max(1, self.player.max_health)
                previous_armor_ratio = self.player.armor / max(1, self.player.max_armor)
            self.start_stage(self.stage_index + 1, fresh_player=False)
            if self.player:
                self.player.max_health = 100 + 15 * self.save["upgrades"].get("vitality", 0)
                self.player.max_armor = 100 + 20 * self.save["upgrades"].get("armor", 0)
                self.player.health = max(self.player.health, self.player.max_health * previous_health_ratio)
                self.player.armor = max(self.player.armor, self.player.max_armor * previous_armor_ratio)

    # ------------------------------------------------------------------
    # Fases
    # ------------------------------------------------------------------
    def _stage_weapon_key(self, stage_number: int) -> str:
        exact = [key for key in WEAPON_ORDER if WEAPONS[key]["unlock_stage"] == stage_number]
        if exact:
            return exact[-1]
        available = [key for key in WEAPON_ORDER if WEAPONS[key]["unlock_stage"] <= stage_number]
        return available[-1] if available else "glock"

    def _grant_previous_stage_weapons(self, stage_number: int) -> None:
        if self.player is None:
            return
        for key in WEAPON_ORDER:
            if WEAPONS[key]["unlock_stage"] < stage_number:
                self.player.unlock_weapon(key, equip=False, refill=True)
        available = [key for key in WEAPON_ORDER if key in self.player.unlocked]
        if available:
            self.player.set_weapon(available[-1])

    def start_stage(self, stage_index: int, fresh_player: bool) -> None:
        self.stage_index = max(0, min(9, stage_index))
        self.stage = STAGES[self.stage_index]
        self.stage_length = int(self.stage["length"])
        old_player = self.player
        if fresh_player or old_player is None:
            self.player = Player(110, dict(self.save["upgrades"]))
        else:
            self.player = old_player
            self.player.upgrades = dict(self.save["upgrades"])
            self.player.pos.update(110, GROUND_Y - self.player.HEIGHT)
            self.player.rect = pygame.Rect(110, GROUND_Y - self.player.HEIGHT, self.player.WIDTH, self.player.HEIGHT)
            self.player.velocity.update(0, 0)
            self.player.alive = True
            self.player.reloading = False
            self.player.invulnerable = 0
        assert self.player is not None
        if fresh_player:
            self._grant_previous_stage_weapons(self.stage_index + 1)
        self.player.configure_for_stage(self.stage_index + 1, refill=True, grant_weapons=False)
        if fresh_player:
            available = [key for key in WEAPON_ORDER if key in self.player.unlocked]
            if available:
                self.player.selected_weapon = available[-1]
        self.player.health = max(1, self.player.health)
        self.camera_x = 0
        self.player_bullets.clear()
        self.enemy_bullets.clear()
        self.pickups.clear()
        self.particles.clear()
        self.floating_texts.clear()
        self.enemies.clear()
        self.hazards.clear()
        self.platforms.clear()
        self.decorations.clear()
        self.boss = None
        self.princess = Princess(self.player) if self.stage_index + 1 >= 7 else None
        self.stage_complete = False
        self.stage_end_timer = 0
        self.game_over_timer = 0
        self.intro_timer = 3.8
        self._generate_stage()
        self.state = "playing"
        self.audio.play_music("battle_theme", 0.24)
        stage_weapon = self._stage_weapon_key(self.stage_index + 1)
        if stage_weapon not in self.player.unlocked:
            self.set_message(f"ARMA NO CAMPO: {WEAPONS[stage_weapon]['medieval_name']}", 3.2)

    def _generate_stage(self) -> None:
        rng = random.Random(8100 + self.stage_index * 733)
        theme = self.stage.get("theme", "village")
        self.platforms.extend(build_platforms(self.stage_length, theme, self.stage_index))
        self.decorations.extend(build_decorations(self.stage_length, theme, self.stage_index))

        budget = int(self.stage["enemy_budget"])
        types: list[str] = list(self.stage["types"])
        positions = sorted(rng.sample(range(620, self.stage_length - 850, 100), k=min(budget, max(1, (self.stage_length - 1500) // 100))))
        for i, x in enumerate(positions[:budget]):
            kind = rng.choice(types)
            if i < 4 and kind in {"juggernaut", "sniper"}:
                kind = "soldier"
            elite = self.stage_index >= 5 and rng.random() < 0.08 + self.stage_index * 0.008
            self.enemies.append(Enemy(x + rng.randint(-45, 45), kind, self.stage_index + 1, elite))

        hazard_types: list[str] = list(self.stage["hazards"])
        hazard_count = 4 + self.stage_index
        for _ in range(hazard_count):
            kind = rng.choice(hazard_types)
            x = rng.randint(850, self.stage_length - 850)
            self.hazards.append(Hazard(x, kind))

        boss_kind = self.stage.get("boss")
        if boss_kind:
            self.boss = Enemy(self.stage_length - 680, boss_kind, self.stage_index + 1, elite=True)
            self.enemies.append(self.boss)

        weapon_key = self._stage_weapon_key(self.stage_index + 1)
        weapon_x = max(620, min(self.stage_length - 950, int(self.stage_length * 0.22)))
        self.pickups.append(Pickup(weapon_x, GROUND_Y - 92, "weapon", weapon_key=weapon_key))

        # Recompensas fixas garantem que uma fase não dependa só da sorte.
        for x, kind in [
            (self.stage_length * 0.28, "ammo"),
            (self.stage_length * 0.52, "armor"),
            (self.stage_length * 0.75, "health"),
        ]:
            self.pickups.append(Pickup(x, GROUND_Y - 70, kind))

    def _get_input_axes(self) -> tuple[float, float, float]:
        keys = pygame.key.get_pressed()
        move_x = float(keys[pygame.K_d] or keys[pygame.K_RIGHT]) - float(keys[pygame.K_a] or keys[pygame.K_LEFT])
        keyboard_aim_x = move_x
        keyboard_aim_y = float(keys[pygame.K_s] or keys[pygame.K_DOWN]) - float(keys[pygame.K_w] or keys[pygame.K_UP])
        aim_x = keyboard_aim_x
        aim_y = keyboard_aim_y

        # Mouse aiming is fully independent from movement.
        if self.player is not None and pygame.mouse.get_focused():
            mx, my = pygame.mouse.get_pos()
            player_screen_x = self.player.rect.centerx - self.camera_x
            player_screen_y = self.player.rect.centery
            aim_x = mx - player_screen_x
            aim_y = my - player_screen_y

        joy = self._primary_joystick()
        if joy is not None:
            try:
                axis_x = self._axis(joy, 0, 0.18)
                axis_y = self._axis(joy, 1, 0.22)
                if axis_x:
                    move_x = axis_x
                right_x, right_y = self._right_stick(joy)
                if right_x or right_y:
                    aim_x = right_x
                    aim_y = right_y
                elif axis_x or abs(axis_y) > 0.35:
                    aim_x = axis_x
                    aim_y = axis_y
                if joy.get_numhats() > 0:
                    hx, hy = joy.get_hat(0)
                    if hx:
                        move_x = float(hx)
                    if hx or hy:
                        aim_x = float(hx) if hx else aim_x
                        aim_y = float(-hy) if hy else aim_y
            except pygame.error:
                pass
        return move_x, aim_x, aim_y

    def _shoot_held(self) -> bool:
        keys = pygame.key.get_pressed()
        mouse = pygame.mouse.get_pressed(3)
        held = bool(keys[pygame.K_j] or mouse[0])
        joy = self._primary_joystick()
        if joy is not None:
            try:
                held = held or self._button(joy, 2) or self._right_trigger_held(joy)
            except pygame.error:
                pass
        return held

    def _crouch_held(self) -> bool:
        keys = pygame.key.get_pressed()
        held = bool(keys[pygame.K_s] or keys[pygame.K_DOWN])
        joy = self._primary_joystick()
        if joy is not None:
            try:
                held = held or self._axis(joy, 1, 0.55) > 0.55
                if joy.get_numhats() > 0:
                    held = held or joy.get_hat(0)[1] < 0
            except pygame.error:
                pass
        return held

    def _update_playing(self, dt: float) -> None:
        if self.player is None:
            return
        if "escape" in self._pressed or "pause" in self._pressed:
            self.pause_index = 0
            self.state = "paused"
            return
        if self.intro_timer > 0:
            self.intro_timer -= dt
            if self._confirm():
                self.intro_timer = 0
            return
        if self.stage_complete:
            self.stage_end_timer -= dt
            if self.stage_end_timer <= 0:
                self._finish_stage()
            self._update_visuals(dt)
            return
        if not self.player.alive:
            self.state = "game_over"
            self.game_over_timer = 0
            return

        move_x, aim_x, aim_y = self._get_input_axes()
        jumped = self.player.update(
            dt,
            move_x,
            aim_x,
            aim_y,
            "jump" in self._pressed,
            self._crouch_held(),
            self.platforms,
            self.stage_length,
        )
        if jumped:
            self.audio.play("jump", 0.35)
        if self.player.just_landed:
            self._spawn_dust(self.player.rect.midbottom, 5)
        elif self.player.on_ground and abs(self.player.velocity.x) > 170 and random.random() < dt * 10:
            dust_x = self.player.rect.centerx - self.player.facing * 18
            self._spawn_dust((dust_x, self.player.rect.bottom - 2), 1)

        if "reload" in self._pressed:
            if self.player.begin_reload():
                self.audio.play("reload", 0.45)
        if "prev_weapon" in self._pressed:
            self.player.cycle_weapon(-1)
        if "next_weapon" in self._pressed:
            self.player.cycle_weapon(1)
        for number, key in enumerate(QUICK_WEAPON_ORDER, 1):
            if f"weapon_{number}" in self._pressed:
                self.player.set_weapon(key)

        shots = self.player.try_shoot("shoot" in self._pressed or 1 in self._mouse_pressed, self._shoot_held())
        if shots:
            self.player_bullets.extend(shots)
            self.audio.play("shotgun" if self.player.selected_weapon == "shotgun" else "shoot", 0.42)
            self._spawn_muzzle(shots[0].pos)
        if "melee" in self._pressed or 3 in self._mouse_pressed:
            melee = self.player.melee()
            if melee:
                hitbox, damage = melee
                hit_any = False
                for enemy in self.enemies:
                    if enemy.alive and hitbox.colliderect(enemy.rect):
                        result = enemy.take_damage(damage, Vec2(self.player.facing, 0))
                        hit_any = True
                        self._damage_feedback(enemy, result)
                if hit_any:
                    self.audio.play("hit", 0.5)

        self._update_enemies(dt)
        self._update_bullets(dt)
        self._update_hazards(dt)
        self._update_pickups(dt)

        if self.princess:
            magic = self.princess.update(dt, self.player, self.enemies, self.player_bullets)
            if magic:
                self.set_message(magic, 2.4)
                self.audio.play("pickup", 0.5)

        self._update_visuals(dt)
        target_camera = self.player.rect.centerx - SCREEN_WIDTH * 0.38
        max_camera = max(0, self.stage_length - SCREEN_WIDTH)
        self.camera_x += (clamp(target_camera, 0, max_camera) - self.camera_x) * min(1, dt * 6.5)

        boss_alive = self.boss is not None and self.boss.alive
        if self.player.pos.x >= self.stage_length - 310 and not boss_alive:
            self.stage_complete = True
            self.stage_end_timer = 2.2
            self.player.velocity.update(0, 0)
            self.set_message("FASE CONCLUÍDA", 2.2)
            self.audio.play("victory", 0.7)

    def _update_enemies(self, dt: float) -> None:
        assert self.player is not None
        active_left = self.camera_x - 500
        active_right = self.camera_x + SCREEN_WIDTH + 850
        for enemy in self.enemies:
            if enemy.alive and active_left <= enemy.rect.centerx <= active_right:
                before_bullets = len(self.enemy_bullets)
                enemy.update(dt, self.player, self.enemy_bullets)
                for bullet in self.enemy_bullets[before_bullets:]:
                    self._spawn_enemy_muzzle(bullet.pos)
                if enemy.kind not in {"drone", "helicopter"} and abs(enemy.velocity.x) > 70 and random.random() < dt * 4:
                    self._spawn_dust((enemy.rect.centerx - enemy.facing * 16, enemy.rect.bottom - 2), 1)
            elif not enemy.alive:
                enemy.death_time += dt
            if not enemy.alive and not enemy.dead_processed:
                enemy.dead_processed = True
                self._handle_enemy_death(enemy)

        # Inimigos abatidos agora usam só um clarão curto, sem sprite de morte.
        self.enemies = [
            enemy for enemy in self.enemies
            if enemy.alive or enemy.death_time < (1.1 if enemy.is_boss else 0.48)
        ]

    def _handle_enemy_death(self, enemy: Enemy) -> None:
        assert self.player is not None
        self.player.score += enemy.score_value
        self.session_score += enemy.score_value
        self.player.kills += 1
        self.total_kills += 1
        self.audio.play("explosion" if enemy.is_boss else "hit", 0.55)
        count = 24 if enemy.is_boss else 8
        colors = [COLORS["orange"], COLORS["red"], COLORS["yellow"], (55, 59, 61)]
        for _ in range(count):
            self.particles.append(Particle(enemy.center, random.choice(colors), life=random.uniform(0.35, 1.0), size=random.uniform(3, 9)))
        scavenger = int(self.save["upgrades"].get("scavenger", 0))
        drop_chance = 0.20 + scavenger * 0.08
        if enemy.is_boss:
            self.pickups.extend([
                Pickup(enemy.center.x - 40, enemy.center.y, "ammo", 2),
                Pickup(enemy.center.x, enemy.center.y, "armor", 2),
                Pickup(enemy.center.x + 40, enemy.center.y, "health", 2),
            ])
        elif random.random() < drop_chance:
            kind = random.choices(["ammo", "armor", "health"], [0.58, 0.25, 0.17])[0]
            self.pickups.append(Pickup(enemy.center.x, enemy.center.y, kind, 1 + (1 if scavenger >= 3 and random.random() < 0.25 else 0)))
        if enemy.kind == "super_tank":
            self._shake(1.2, 18)

    def _update_bullets(self, dt: float) -> None:
        assert self.player is not None
        all_bullets = self.player_bullets + self.enemy_bullets
        for bullet in all_bullets:
            bullet.update(dt)
            if bullet.pos.x < self.camera_x - 300 or bullet.pos.x > self.camera_x + SCREEN_WIDTH + 700 or bullet.pos.y < -150 or bullet.pos.y > 850:
                bullet.alive = False
                continue
            # Colisão com plataformas elevadas e chão.
            if any(bullet.rect.colliderect(platform) for platform in self.platforms):
                bullet.alive = False
                if bullet.explosive:
                    self._explosion_at(bullet.pos, 0)
                continue
            if bullet.friendly:
                for enemy in self.enemies:
                    if not enemy.alive or id(enemy) in bullet.hit_ids:
                        continue
                    if bullet.rect.colliderect(enemy.rect):
                        bullet.hit_ids.add(id(enemy))
                        result = enemy.take_damage(bullet.damage, bullet.velocity)
                        self._damage_feedback(enemy, result)
                        for _ in range(3):
                            self.particles.append(Particle(bullet.pos, COLORS["yellow"] if not result.blocked else COLORS["armor"], life=0.22, size=3, gravity=80))
                        if bullet.pierce > 0:
                            bullet.pierce -= 1
                            bullet.damage *= 0.82
                        else:
                            bullet.alive = False
                            break
            elif bullet.rect.colliderect(self.player.rect):
                actual = self.player.take_damage(bullet.damage)
                if actual > 0:
                    self.audio.play("hurt", 0.55)
                    self._shake(0.18, 7)
                    self.floating_texts.append(FloatingText(f"-{int(actual)}", self.player.center + Vec2(0, -42), COLORS["red"]))
                bullet.alive = False
                if bullet.explosive:
                    self._explosion_at(bullet.pos, 0)
        self.player_bullets = [bullet for bullet in self.player_bullets if bullet.alive]
        self.enemy_bullets = [bullet for bullet in self.enemy_bullets if bullet.alive]

    def _damage_feedback(self, enemy: Enemy, result: DamageResult) -> None:
        color = COLORS["armor"] if result.blocked else COLORS["yellow"]
        text = "BLOQUEADO" if result.blocked and result.amount < 8 else str(int(result.amount))
        if result.shield_broken:
            text = "ESCUDO QUEBRADO!"
            color = COLORS["orange"]
            self.audio.play("explosion", 0.45)
            for _ in range(12):
                self.particles.append(Particle(enemy.center, COLORS["armor"], life=random.uniform(0.3, 0.6), size=random.uniform(3, 6)))
        self.floating_texts.append(FloatingText(text, enemy.center + Vec2(random.randint(-8, 8), -30), color))

    def _update_hazards(self, dt: float) -> None:
        assert self.player is not None
        for hazard in self.hazards:
            if hazard.alive and abs(hazard.rect.centerx - self.player.rect.centerx) < 1000:
                if hazard.update(dt, self.player):
                    self._explosion_at(Vec2(hazard.rect.center), 0)
                    self.audio.play("explosion", 0.55)
                    self._shake(0.28, 9)
        self.hazards = [hazard for hazard in self.hazards if hazard.alive]

    def _update_pickups(self, dt: float) -> None:
        assert self.player is not None
        for pickup in self.pickups:
            pickup.update(dt, self.platforms)
            if pickup.alive and pickup.rect.colliderect(self.player.rect.inflate(12, 12)):
                message = self.player.collect(pickup)
                pickup.alive = False
                self.audio.play("pickup", 0.5)
                color = Pickup.COLORS_BY_KIND.get(pickup.kind, COLORS["yellow"])
                self.floating_texts.append(FloatingText(message, self.player.center + Vec2(0, -45), color))
        self.pickups = [pickup for pickup in self.pickups if pickup.alive]

    def _update_visuals(self, dt: float) -> None:
        for particle in self.particles:
            particle.update(dt)
        for text in self.floating_texts:
            text.update(dt)
        self.particles = [particle for particle in self.particles if particle.alive]
        self.floating_texts = [text for text in self.floating_texts if text.alive]

    def _finish_stage(self) -> None:
        newly_completed = self.stage_index + 1 >= int(self.save["highest_stage"])
        if newly_completed and self.stage_index < 9:
            self.save["highest_stage"] = min(10, self.stage_index + 2)
            self.save["upgrade_points"] += 1
        elif self.stage_index >= 9:
            self.save["completed"] = True
        self.save["total_score"] = max(int(self.save.get("total_score", 0)), self.session_score)
        write_save(self.save)
        self.diary_index = 0
        self.state = "diary"
        self.audio.play_music("menu_theme", 0.22)

    def _update_game_over(self, dt: float) -> None:
        self.game_over_timer += dt
        if self.player is not None:
            self.player.death_time += dt
        self._update_visuals(dt)
        if self._confirm() and self.game_over_timer > 0.5:
            self.start_stage(self.stage_index, fresh_player=True)
        elif "escape" in self._pressed:
            self.state = "menu"
            self.audio.play_music("menu_theme", 0.25)

    def _update_victory(self, dt: float) -> None:
        self.victory_time += dt
        if self._confirm() and self.victory_time > 2.0:
            self.state = "menu"
            self.audio.play_music("menu_theme", 0.25)

    # ------------------------------------------------------------------
    # Efeitos
    # ------------------------------------------------------------------
    def set_message(self, message: str, duration: float = 2.0) -> None:
        self.message = message
        self.message_timer = duration

    def _shake(self, duration: float, strength: float) -> None:
        self.screen_shake = max(self.screen_shake, duration)
        self.shake_strength = max(self.shake_strength, strength)

    def _spawn_dust(self, pos: tuple[int, int], count: int) -> None:
        for _ in range(count):
            self.particles.append(Particle(Vec2(pos), (151, 126, 84), Vec2(random.uniform(-90, 90), random.uniform(-120, -30)), life=0.4, size=5, gravity=120))

    def _spawn_muzzle(self, pos: Vec2) -> None:
        for _ in range(3):
            self.particles.append(Particle(pos, random.choice([COLORS["yellow"], COLORS["orange"], COLORS["white"]]), Vec2(random.uniform(-35, 35), random.uniform(-35, 35)), life=0.12, size=5, gravity=0))

    def _spawn_enemy_muzzle(self, pos: Vec2) -> None:
        for _ in range(2):
            self.particles.append(Particle(pos, random.choice([COLORS["red"], COLORS["orange"], COLORS["yellow"]]), Vec2(random.uniform(-28, 28), random.uniform(-28, 28)), life=0.10, size=4, gravity=0))

    def _explosion_at(self, pos: Vec2, damage: float) -> None:
        for _ in range(16):
            self.particles.append(Particle(pos, random.choice([COLORS["yellow"], COLORS["orange"], COLORS["red"]]), life=random.uniform(0.3, 0.8), size=random.uniform(4, 9)))

    # ------------------------------------------------------------------
    # Desenho
    # ------------------------------------------------------------------
    def draw(self) -> None:
        if self.state in {"playing", "paused", "game_over"}:
            world = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
            self._draw_world(world)
            if self.screen_shake > 0:
                offset = (random.randint(-int(self.shake_strength), int(self.shake_strength)), random.randint(-int(self.shake_strength), int(self.shake_strength)))
                self.screen.fill(COLORS["black"])
                self.screen.blit(world, offset)
            else:
                self.screen.blit(world, (0, 0))
            if self.state == "paused":
                self._draw_pause()
            elif self.state == "game_over":
                self._draw_game_over()
        elif self.state == "menu":
            self._draw_menu()
        elif self.state == "stage_select":
            self._draw_stage_select()
        elif self.state in {"help", "help_pause"}:
            self._draw_help()
        elif self.state == "diary":
            self._draw_diary()
        elif self.state == "victory":
            self._draw_victory()
        draw_scanlines(self.screen)

    def _draw_background(self, surface: pygame.Surface) -> None:
        theme = self.stage.get("theme", "village")
        self.scene_renderer.draw_background(
            surface,
            theme,
            self.camera_x,
            self.stage_index,
            self.menu_time,
        )

    def _world_sprite(self, name: str, size: tuple[int, int] | None = None) -> pygame.Surface | None:
        if not hasattr(self, "_world_sprite_cache"):
            self._world_sprite_cache = {}
        key = (name, size)
        cache = self._world_sprite_cache
        if key in cache:
            return cache[key]
        sprite = spritebank.single(name)
        if sprite is None:
            cache[key] = None
            return None
        if size is not None:
            sprite = pygame.transform.scale(sprite, size)
        cache[key] = sprite
        return sprite

    def _draw_platform_tiles(self, surface: pygame.Surface, world_rect: pygame.Rect) -> None:
        theme = self.stage.get("theme", "village")
        is_ground = world_rect.y >= GROUND_Y
        self.scene_renderer.draw_platform(surface, world_rect, self.camera_x, theme, is_ground)

    def _draw_world_props(self, surface: pygame.Surface, layer: str = "back") -> None:
        for item in self.decorations:
            if item.layer != layer:
                continue
            if item.x < self.camera_x - 220 or item.x > self.camera_x + SCREEN_WIDTH + 220:
                continue
            sprite = spritebank.single(item.name)
            if sprite is None:
                continue
            screen_x = int(item.x - self.camera_x)
            spritebank.blit(
                surface,
                sprite,
                midbottom=(screen_x, GROUND_Y + item.y_offset),
                flip=item.mirror,
                scale=item.scale,
            )

    def _draw_crosshair(self, surface: pygame.Surface) -> None:
        if not pygame.mouse.get_focused() or self.player is None or self.state not in {"playing", "paused", "game_over"}:
            return
        mx, my = pygame.mouse.get_pos()
        if mx < 0 or my < 0 or mx > SCREEN_WIDTH or my > SCREEN_HEIGHT:
            return
        color = COLORS["yellow"] if self.player.alive else COLORS["red"]
        pygame.draw.circle(surface, color, (mx, my), 9, 2)
        pygame.draw.line(surface, color, (mx - 14, my), (mx - 4, my), 2)
        pygame.draw.line(surface, color, (mx + 4, my), (mx + 14, my), 2)
        pygame.draw.line(surface, color, (mx, my - 14), (mx, my - 4), 2)
        pygame.draw.line(surface, color, (mx, my + 4), (mx, my + 14), 2)

    def _draw_world(self, surface: pygame.Surface) -> None:
        self._draw_background(surface)
        shake_camera = self.camera_x

        # Props grandes ficam atrás do chão; a parte inferior é ocultada pelo solo.
        self._draw_world_props(surface, "back")

        # Chão contínuo e plataformas legíveis.
        for platform in self.platforms:
            screen_rect = platform.move(-int(shake_camera), 0)
            if screen_rect.right < -50 or screen_rect.left > SCREEN_WIDTH + 50:
                continue
            self._draw_platform_tiles(surface, platform)

        # Objetivo final em pixel art.
        gate_x = int(self.stage_length - 250 - shake_camera)
        goal_sprite = self._world_sprite("portal", (120, 160)) if self.stage["theme"] in {"tower", "throne", "dungeon"} else self._world_sprite("well", (112, 112))
        if goal_sprite is not None:
            spritebank.blit(surface, goal_sprite, midbottom=(gate_x + 60, GROUND_Y))
        else:
            pygame.draw.rect(surface, (52, 48, 57), (gate_x, GROUND_Y - 180, 115, 180))

        # Objetos pequenos de primeiro plano continuam atrás dos personagens para
        # não esconder hitboxes ou inimigos durante o combate.
        self._draw_world_props(surface, "front")

        for hazard in self.hazards:
            if hazard.rect.right >= self.camera_x - 100 and hazard.rect.left <= self.camera_x + SCREEN_WIDTH + 100:
                hazard.draw(surface, shake_camera)
        for pickup in self.pickups:
            if pickup.rect.right >= self.camera_x - 100 and pickup.rect.left <= self.camera_x + SCREEN_WIDTH + 100:
                pickup.draw(surface, shake_camera)
        for enemy in self.enemies:
            if enemy.rect.right >= self.camera_x - 250 and enemy.rect.left <= self.camera_x + SCREEN_WIDTH + 250:
                enemy.draw(surface, shake_camera)
        if self.princess:
            self.princess.draw(surface, shake_camera)
        if self.player:
            self.player.draw(surface, shake_camera)
        for bullet in self.player_bullets:
            bullet.draw(surface, shake_camera)
        for bullet in self.enemy_bullets:
            bullet.draw(surface, shake_camera)
        for particle in self.particles:
            particle.draw(surface, shake_camera)
        for text in self.floating_texts:
            text.draw(surface, shake_camera)
        self.scene_renderer.draw_ambient_overlay(surface, self.stage.get("theme", "village"), self.menu_time, self.stage_index)
        self._draw_hud(surface)
        self._draw_crosshair(surface)
        if self.intro_timer > 0:
            self._draw_stage_intro(surface)
        if self.message_timer > 0:
            draw_panel(surface, pygame.Rect(SCREEN_WIDTH // 2 - 260, 78, 520, 48), 195)
            draw_text(surface, self.message, (SCREEN_WIDTH // 2, 102), 28, COLORS["yellow"], align="center", bold=True)

    def _draw_hud(self, surface: pygame.Surface) -> None:
        if self.player is None:
            return
        panel = pygame.Rect(18, 16, 548, 156)
        draw_panel(surface, panel, 218)
        draw_text(surface, "KAEL", (32, 28), 25, COLORS["yellow"], bold=True)
        draw_bar(surface, pygame.Rect(32, 55, 210, 24), self.player.health, self.player.max_health, COLORS["red"], f"VIDA {int(self.player.health)}/{self.player.max_health}")
        draw_bar(surface, pygame.Rect(32, 86, 210, 24), self.player.armor, self.player.max_armor, COLORS["armor"], f"COLETE {int(self.player.armor)}/{self.player.max_armor}")
        weapon = self.player.weapon
        draw_text(surface, weapon["name"], (260, 31), 24, COLORS["white"], bold=True)
        reserve = self.player.reserves[self.player.selected_weapon]
        ammo_text = f"{self.player.magazines[self.player.selected_weapon]:02d} / {'∞' if reserve < 0 else reserve}"
        draw_text(surface, ammo_text, (260, 63), 36, COLORS["yellow"], bold=True)
        if self.player.reloading:
            draw_text(surface, "RECARREGANDO", (260, 104), 20, COLORS["orange"], bold=True)
        else:
            draw_text(surface, weapon["medieval_name"], (260, 104), 18, COLORS["white"])
        for slot, key in enumerate(QUICK_WEAPON_ORDER, 1):
            rect = pygame.Rect(32 + (slot - 1) * 101, 121, 92, 26)
            unlocked = key in self.player.unlocked
            selected = key == self.player.selected_weapon
            fill = COLORS["dark_red"] if selected else (34, 38, 47)
            border = COLORS["yellow"] if selected else (88, 94, 108)
            pygame.draw.rect(surface, fill, rect, border_radius=4)
            pygame.draw.rect(surface, border, rect, 2, border_radius=4)
            label_color = COLORS["white"] if unlocked else (95, 95, 100)
            draw_text(surface, f"{slot}", (rect.x + 8, rect.centery), 17, COLORS["yellow"] if unlocked else (80, 80, 86), align="midleft", bold=True)
            draw_text(surface, WEAPONS[key]["name"].split()[0], (rect.x + 25, rect.centery), 15, label_color, align="midleft", bold=selected)

        progress = self.player.pos.x / max(1, self.stage_length - 250)
        draw_bar(surface, pygame.Rect(SCREEN_WIDTH - 360, 28, 330, 24), progress, 1.0, COLORS["green"], f"FASE {self.stage_index + 1}/10")
        draw_text(surface, f"PONTOS {self.session_score:07d}", (SCREEN_WIDTH - 30, 66), 24, COLORS["yellow"], align="topright", bold=True)
        living = sum(1 for e in self.enemies if e.alive)
        draw_text(surface, f"AMEAÇAS {living}", (SCREEN_WIDTH - 30, 94), 20, COLORS["white"], align="topright")
        if self.boss and self.boss.alive:
            boss_rect = pygame.Rect(SCREEN_WIDTH // 2 - 260, SCREEN_HEIGHT - 58, 520, 27)
            draw_bar(surface, boss_rect, self.boss.health, self.boss.max_health, COLORS["red"], "CHEFE: " + self.boss.kind.replace("_", " ").upper())

    def _draw_stage_intro(self, surface: pygame.Surface) -> None:
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 145))
        surface.blit(overlay, (0, 0))
        draw_text(surface, f"FASE {self.stage_index + 1}", (SCREEN_WIDTH // 2, 215), 34, COLORS["yellow"], align="center", bold=True)
        draw_text(surface, self.stage["name"], (SCREEN_WIDTH // 2, 267), 58, COLORS["white"], align="center", bold=True)
        draw_text(surface, self.stage["subtitle"], (SCREEN_WIDTH // 2, 320), 30, COLORS["orange"], align="center")
        draw_wrapped_text(surface, self.stage["intro"], pygame.Rect(280, 360, 720, 100), 28)
        draw_text(surface, "ENTER / A para iniciar", (SCREEN_WIDTH // 2, 520), 24, COLORS["white"], align="center")

    def _draw_menu(self) -> None:
        self.stage = STAGES[0]
        self.camera_x = (self.menu_time * 48) % 1000
        self._draw_background(self.screen)
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((12, 14, 20, 150))
        self.screen.blit(overlay, (0, 0))
        # Logo procedural.
        draw_text(self.screen, "MEDIEVAL", (SCREEN_WIDTH // 2, 85), 76, COLORS["white"], align="center", bold=True)
        draw_text(self.screen, "SLUG", (SCREEN_WIDTH // 2, 157), 104, COLORS["yellow"], align="center", bold=True)
        pygame.draw.line(self.screen, COLORS["red"], (380, 205), (900, 205), 6)
        draw_text(self.screen, "PÓLVORA CONTRA MAGIA", (SCREEN_WIDTH // 2, 228), 25, COLORS["orange"], align="center", bold=True)

        options = ["Continuar campanha", "Nova campanha", "Selecionar fase", "Controles", f"Som: {'LIGADO' if self.audio.enabled else 'DESLIGADO'}", "Sair"]
        menu_rect = pygame.Rect(SCREEN_WIDTH // 2 - 225, 285, 450, 330)
        draw_panel(self.screen, menu_rect, 215)
        for i, option in enumerate(options):
            y = 315 + i * 47
            selected = i == self.menu_index
            if selected:
                pygame.draw.rect(self.screen, COLORS["dark_red"], (menu_rect.x + 18, y - 5, menu_rect.width - 36, 40), border_radius=5)
                pygame.draw.polygon(self.screen, COLORS["yellow"], [(menu_rect.x + 28, y + 14), (menu_rect.x + 42, y + 5), (menu_rect.x + 42, y + 23)])
            draw_text(self.screen, option, (SCREEN_WIDTH // 2, y + 14), 30, COLORS["yellow"] if selected else COLORS["white"], align="center", bold=selected)
        draw_text(self.screen, f"v{VERSION}  •  progresso: fase {self.save['highest_stage']}/10", (20, SCREEN_HEIGHT - 34), 20, COLORS["white"])
        draw_text(self.screen, "Mouse mira • controle Xbox: A confirma, RT atira • F11 tela cheia", (SCREEN_WIDTH - 20, SCREEN_HEIGHT - 34), 20, COLORS["white"], align="topright")

    def _draw_stage_select(self) -> None:
        self.screen.fill(COLORS["night"])
        draw_text(self.screen, "SELEÇÃO DE FASE", (SCREEN_WIDTH // 2, 52), 52, COLORS["yellow"], align="center", bold=True)
        draw_text(self.screen, "Somente fases alcançadas podem ser iniciadas.", (SCREEN_WIDTH // 2, 97), 24, COLORS["white"], align="center")
        for i, stage in enumerate(STAGES):
            col = i % 2
            row = i // 2
            rect = pygame.Rect(110 + col * 540, 140 + row * 98, 520, 78)
            unlocked = i < int(self.save["highest_stage"])
            selected = i == self.stage_select_index
            pygame.draw.rect(self.screen, COLORS["hud2"] if unlocked else (31, 33, 40), rect, border_radius=7)
            pygame.draw.rect(self.screen, COLORS["yellow"] if selected else COLORS["stone"], rect, 3 if selected else 1, border_radius=7)
            draw_text(self.screen, f"{i + 1:02d}", (rect.x + 18, rect.centery), 34, COLORS["yellow"] if unlocked else (95, 95, 100), align="midleft", bold=True)
            draw_text(self.screen, stage["name"] if unlocked else "BLOQUEADA", (rect.x + 78, rect.y + 16), 27, COLORS["white"] if unlocked else (95, 95, 100), bold=True)
            draw_text(self.screen, stage["subtitle"] if unlocked else "Continue a campanha", (rect.x + 78, rect.y + 47), 20, COLORS["orange"] if unlocked else (75, 75, 80))
        draw_text(self.screen, "ESC retorna", (SCREEN_WIDTH // 2, SCREEN_HEIGHT - 35), 22, COLORS["white"], align="center")

    def _draw_help(self) -> None:
        self.screen.fill(COLORS["night"])
        draw_text(self.screen, "CONTROLES E REGRAS", (SCREEN_WIDTH // 2, 48), 50, COLORS["yellow"], align="center", bold=True)
        panel = pygame.Rect(100, 110, 1080, 530)
        draw_panel(self.screen, panel, 230)
        if self.help_page == 0:
            left = [
                ("Mover e mirar", "A/D ou ←/→ movimentam Kael. O mouse mira livremente em qualquer direção; no controle, use o analógico direito."),
                ("Pular", "ESPAÇO ou botão A/Cruz."),
                ("Atirar", "J, mouse esquerdo, X/Quadrado ou gatilho direito RT/R2."),
                ("Recarregar", "R ou B/Círculo em jogo. Kael fica vulnerável durante a recarga."),
                ("Faca", "K, mouse direito ou Y/Triângulo."),
                ("Trocar arma", "Teclas 1 a 5 escolhem slots rápidos. Q/E ou L1/R1 percorrem todo o arsenal."),
            ]
            y = 145
            for title, desc in left:
                draw_text(self.screen, title, (140, y), 27, COLORS["yellow"], bold=True)
                draw_wrapped_text(self.screen, desc, pygame.Rect(360, y, 740, 52), 24)
                y += 75
        else:
            rules = [
                "O colete absorve tiros antes da vida. Placas azuis restauram blindagem.",
                "Armas aparecem como pickups nas fases. Pegue o cache para desbloquear ou reabastecer.",
                "Escudos reduzem disparos frontais. Flanqueie ou use a escopeta e a faca.",
                "A princesa Lyra acompanha Kael a partir da fase 7, atira e conjura cura ou escudo.",
                "Ao concluir uma fase inédita, aplique um ponto no Diário de Engenharia Rúnica.",
                "Chegue ao portal no fim da fase. Quando houver chefe, ele precisa ser destruído.",
            ]
            y = 160
            for i, text in enumerate(rules, 1):
                pygame.draw.circle(self.screen, COLORS["yellow"], (152, y + 12), 14)
                draw_text(self.screen, str(i), (152, y + 12), 20, COLORS["black"], align="center", bold=True, shadow=False)
                draw_wrapped_text(self.screen, text, pygame.Rect(185, y, 870, 65), 27)
                y += 78
        draw_text(self.screen, f"Página {self.help_page + 1}/2 • setas alternam • ENTER/ESC retorna", (SCREEN_WIDTH // 2, 670), 22, COLORS["white"], align="center")

    def _draw_pause(self) -> None:
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        self.screen.blit(overlay, (0, 0))
        draw_text(self.screen, "PAUSADO", (SCREEN_WIDTH // 2, 170), 58, COLORS["yellow"], align="center", bold=True)
        options = ["Continuar", "Reiniciar fase", "Controles", "Menu principal"]
        panel = pygame.Rect(SCREEN_WIDTH // 2 - 220, 235, 440, 250)
        draw_panel(self.screen, panel, 230)
        for i, option in enumerate(options):
            y = 270 + i * 52
            selected = i == self.pause_index
            draw_text(self.screen, option, (SCREEN_WIDTH // 2, y), 31, COLORS["yellow"] if selected else COLORS["white"], align="center", bold=selected)

    def _draw_diary(self) -> None:
        self.screen.fill((54, 37, 29))
        # Página de pergaminho.
        page = pygame.Rect(95, 55, 1090, 610)
        pygame.draw.rect(self.screen, (218, 190, 139), page, border_radius=14)
        pygame.draw.rect(self.screen, (102, 64, 38), page, 8, border_radius=14)
        draw_text(self.screen, "DIÁRIO DE ENGENHARIA RÚNICA", (SCREEN_WIDTH // 2, 82), 45, (58, 38, 27), align="center", bold=True, shadow=False)
        draw_text(self.screen, f"Pontos disponíveis: {self.save['upgrade_points']}", (SCREEN_WIDTH // 2, 126), 28, COLORS["dark_red"], align="center", bold=True, shadow=False)
        keys = list(UPGRADES)
        for i, key in enumerate(keys):
            upgrade = UPGRADES[key]
            level = int(self.save["upgrades"][key])
            rect = pygame.Rect(140, 170 + i * 88, 1000, 72)
            selected = i == self.diary_index
            pygame.draw.rect(self.screen, (194, 161, 112) if selected else (205, 178, 130), rect, border_radius=7)
            pygame.draw.rect(self.screen, COLORS["dark_red"] if selected else (116, 79, 49), rect, 3 if selected else 1, border_radius=7)
            draw_text(self.screen, upgrade["name"], (rect.x + 22, rect.y + 12), 28, (58, 38, 27), bold=True, shadow=False)
            draw_text(self.screen, upgrade["description"], (rect.x + 22, rect.y + 43), 21, (79, 54, 36), shadow=False)
            for level_index in range(upgrade["max_level"]):
                center = (rect.right - 125 + level_index * 34, rect.centery)
                pygame.draw.circle(self.screen, COLORS["dark_red"] if level_index < level else (144, 116, 82), center, 11)
                pygame.draw.circle(self.screen, (69, 42, 28), center, 11, 2)
        footer = "ENTER aplica • ESC continua" if self.save["upgrade_points"] > 0 else "ENTER ou ESC continua para a próxima fase"
        draw_text(self.screen, footer, (SCREEN_WIDTH // 2, 640), 22, (58, 38, 27), align="center", bold=True, shadow=False)
        if self.message_timer > 0:
            draw_text(self.screen, self.message, (SCREEN_WIDTH // 2, 150), 22, COLORS["dark_red"], align="center", bold=True, shadow=False)

    def _draw_game_over(self) -> None:
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((45, 0, 0, 175))
        self.screen.blit(overlay, (0, 0))
        draw_text(self.screen, "KAEL CAIU", (SCREEN_WIDTH // 2, 235), 82, COLORS["red"], align="center", bold=True)
        draw_text(self.screen, "Aethelgard ainda precisa de pólvora.", (SCREEN_WIDTH // 2, 330), 30, COLORS["white"], align="center")
        draw_text(self.screen, "ENTER/A reinicia a fase • ESC retorna ao menu", (SCREEN_WIDTH // 2, 410), 25, COLORS["yellow"], align="center", bold=True)

    def _draw_victory(self) -> None:
        self.screen.fill((37, 39, 56))
        pygame.draw.circle(self.screen, COLORS["sun"], (1090, 110), 58)
        # Castelo ao fundo.
        pygame.draw.rect(self.screen, (91, 88, 99), (0, 420, SCREEN_WIDTH, 300))
        for x in range(0, SCREEN_WIDTH, 130):
            pygame.draw.rect(self.screen, (73, 70, 82), (x, 350, 95, 140))
        draw_text(self.screen, "AETHELGARD ESTÁ LIVRE", (SCREEN_WIDTH // 2, 55), 56, COLORS["yellow"], align="center", bold=True)
        start = max(0, int(self.victory_time // 1.2) - 1)
        for i, line in enumerate(STORY_ENDING[: min(len(STORY_ENDING), start + 1)]):
            draw_text(self.screen, line, (SCREEN_WIDTH // 2, 145 + i * 47), 27, COLORS["white"], align="center")
        # Comandante em fuga de cueca com corações.
        cx = int(860 + math.sin(self.victory_time * 4) * 10)
        cy = 490
        pygame.draw.circle(self.screen, (199, 154, 117), (cx, cy - 72), 20)
        pygame.draw.rect(self.screen, (75, 82, 74), (cx - 18, cy - 53, 36, 42))
        pygame.draw.rect(self.screen, COLORS["white"], (cx - 22, cy - 14, 44, 32), border_radius=7)
        for hx in (-10, 10):
            pygame.draw.circle(self.screen, COLORS["red"], (cx + hx, cy), 4)
            pygame.draw.polygon(self.screen, COLORS["red"], [(cx + hx - 5, cy + 1), (cx + hx + 5, cy + 1), (cx + hx, cy + 8)])
        pygame.draw.line(self.screen, (199, 154, 117), (cx - 10, cy + 18), (cx - 28, cy + 55), 8)
        pygame.draw.line(self.screen, (199, 154, 117), (cx + 10, cy + 18), (cx + 30, cy + 50), 8)
        draw_text(self.screen, f"Pontuação da campanha: {self.session_score:07d}  •  Inimigos: {self.total_kills}", (SCREEN_WIDTH // 2, 620), 27, COLORS["orange"], align="center", bold=True)
        if self.victory_time > 2.0:
            draw_text(self.screen, "ENTER/A retorna ao menu", (SCREEN_WIDTH // 2, 672), 23, COLORS["white"], align="center")


def clamp(value: float, minimum: float, maximum: float) -> float:
    return max(minimum, min(maximum, value))
