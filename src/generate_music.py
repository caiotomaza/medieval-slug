"""Gera duas trilhas chiptune simples com timbres medievais/synth."""

from __future__ import annotations

import math
import random
import struct
import wave

from paths import ASSETS_DIR

RATE = 44100
OUT = ASSETS_DIR / "music"
OUT.mkdir(parents=True, exist_ok=True)

NOTES = {
    "C3": 130.81, "D3": 146.83, "E3": 164.81, "F3": 174.61, "G3": 196.00, "A3": 220.00, "B3": 246.94,
    "C4": 261.63, "D4": 293.66, "E4": 329.63, "F4": 349.23, "G4": 392.00, "A4": 440.00, "B4": 493.88,
    "C5": 523.25, "D5": 587.33, "E5": 659.25, "G5": 783.99,
}


def oscillator(freq: float, t: float, kind: str) -> float:
    phase = (freq * t) % 1.0
    if kind == "square":
        return 1.0 if phase < 0.5 else -1.0
    if kind == "triangle":
        return 4.0 * abs(phase - 0.5) - 1.0
    return math.sin(math.tau * phase)


def add_note(buffer: list[float], start: float, duration: float, freq: float, volume: float, kind: str = "triangle") -> None:
    start_i = int(start * RATE)
    count = int(duration * RATE)
    for i in range(count):
        idx = start_i + i
        if idx >= len(buffer):
            break
        local = i / RATE
        attack = min(1.0, local / 0.02)
        release = min(1.0, max(0.0, (duration - local) / 0.08))
        buffer[idx] += oscillator(freq, local, kind) * volume * attack * release


def add_drum(buffer: list[float], start: float, volume: float, seed: int) -> None:
    rng = random.Random(seed)
    start_i = int(start * RATE)
    duration = 0.16
    for i in range(int(duration * RATE)):
        idx = start_i + i
        if idx >= len(buffer):
            break
        t = i / RATE
        kick = math.sin(math.tau * (95 - 55 * t / duration) * t)
        hiss = rng.uniform(-1, 1) * 0.35
        buffer[idx] += (kick + hiss) * volume * math.exp(-18 * t)


def save(name: str, buffer: list[float]) -> None:
    peak = max(1.0, max(abs(v) for v in buffer))
    pcm = bytearray()
    for value in buffer:
        pcm.extend(struct.pack("<h", int(max(-1, min(1, value / peak)) * 26500)))
    with wave.open(str(OUT / name), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(RATE)
        wav.writeframes(bytes(pcm))


def make_track(name: str, bpm: int, melody: list[str], bass: list[str], battle: bool) -> None:
    beat = 60 / bpm
    bars = 8
    duration = bars * 4 * beat
    buffer = [0.0] * int(duration * RATE)
    for step in range(bars * 8):
        note = NOTES[melody[step % len(melody)]]
        add_note(buffer, step * beat / 2, beat * 0.46, note, 0.24 if battle else 0.22, "square")
    for step in range(bars * 4):
        note = NOTES[bass[step % len(bass)]]
        add_note(buffer, step * beat, beat * 0.82, note, 0.26, "triangle")
    # Bordão tipo alaúde, uma quinta acima.
    for step in range(bars * 4):
        root = NOTES[bass[step % len(bass)]]
        add_note(buffer, step * beat + beat * 0.5, beat * 0.32, root * 1.5, 0.11, "triangle")
    drum_step = beat / 2 if battle else beat
    for i in range(int(duration / drum_step)):
        add_drum(buffer, i * drum_step, 0.23 if battle else 0.13, i + (100 if battle else 0))
    save(name, buffer)


make_track(
    "menu_theme.wav",
    112,
    ["E4", "G4", "A4", "B4", "A4", "G4", "E4", "D4", "E4", "G4", "B4", "A4", "G4", "E4", "D4", "B3"],
    ["E3", "C3", "D3", "B3"],
    False,
)
make_track(
    "battle_theme.wav",
    152,
    ["E4", "E4", "G4", "A4", "B4", "A4", "G4", "D5", "E5", "D5", "B4", "A4", "G4", "A4", "B4", "E5"],
    ["E3", "E3", "D3", "C3", "E3", "G3", "D3", "B3"],
    True,
)
print(f"Trilhas geradas em {OUT}")
