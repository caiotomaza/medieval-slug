from __future__ import annotations

import hashlib
import os
import sys
import unittest
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pygame

import spritebank
from data import STAGES
from entities import Enemy, Player, Vec2
from game import Game
from settings import GROUND_Y, SCREEN_HEIGHT, SCREEN_WIDTH
from visuals import SceneRenderer


class VisualRegressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        pygame.init()
        pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))

    def test_all_stage_backgrounds_are_distinct(self) -> None:
        renderer = SceneRenderer()
        hashes: set[str] = set()
        for index, stage in enumerate(STAGES):
            surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
            renderer.draw_background(surface, stage["theme"], 900, index, 2.5)
            digest = hashlib.sha1(pygame.image.tobytes(surface, "RGB")).hexdigest()
            hashes.add(digest)
        self.assertEqual(len(hashes), 10)

    def test_ground_is_continuous_across_viewport(self) -> None:
        renderer = SceneRenderer()
        surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        surface.fill((0, 0, 0, 0))
        world_ground = pygame.Rect(-500, GROUND_Y, 5000, 300)
        renderer.draw_platform(surface, world_ground, 811.35, "village", True)
        for x in range(0, SCREEN_WIDTH, 32):
            self.assertGreater(surface.get_at((x, GROUND_Y + 30)).a, 0)
            self.assertGreater(surface.get_at((x, SCREEN_HEIGHT - 2)).a, 0)

    def test_moving_player_keeps_vertical_aim_pose(self) -> None:
        player = Player(100, {})
        player.on_ground = True
        player.velocity.x = 180
        player.aim = Vec2(0, -1)
        sprite, _ = spritebank.player_sprite(player)
        frames = spritebank.seq("aim_up", "player")
        self.assertTrue(any(sprite is frame for frame in frames))

    def test_old_corpses_are_removed(self) -> None:
        game = Game(headless=True)
        game.start_stage(0, fresh_player=True)
        enemy = Enemy(500, "soldier", 1)
        enemy.alive = False
        enemy.dead_processed = True
        enemy.death_time = 3.0
        game.enemies = [enemy]
        game._update_enemies(1 / 60)
        self.assertEqual(game.enemies, [])

    def test_removed_enemy_sprites_are_not_present(self) -> None:
        enemy_dir = Path(__file__).resolve().parents[1] / "assets" / "pixel_sprites" / "enemies"
        self.assertEqual(list(enemy_dir.glob("dog_*.png")), [])
        self.assertEqual(list(enemy_dir.glob("*death*.png")), [])

    def test_enemy_sprite_pngs_do_not_have_stray_fragments(self) -> None:
        enemy_dir = Path(__file__).resolve().parents[1] / "assets" / "pixel_sprites" / "enemies"
        for path in enemy_dir.glob("*.png"):
            sprite = pygame.image.load(str(path)).convert_alpha()
            width, height = sprite.get_size()
            seen: set[tuple[int, int]] = set()
            components = 0
            for y in range(height):
                for x in range(width):
                    if (x, y) in seen or sprite.get_at((x, y)).a == 0:
                        continue
                    stack = [(x, y)]
                    seen.add((x, y))
                    area = 0
                    while stack:
                        cx, cy = stack.pop()
                        area += 1
                        for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                            if 0 <= nx < width and 0 <= ny < height and (nx, ny) not in seen and sprite.get_at((nx, ny)).a:
                                seen.add((nx, ny))
                                stack.append((nx, ny))
                    if area >= 12:
                        components += 1
            self.assertLessEqual(components, 4, path.name)


if __name__ == "__main__":
    unittest.main()
