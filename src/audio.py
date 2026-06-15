"""Gerenciamento de efeitos sonoros. Funciona mesmo sem dispositivo de áudio."""

from __future__ import annotations

import pygame

from paths import ASSETS_DIR


class AudioManager:
    def __init__(self, enabled: bool = True) -> None:
        self.enabled = enabled
        self.available = False
        self.sounds: dict[str, pygame.mixer.Sound] = {}
        self.current_music: str | None = None
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
            self.available = True
        except pygame.error:
            self.available = False
        if self.available:
            base = ASSETS_DIR / "sfx"
            for name in ["shoot", "shotgun", "reload", "hit", "explosion", "pickup", "jump", "hurt", "menu", "victory"]:
                path = base / f"{name}.wav"
                if path.exists():
                    try:
                        self.sounds[name] = pygame.mixer.Sound(str(path))
                    except pygame.error:
                        pass

    def play(self, name: str, volume: float = 0.6) -> None:
        if not (self.enabled and self.available):
            return
        sound = self.sounds.get(name)
        if sound:
            sound.set_volume(max(0.0, min(1.0, volume)))
            sound.play()

    def play_music(self, name: str, volume: float = 0.28) -> None:
        if not (self.enabled and self.available):
            return
        if self.current_music == name and pygame.mixer.music.get_busy():
            return
        path = ASSETS_DIR / "music" / f"{name}.wav"
        if not path.exists():
            return
        try:
            pygame.mixer.music.load(str(path))
            pygame.mixer.music.set_volume(max(0.0, min(1.0, volume)))
            pygame.mixer.music.play(-1)
            self.current_music = name
        except pygame.error:
            pass

    def toggle(self) -> bool:
        self.enabled = not self.enabled
        if not self.enabled and self.available:
            pygame.mixer.music.stop()
        return self.enabled
