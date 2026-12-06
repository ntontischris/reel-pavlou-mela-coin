"""Mix VO + SFX + ducked music into audio/mix.wav (single clock, see timing.py)."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from timing import ROOT, T, VO_START, sfx  # noqa: E402

SR = 48000


def ffmpeg_pcm(args: list[str], data: bytes | None = None) -> bytes:
    return subprocess.run(
        ["ffmpeg", "-v", "error", *args], input=data, check=True, capture_output=True
    ).stdout


def decode(path: Path) -> np.ndarray:
    raw = ffmpeg_pcm(["-i", str(path), "-f", "s16le", "-ac", "2", "-ar", str(SR), "-"])
    return np.frombuffer(raw, dtype=np.int16).reshape(-1, 2).astype(np.float32) / 32768


def place(bus: np.ndarray, clip: np.ndarray, at: float, gain: float) -> None:
    i = int(at * SR)
    n = min(len(clip), len(bus) - i)
    if n > 0:
        bus[i : i + n] += clip[:n] * gain


def fade_out(clip: np.ndarray, length: float, fade: float) -> np.ndarray:
    n = min(len(clip), int(length * SR))
    env = np.clip((n - np.arange(n)) / (fade * SR), 0, 1)
    return clip[:n] * env[:, None]


def compress_voice(voice: np.ndarray) -> np.ndarray:
    fmt = ["-f", "s16le", "-ac", "2", "-ar", str(SR)]
    af = "highpass=f=80,acompressor=threshold=-22dB:ratio=3.5:attack=4:release=90:makeup=3,equalizer=f=3000:t=q:w=1.2:g=2.5"
    raw = (np.clip(voice, -1, 1) * 32767).astype(np.int16).tobytes()
    out = ffmpeg_pcm([*fmt, "-i", "-", "-af", af, *fmt, "-"], raw)
    res = np.frombuffer(out, dtype=np.int16).reshape(-1, 2).astype(np.float32) / 32768
    return np.pad(res, ((0, max(0, len(voice) - len(res))), (0, 0)))[: len(voice)]


def music_bed(n: int, voice: np.ndarray) -> np.ndarray:
    """Hushed and dark through the grey act, near-silent for the hanging coin, swells on the flip; ducked under the voice."""
    music = np.zeros((n, 2), np.float32)
    place(music, decode(ROOT / "audio/music_plus.mp3"), 0.0, 1.0)
    t = np.arange(n) / SR
    mood = np.interp(
        t,
        [0, T["S1"], T["SIL"] - 0.3, T["SIL"] + 0.3, T["FLIP"] - 0.05, T["FLIP"] + 0.3, T["S7"], T["CARD"]],
        [0.45, 0.55, 0.6, 0.12, 0.12, 1.2, 1.0, 1.2],
    )
    level = np.abs(voice).mean(axis=1)
    k = np.ones(int(0.3 * SR), dtype=np.float32) / int(0.3 * SR)
    active = np.convolve((level > 0.01).astype(np.float32), k, mode="same")
    duck = 0.34 - 0.24 * np.clip(active * 1.6, 0, 1)
    fade_in = np.clip(t / 0.4, 0, 1)
    return music * (mood * duck * fade_in)[:, None]


def main() -> None:
    n = int((T["END"] + 0.5) * SR)
    voice, fx = np.zeros((n, 2), np.float32), np.zeros((n, 2), np.float32)
    for i, at in enumerate(VO_START):
        place(voice, decode(ROOT / f"audio/vo/{i:02d}.mp3"), at, 1.0)
    for name, at, vol in sfx():
        clip = decode(ROOT / f"sfx/{name}.mp3")
        if name in ("cheer", "shimmer"):
            clip = fade_out(clip, 2.0, 0.8)
        place(fx, clip, at, vol * 0.8)
    t = np.arange(n) / SR
    fade = np.clip((T["END"] + 0.5 - t) / 1.2, 0, 1)
    mix = (compress_voice(voice) * 1.25 + fx * 0.85 + music_bed(n, voice)) * fade[
        :, None
    ]
    mix /= max(1.0, np.abs(mix).max() / 0.95)
    tmp = ROOT / "audio/mix_raw.wav"
    pcm = (mix * 32767).astype(np.int16).tobytes()
    ffmpeg_pcm(
        ["-y", "-f", "s16le", "-ac", "2", "-ar", str(SR), "-i", "-", str(tmp)], pcm
    )
    ffmpeg_pcm(
        [
            "-y",
            "-i",
            str(tmp),
            "-af",
            "loudnorm=I=-14:TP=-1.2:LRA=11",
            "-ar",
            str(SR),
            str(ROOT / "audio/mix.wav"),
        ]
    )
    tmp.unlink()
    print("mix.wav", f"{n / SR:.1f}s")


if __name__ == "__main__":
    main()
