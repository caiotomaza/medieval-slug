"""Gera efeitos sonoros 8-bit simples e livres de dependências."""

from __future__ import annotations

import math
import random
import struct
import wave

from paths import ASSETS_DIR

RATE = 44100
OUT = ASSETS_DIR / "sfx"
OUT.mkdir(parents=True, exist_ok=True)


def write(name: str, samples: list[float]) -> None:
    peak = max(1.0, max(abs(x) for x in samples))
    pcm = bytearray()
    for sample in samples:
        value = int(max(-1, min(1, sample / peak)) * 28000)
        pcm.extend(struct.pack('<h', value))
    with wave.open(str(OUT / f"{name}.wav"), 'wb') as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(RATE)
        wav.writeframes(bytes(pcm))


def tone(freq: float, duration: float, decay: float = 6.0, square: bool = False) -> list[float]:
    result = []
    for i in range(int(RATE * duration)):
        t = i / RATE
        wave_value = math.sin(math.tau * freq * t)
        if square:
            wave_value = 1.0 if wave_value >= 0 else -1.0
        result.append(wave_value * math.exp(-decay * t))
    return result


def noise(duration: float, decay: float = 8.0, seed: int = 0) -> list[float]:
    rng = random.Random(seed)
    return [rng.uniform(-1, 1) * math.exp(-decay * (i / RATE)) for i in range(int(RATE * duration))]


def mix(*tracks: list[float]) -> list[float]:
    length = max(map(len, tracks))
    out = [0.0] * length
    for track in tracks:
        for i, sample in enumerate(track):
            out[i] += sample
    return out


def chirp(start: float, end: float, duration: float, decay: float = 3.0) -> list[float]:
    phase = 0.0
    result = []
    count = int(RATE * duration)
    for i in range(count):
        t = i / RATE
        freq = start + (end - start) * (i / max(1, count - 1))
        phase += math.tau * freq / RATE
        result.append(math.sin(phase) * math.exp(-decay * t))
    return result


write('shoot', mix(tone(210, 0.09, 22, True), noise(0.09, 24, 1)))
write('shotgun', mix(tone(105, 0.22, 12, True), noise(0.27, 10, 2)))
write('reload', mix(tone(920, 0.055, 15), [0.0] * int(RATE * 0.09) + tone(1230, 0.06, 15)))
write('hit', mix(tone(150, 0.11, 18, True), noise(0.12, 18, 3)))
write('explosion', mix(tone(65, 0.5, 6, True), noise(0.55, 5, 4)))
write('pickup', chirp(480, 1050, 0.18, 5))
write('jump', chirp(260, 560, 0.13, 7))
write('hurt', chirp(240, 90, 0.22, 6))
write('menu', tone(680, 0.06, 18, True))
write('victory', mix(chirp(400, 780, 0.28, 2), [0.0] * int(RATE * 0.25) + chirp(620, 1100, 0.35, 3)))
print(f'Efeitos gerados em {OUT}')
