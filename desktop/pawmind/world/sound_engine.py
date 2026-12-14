from __future__ import annotations

import io
import math
import os
import sys
import time
import wave

import numpy as np

SAMPLE_RATE = 22050


def synthesize_notes(notes: list[tuple[float, float, str]], volume: float = 0.35) -> bytes:
    vol = max(0.0, min(1.0, float(volume)))
    attack_len = max(1, int(SAMPLE_RATE * 0.008))
    release_len = max(1, int(SAMPLE_RATE * 0.02))
    inv_sr = 1.0 / SAMPLE_RATE
    chunks: list[np.ndarray] = []
    for freq, dur, wave_kind in notes:
        n_samples = max(1, int(SAMPLE_RATE * max(0.005, dur)))
        if freq <= 0:
            chunks.append(np.zeros(n_samples, dtype="<i2"))
            continue
        idx = np.arange(n_samples, dtype=np.float32)
        env = np.ones(n_samples, dtype=np.float32)
        if attack_len > 0:
            al = min(attack_len, n_samples)
            env[:al] *= idx[:al] / float(attack_len)
        if release_len > 0:
            rl = min(release_len, n_samples)
            rem = np.arange(rl, 0, -1, dtype=np.float32)
            env[n_samples - rl:] *= rem / float(release_len)
        if wave_kind == "square":
            phase = (idx * (freq * inv_sr)) % 1.0
            val = np.where(phase < 0.5, 1.0, -1.0).astype(np.float32)
        elif wave_kind == "triangle":
            phase = (idx * (freq * inv_sr)) % 1.0
            val = (4.0 * np.abs(phase - 0.5) - 1.0).astype(np.float32)
        else:
            val = np.sin(idx * np.float32(math.tau * freq * inv_sr))
        pcm = np.clip(val * env * np.float32(vol), -1.0, 1.0)
        chunks.append((pcm * 32767.0).astype("<i2"))

    raw_bytes = np.concatenate(chunks).tobytes() if chunks else b""
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(raw_bytes)
    return buf.getvalue()


def synthesize_jetpack_sfx(kind: str, volume: float = 0.35) -> bytes:
    vol = max(0.0, min(1.0, float(volume)))
    rng = np.random.default_rng(1337 if kind == "jetpack" else (2025 if kind == "jetpack_boost" else 4096))
    if kind == "jetpack":
        dur = 0.46
        n = int(SAMPLE_RATE * dur)
        t = np.linspace(0.0, dur, n, dtype=np.float32)
        freq = 135.0 + 420.0 * (t / dur) ** 1.35
        phase = np.cumsum(math.tau * freq / SAMPLE_RATE, dtype=np.float32)
        turbine = 0.42 * np.sin(phase) + 0.18 * np.sin(phase * 2.02)
        raw_n = rng.uniform(-1.0, 1.0, n).astype(np.float32)
        ker = np.ones(11, dtype=np.float32) / 11.0
        whoosh = np.convolve(raw_n, ker, mode="same")
        env = np.minimum(1.0, t / 0.05) * np.minimum(1.0, (dur - t) / 0.12)
        val = (turbine * 0.55 + whoosh * 0.95) * env
    elif kind == "jetpack_boost":
        dur = 0.32
        n = int(SAMPLE_RATE * dur)
        t = np.linspace(0.0, dur, n, dtype=np.float32)
        freq = 280.0 + 620.0 * (t / dur) ** 0.85
        phase = np.cumsum(math.tau * freq / SAMPLE_RATE, dtype=np.float32)
        turbine = 0.45 * np.sin(phase) + 0.22 * np.sin(phase * 1.5)
        raw_n = rng.uniform(-1.0, 1.0, n).astype(np.float32)
        ker = np.ones(7, dtype=np.float32) / 7.0
        whoosh = np.convolve(raw_n, ker, mode="same")
        env = np.minimum(1.0, t / 0.025) * np.minimum(1.0, (dur - t) / 0.09)
        val = (turbine * 0.62 + whoosh * 1.05) * env
    else:
        dur = 0.30
        n = int(SAMPLE_RATE * dur)
        t = np.linspace(0.0, dur, n, dtype=np.float32)
        freq = 320.0 - 210.0 * (t / dur)
        phase = np.cumsum(math.tau * freq / SAMPLE_RATE, dtype=np.float32)
        hiss_raw = rng.uniform(-1.0, 1.0, n).astype(np.float32)
        ker = np.ones(15, dtype=np.float32) / 15.0
        hiss = np.convolve(hiss_raw, ker, mode="same")
        thump = np.sin(math.tau * 78.0 * np.maximum(0.0, t - 0.14)) * np.exp(-np.maximum(0.0, t - 0.14) * 24.0) * (t >= 0.14)
        env = np.minimum(1.0, t / 0.03) * np.minimum(1.0, (dur - t) / 0.09)
        val = (np.sin(phase) * 0.25 + hiss * 0.72) * env + thump * 0.55

    pcm = np.clip(val * np.float32(vol), -1.0, 1.0)
    raw_bytes = (pcm * 32767.0).astype("<i2").tobytes()
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(raw_bytes)
    return buf.getvalue()


JETPACK_CUSTOM_SFX = {
    "jetpack": 0.46,
    "jetpack_boost": 0.32,
    "jetpack_land": 0.30,
}


RECIPES: dict[str, list[tuple[float, float, str]]] = {
    "caress": [(523.25, 0.06, "sine"), (659.25, 0.06, "sine"), (783.99, 0.10, "sine")],
    "poke": [(392.0, 0.05, "square"), (523.25, 0.06, "square")],
    "bounce": [(220.0, 0.04, "triangle"), (330.0, 0.05, "triangle")],
    "care": [(440.0, 0.07, "sine"), (554.37, 0.07, "sine"), (659.25, 0.12, "sine")],
    "brick": [(660.0, 0.045, "square"), (880.0, 0.055, "square")],
    "launch": [(240.0, 0.04, "triangle"), (360.0, 0.05, "triangle"), (520.0, 0.07, "triangle")],
    "protest": [(196.0, 0.09, "square"), (164.81, 0.12, "square")],
    "win": [(523.25, 0.08, "square"), (659.25, 0.08, "square"), (783.99, 0.08, "square"), (1046.5, 0.18, "square")],
    "achievement": [(587.33, 0.07, "sine"), (739.99, 0.07, "sine"), (880.0, 0.08, "sine"), (1174.66, 0.18, "sine")],
    "portal": [(300.0, 0.05, "sine"), (450.0, 0.05, "sine"), (675.0, 0.06, "sine"), (980.0, 0.10, "sine")],
    "alert": [(880.0, 0.08, "sine"), (0.0, 0.04, "sine"), (880.0, 0.10, "sine")],
    "dance": [
        (523.25, 0.07, "square"), (659.25, 0.07, "square"), (783.99, 0.07, "square"),
        (659.25, 0.07, "square"), (880.0, 0.09, "square"), (783.99, 0.09, "square"),
        (1046.5, 0.14, "square"),
    ],
    "ninja": [(720.0, 0.04, "triangle"), (420.0, 0.05, "triangle"), (240.0, 0.07, "sine")],
    "drama": [(392.0, 0.10, "sine"), (369.99, 0.10, "sine"), (349.23, 0.12, "sine"), (329.63, 0.18, "sine")],
    "bug_hit": [(587.33, 0.035, "square"), (987.77, 0.055, "square")],
    "cheat": [(311.13, 0.07, "square"), (466.16, 0.07, "square"), (311.13, 0.09, "square")],
    "roulette": [(392.0, 0.04, "triangle"), (440.0, 0.04, "triangle"), (523.25, 0.04, "triangle"), (659.25, 0.05, "triangle"), (783.99, 0.09, "square")],
    "quiz_ok": [(523.25, 0.06, "sine"), (659.25, 0.06, "sine"), (1046.5, 0.12, "sine")],
    "jetpack": [(165.0, 0.05, "triangle"), (240.0, 0.055, "square"), (350.0, 0.065, "triangle"), (490.0, 0.09, "sine")],
    "jetpack_boost": [(300.0, 0.04, "triangle"), (480.0, 0.05, "square"), (760.0, 0.08, "sine")],
    "jetpack_land": [(360.0, 0.04, "triangle"), (210.0, 0.06, "sine"), (110.0, 0.08, "triangle")],
    "pickup": [(440.0, 0.05, "triangle"), (587.33, 0.06, "triangle"), (783.99, 0.09, "sine")],
    "stow": [(659.25, 0.05, "triangle"), (523.25, 0.06, "triangle"), (392.0, 0.09, "sine")],
    "coin": [(987.77, 0.055, "square"), (1318.51, 0.11, "square")],
    "news": [(523.25, 0.05, "sine"), (659.25, 0.05, "sine"), (783.99, 0.07, "sine"), (659.25, 0.08, "sine")],
    "weather": [(392.0, 0.07, "sine"), (493.88, 0.07, "sine"), (587.33, 0.11, "sine")],
    "chime": [(659.25, 0.06, "sine"), (880.0, 0.07, "sine"), (1046.5, 0.12, "sine")],
    "quack": [(680.0, 0.045, "square"), (510.0, 0.055, "square"), (430.0, 0.075, "triangle")],
    "joke": [(523.25, 0.055, "square"), (659.25, 0.055, "square"), (783.99, 0.055, "square"), (1046.5, 0.11, "triangle")],
    "piano": [(523.25, 0.06, "sine"), (659.25, 0.06, "sine"), (783.99, 0.06, "sine"), (1046.5, 0.11, "sine")],
    "drum": [(110.0, 0.055, "triangle"), (185.0, 0.045, "square"), (95.0, 0.07, "triangle")],
    "scratch": [(920.0, 0.03, "square"), (410.0, 0.035, "square"), (860.0, 0.03, "square"), (340.0, 0.045, "triangle")],
    "confetti": [(587.33, 0.04, "triangle"), (880.0, 0.045, "sine"), (1174.66, 0.05, "sine"), (1567.98, 0.10, "sine")],
    "wand": [(783.99, 0.05, "sine"), (987.77, 0.05, "sine"), (1318.51, 0.06, "sine"), (1760.0, 0.12, "sine")],
    "rocket": [(140.0, 0.05, "triangle"), (220.0, 0.055, "square"), (380.0, 0.065, "triangle"), (640.0, 0.10, "sine")],
    "squeak": [(880.0, 0.045, "sine"), (1240.0, 0.065, "sine")],
    "swish": [(620.0, 0.045, "triangle"), (840.0, 0.05, "sine"), (1120.0, 0.09, "sine")],
    "spin": [(320.0, 0.035, "triangle"), (480.0, 0.035, "triangle"), (640.0, 0.05, "triangle")],
    "arcade_beep": [(440.0, 0.04, "square"), (660.0, 0.04, "square"), (880.0, 0.06, "square"), (1320.0, 0.09, "square")],
}


class SoundEngine:

    def __init__(self, enabled: bool = True, volume: float = 0.35):
        self.enabled = bool(enabled)
        self.volume = max(0.0, min(1.0, float(volume)))
        self._cache: dict[tuple[str, int], bytes] = {}
        self._active_wav_buf: bytes | None = None
        self._offscreen = os.environ.get("QT_QPA_PLATFORM", "").lower() == "offscreen"
        self._playing_until = 0.0

    def is_playing(self, now: float | None = None) -> bool:
        t = time.monotonic() if now is None else now
        return t < self._playing_until

    def set_volume(self, volume: float):
        self.volume = max(0.0, min(1.0, float(volume)))

    def close(self):
        if sys.platform == "win32" and not self._offscreen:
            try:
                import winsound
                winsound.PlaySound(None, 0)
            except Exception:
                pass
        self._active_wav_buf = None
        self._cache.clear()

    def get_wav(self, sound_name: str) -> bytes:
        vol_bucket = int(round(self.volume * 20))
        key = (sound_name, vol_bucket)
        if sound_name in JETPACK_CUSTOM_SFX:
            if key not in self._cache:
                self._cache[key] = synthesize_jetpack_sfx(sound_name, vol_bucket / 20.0)
            return self._cache[key]
        recipe = RECIPES.get(sound_name)
        if not recipe:
            return b""
        if key not in self._cache:
            self._cache[key] = synthesize_notes(recipe, vol_bucket / 20.0)
        return self._cache[key]

    def play(self, sound_name: str) -> bool:
        if not self.enabled or self.volume <= 0.01 or self._offscreen:
            return False
        if sys.platform == "win32":
            try:
                wav_bytes = self.get_wav(sound_name)
                if not wav_bytes:
                    return False
                import winsound
                winsound.PlaySound(None, 0)
                self._active_wav_buf = wav_bytes
                winsound.PlaySound(
                    wav_bytes,
                    winsound.SND_MEMORY | winsound.SND_ASYNC | winsound.SND_NODEFAULT,
                )
                if sound_name in JETPACK_CUSTOM_SFX:
                    total_dur = float(JETPACK_CUSTOM_SFX[sound_name])
                else:
                    recipe = RECIPES.get(sound_name) or []
                    total_dur = sum(float(d) for _, d, _ in recipe)
                self._playing_until = time.monotonic() + total_dur + 0.18
                return True
            except Exception:
                return False
        return False

    def play_notes(self, notes: list[tuple[float, float, str]]) -> bool:
        if not self.enabled or self.volume <= 0.01 or self._offscreen or not notes:
            return False
        if sys.platform == "win32":
            try:
                wav_bytes = synthesize_notes(notes, self.volume)
                if not wav_bytes:
                    return False
                import winsound
                winsound.PlaySound(None, 0)
                self._active_wav_buf = wav_bytes
                winsound.PlaySound(
                    wav_bytes,
                    winsound.SND_MEMORY | winsound.SND_ASYNC | winsound.SND_NODEFAULT,
                )
                total_dur = sum(float(d) for _, d, _ in notes)
                self._playing_until = time.monotonic() + total_dur + 0.2
                return True
            except Exception:
                return False
        return False
