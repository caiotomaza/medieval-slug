"""Ponto de entrada de Medieval Slug."""

from __future__ import annotations

import argparse
import os


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Medieval Slug - run and gun em Pygame")
    parser.add_argument("--headless", action="store_true", help="Executa sem janela para testes automatizados")
    parser.add_argument("--frames", type=int, default=None, help="Encerra após N quadros (uso em teste)")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.headless:
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
        os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    from game import Game

    game = Game(headless=args.headless)
    game.run(max_frames=args.frames)


if __name__ == "__main__":
    main()
