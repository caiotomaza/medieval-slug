from __future__ import annotations

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
from entities import Vec2
from game import Game
from paths import SCREENSHOTS_DIR

OUT = SCREENSHOTS_DIR
OUT.mkdir(exist_ok=True)

game = Game(headless=True)
game.state = "menu"
game.draw()
pygame.image.save(game.screen, str(OUT / "menu.png"))

# Captura de gameplay controlada: poucos inimigos, Lyra visível e sem painéis
# temporários cobrindo a ação.
game.start_stage(6, fresh_player=True)
game.intro_timer = 0
game.message_timer = 0
assert game.player is not None
game.player.pos.x = 1900
game.player.rect.x = 1900
game.player.on_ground = True
game.camera_x = 1460
if game.princess:
    game.princess.pos.x = 1815
    game.princess.rect.x = 1815

selected = game.enemies[:4]
game.enemies = selected
for index, enemy in enumerate(selected):
    enemy.pos.x = 2180 + index * 175
    enemy.rect.x = round(enemy.pos.x)

game.hazards = [hazard for hazard in game.hazards if 1850 <= hazard.rect.x <= 2900][:2]
game.player.aim = Vec2(1, -0.08).normalize()
game.player_bullets.extend(game.player.try_shoot(True, True))
for _ in range(6):
    game._update_enemies(1 / 60)
    game._update_bullets(1 / 60)
    if game.princess:
        game.princess.update(1 / 60, game.player, game.enemies, game.player_bullets)
game.state = "playing"
game.draw()
pygame.image.save(game.screen, str(OUT / "gameplay.png"))
print("Capturas salvas.")
