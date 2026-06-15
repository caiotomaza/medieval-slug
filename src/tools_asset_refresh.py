"""Refina sprites em pixel art sem duplicar frames ou suavizar com blur."""

from __future__ import annotations

import argparse

from paths import ASSETS_DIR
from pixel_refine import refine_tree


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Refina PNGs de runtime para pixel art limpo.")
    parser.add_argument("--no-outline", action="store_true", help="Remove halos sem adicionar contorno escuro.")
    parser.add_argument("--no-quantize", action="store_true", help="Mantém cores originais sem posterização leve.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    root = ASSETS_DIR / "pixel_sprites"
    stats = refine_tree(root, add_outline=not args.no_outline, quantize=not args.no_quantize)
    print(
        "processed={0.processed} changed={0.changed} removed={0.removed} "
        "darkened={0.darkened} outlined={0.outlined} quantized={0.quantized}".format(stats)
    )


if __name__ == "__main__":
    main()
