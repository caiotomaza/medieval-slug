"""Teste rápido de inicialização das dez fases, sem abrir uma janela real."""

from __future__ import annotations

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from game import Game


def main() -> None:
    game = Game(headless=True)
    for index in range(10):
        game.start_stage(index, fresh_player=True)
        game.intro_timer = 0
        for _ in range(3):
            game._pressed.clear()
            game._mouse_pressed.clear()
            game._update_playing(1 / 60)
            game.draw()
        assert game.player is not None and game.player.alive
        assert game.platforms
        assert game.enemies
        print(f"Fase {index + 1}: OK ({len(game.enemies)} inimigos, {len(game.hazards)} perigos)")
    print("Smoke test concluído.")


if __name__ == "__main__":
    main()
