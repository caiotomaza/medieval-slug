from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pygame

from data import STAGES, WEAPONS
from entities import Bullet, Enemy, Pickup, Player, Vec2
from game import Game, QUICK_WEAPON_ORDER
from settings import GROUND_Y


class PlayerLogicTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        pygame.init()

    def test_armor_absorbs_before_health(self) -> None:
        player = Player(0, {})
        player.armor = 20
        player.health = 100
        player.take_damage(30)
        self.assertEqual(player.armor, 0)
        self.assertEqual(player.health, 90)

    def test_weapons_unlock_by_stage(self) -> None:
        player = Player(0, {})
        player.configure_for_stage(8)
        self.assertEqual(player.unlocked, ["glock", "mp5", "shotgun", "m4a1", "ak47", "m250"])

    def test_manual_reload(self) -> None:
        player = Player(0, {})
        player.configure_for_stage(2)
        player.set_weapon("mp5")
        player.magazines["mp5"] = 3
        player.reserves["mp5"] = 20
        self.assertTrue(player.begin_reload())
        player.reload_timer = 0
        player.finish_reload()
        self.assertEqual(player.magazines["mp5"], 23)
        self.assertEqual(player.reserves["mp5"], 0)

    def test_glock_can_reload_with_infinite_reserve(self) -> None:
        player = Player(0, {})
        player.magazines["glock"] = 0
        self.assertTrue(player.begin_reload())
        player.finish_reload()
        self.assertEqual(player.magazines["glock"], WEAPONS["glock"]["mag_size"])

    def test_weapon_pickup_unlocks_and_equips_weapon(self) -> None:
        player = Player(0, {})
        pickup = Pickup(100, GROUND_Y - 80, "weapon", weapon_key="mp5")
        message = player.collect(pickup)
        self.assertIn("mp5", player.unlocked)
        self.assertEqual(player.selected_weapon, "mp5")
        self.assertIn("ARMA", message)


class CampaignTests(unittest.TestCase):
    def setUp(self) -> None:
        self.game = Game(headless=True)

    def test_all_stages_generate(self) -> None:
        for index in range(10):
            self.game.start_stage(index, fresh_player=True)
            self.assertTrue(self.game.platforms)
            self.assertTrue(self.game.enemies)
            self.assertEqual(self.game.stage_index, index)

    def test_current_stage_weapon_is_a_pickup(self) -> None:
        self.game.start_stage(1, fresh_player=True)
        assert self.game.player is not None
        self.assertNotIn("mp5", self.game.player.unlocked)
        weapon_pickups = [pickup for pickup in self.game.pickups if pickup.kind == "weapon"]
        self.assertTrue(any(pickup.weapon_key == "mp5" for pickup in weapon_pickups))

    def test_quick_slots_use_keys_one_to_five(self) -> None:
        self.assertEqual(QUICK_WEAPON_ORDER, ["glock", "mp5", "shotgun", "m4a1", "ak47"])

    def test_dog_enemy_removed_from_stage_tables(self) -> None:
        for stage in STAGES:
            self.assertNotIn("dog", stage["types"])

    def test_friendly_bullet_damages_enemy(self) -> None:
        self.game.start_stage(0, fresh_player=True)
        self.game.intro_timer = 0
        enemy = Enemy(400, "soldier", 1)
        self.game.enemies = [enemy]
        bullet = Bullet(enemy.center, Vec2(100, 0), 20, True, (255, 255, 255))
        self.game.player_bullets = [bullet]
        before = enemy.health
        self.game._update_bullets(1 / 60)
        self.assertLess(enemy.health, before)

    def test_princess_available_from_stage_seven(self) -> None:
        self.game.start_stage(5, fresh_player=True)
        self.assertIsNone(self.game.princess)
        self.game.start_stage(6, fresh_player=True)
        self.assertIsNotNone(self.game.princess)


    def test_stage_completion_enters_diary(self) -> None:
        self.game.start_stage(0, fresh_player=True)
        self.game.intro_timer = 0
        assert self.game.player is not None
        self.game.player.pos.x = self.game.stage_length - 250
        self.game.player.rect.x = round(self.game.player.pos.x)
        self.game._update_playing(1 / 60)
        self.assertTrue(self.game.stage_complete)
        with patch("game.write_save"):
            self.game._finish_stage()
        self.assertEqual(self.game.state, "diary")

    def test_final_diary_enters_victory(self) -> None:
        self.game.start_stage(9, fresh_player=True)
        self.game.state = "diary"
        self.game.stage_index = 9
        self.game._continue_after_diary()
        self.assertEqual(self.game.state, "victory")


    def test_all_stages_render_with_pixel_sprites(self) -> None:
        for index in range(10):
            self.game.start_stage(index, fresh_player=True)
            self.game.intro_timer = 0
            self.game.update(1 / 60)
            self.game.draw()
            self.assertEqual(self.game.screen.get_size(), (1280, 720))

    def test_boss_stages(self) -> None:
        for index, kind in [(4, "tank"), (8, "helicopter"), (9, "super_tank")]:
            self.game.start_stage(index, fresh_player=True)
            self.assertIsNotNone(self.game.boss)
            self.assertEqual(self.game.boss.kind, kind)

    def test_shield_enemy_breaking(self) -> None:
        enemy = Enemy(400, "shield", 1)
        self.assertEqual(enemy.shield_hits, 3)

        # Hit 1: front hit
        result = enemy.take_damage(20, Vec2(100, 0))
        self.assertEqual(enemy.shield_hits, 2)
        self.assertTrue(result.blocked)
        self.assertFalse(result.shield_broken)

        # Hit 2: front hit
        result = enemy.take_damage(20, Vec2(100, 0))
        self.assertEqual(enemy.shield_hits, 1)
        self.assertTrue(result.blocked)
        self.assertFalse(result.shield_broken)

        # Hit 3: front hit (breaks shield)
        result = enemy.take_damage(20, Vec2(100, 0))
        self.assertEqual(enemy.shield_hits, 0)
        self.assertTrue(result.blocked)
        self.assertTrue(result.shield_broken)

        # Hit 4: front hit (no longer blocked)
        result = enemy.take_damage(20, Vec2(100, 0))
        self.assertEqual(enemy.shield_hits, 0)
        self.assertFalse(result.blocked)
        self.assertFalse(result.shield_broken)


if __name__ == "__main__":
    unittest.main()
