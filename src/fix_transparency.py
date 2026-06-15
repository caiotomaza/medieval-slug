"""Remove halos claros e fundo residual dos PNGs de arte."""

from __future__ import annotations

from paths import ASSETS_DIR
from pixel_refine import RefineStats, refine_tree


TARGET_DIRS = [ASSETS_DIR / "pixel_sprites", ASSETS_DIR / "pixel_art"]


def main() -> None:
    total = RefineStats()
    for folder in TARGET_DIRS:
        if folder.exists():
            total.absorb(refine_tree(folder, add_outline=False, quantize=False))
    print(
        "processed={0.processed} changed={0.changed} removed={0.removed} "
        "darkened={0.darkened}".format(total)
    )


if __name__ == "__main__":
    main()
