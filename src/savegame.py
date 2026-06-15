"""Persistência simples e tolerante a falhas."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

from paths import PROJECT_ROOT
from settings import SAVE_FILE

DEFAULT_SAVE: dict[str, Any] = {
    "highest_stage": 1,
    "total_score": 0,
    "upgrades": {
        "recoil": 0,
        "scavenger": 0,
        "vitality": 0,
        "armor": 0,
        "elemental": 0,
    },
    "upgrade_points": 0,
    "completed": False,
    "settings": {"music": True, "sfx": True},
}


def save_path() -> Path:
    if getattr(sys, "frozen", False):
        if os.name == "nt":
            base = Path(os.environ.get("APPDATA", Path.home())) / "MedievalSlug"
        else:
            base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")) / "MedievalSlug"
        try:
            base.mkdir(parents=True, exist_ok=True)
            return base / SAVE_FILE
        except OSError:
            return Path.home() / SAVE_FILE
    return PROJECT_ROOT / SAVE_FILE


def load_save() -> dict[str, Any]:
    path = save_path()
    if not path.exists():
        return json.loads(json.dumps(DEFAULT_SAVE))
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return json.loads(json.dumps(DEFAULT_SAVE))

    merged = json.loads(json.dumps(DEFAULT_SAVE))
    for key, value in data.items():
        if key == "upgrades" and isinstance(value, dict):
            merged["upgrades"].update({k: int(v) for k, v in value.items() if k in merged["upgrades"]})
        elif key == "settings" and isinstance(value, dict):
            merged["settings"].update(value)
        elif key in merged:
            merged[key] = value
    merged["highest_stage"] = max(1, min(10, int(merged["highest_stage"])))
    merged["upgrade_points"] = max(0, int(merged["upgrade_points"]))
    return merged


def write_save(data: dict[str, Any]) -> None:
    path = save_path()
    tmp = path.with_suffix(".tmp")
    try:
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(path)
    except OSError:
        pass


def reset_save() -> dict[str, Any]:
    data = json.loads(json.dumps(DEFAULT_SAVE))
    write_save(data)
    return data
