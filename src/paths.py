"""Shared filesystem paths for source and bundled builds."""

from __future__ import annotations

import sys
from pathlib import Path


SRC_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SRC_DIR.parent
BUNDLE_ROOT = Path(getattr(sys, "_MEIPASS", PROJECT_ROOT))

ASSETS_DIR = BUNDLE_ROOT / "assets"
SCREENSHOTS_DIR = PROJECT_ROOT / "screenshots"
