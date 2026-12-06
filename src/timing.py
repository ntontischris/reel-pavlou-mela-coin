"""Single clock: VO segment starts (T), absolute word times (W) and the SFX cue list."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# silence before each VO segment; the 1.6 s before segment 2 is the hanging-coin silence
GAPS = [0.6, 0.5, 1.6, 0.5, 0.45, 0.45, 0.45, 0.6]
TAIL = 4.0  # end card hold after the last word


def duration(path: Path) -> float:
    out = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "csv=p=0",
            str(path),
        ],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    return float(out)


def starts() -> list[float]:
    out, at = [], 0.0
    for i, gap in enumerate(GAPS):
        at += gap
        out.append(round(at, 3))
        at += duration(ROOT / f"audio/vo/{i:02d}.mp3")
    return out


VO_START = starts()
_raw = json.loads((ROOT / "audio/vo/words.json").read_text(encoding="utf-8"))
WORDS = [
    [[w, round(a + s0, 3), round(b + s0, 3)] for w, a, b in seg]
    for seg, s0 in zip(_raw, VO_START)
]


def W(seg: int, i: int) -> float:
    return WORDS[seg][i][1]


def W_END(seg: int, i: int) -> float:
    return WORDS[seg][i][2]


_last_end = VO_START[-1] + duration(ROOT / f"audio/vo/{len(GAPS) - 1:02d}.mp3")
T = {
    "A": 0.0,
    **{f"S{i}": s for i, s in enumerate(VO_START)},
    "SIL": round(WORDS[1][-1][2] + 0.1, 3),
    "FLIP": W(2, 1),
    "CARD": round(WORDS[7][-1][2] + 0.3, 3),
    "END": round(_last_end + TAIL, 3),
}


def sfx() -> list[tuple[str, float, float]]:
    """(name, time, volume). Mirrors the visual schedule in js/cues.js."""
    slam = W(0, 0) - 0.02
    flip = T["FLIP"]
    coin_lands = [4.9 + i * 0.62 + 0.55 for i in range(12)]
    out = [
        ("slam", slam, 0.95),
        ("impact_mid", slam + 0.02, 0.7),
        ("thud", W(0, 4) - 0.02, 0.75),
        ("whoosh", 3.62, 0.6),
        ("switch", 3.95, 0.5),
        ("ratchet", W(1, 12) - 0.05, 0.55),
        ("ratchet", W(1, 12) + 0.45, 0.45),
        ("stamp", W_END(1, 12) + 0.05, 0.65),
        ("whoosh", W(1, 15) - 0.05, 0.55),
        ("thud", T["SIL"] - 0.05, 0.55),
        ("riser", flip - 4.0, 0.45),
        ("impact_mid", flip, 0.95),
        ("bloom", flip, 0.7),
        ("shimmer", flip + 0.05, 0.5),
        ("sparkle", flip + 0.1, 0.6),
        ("thud", W(2, 5) + 0.42, 0.5),
        ("coin", W(2, 5) + 0.45, 0.5),
        ("swoosh", W(2, 8) - 0.1, 0.55),
        ("build", W(3, 1) - 0.05, 0.5),
        ("grow", W(3, 5) - 0.05, 0.5),
        ("grow", W(3, 10) - 0.05, 0.45),
        ("birds", W(3, 10) + 0.2, 0.3),
        ("whoosh", T["S4"] - 0.25, 0.5),
        ("swing", W(4, 1) + 0.2, 0.35),
        ("whoosh", W(4, 5) - 0.3, 0.5),
        ("unroll", W(4, 5), 0.55),
        ("whoosh", W(4, 7) - 0.2, 0.5),
        ("roller", W(4, 9), 0.4),
        ("unroll", W(4, 9) + 0.3, 0.45),
        ("whoosh", W(4, 14) - 0.3, 0.5),
        ("switch", W(4, 14) - 0.05, 0.6),
        ("whistle", W(4, 15), 0.4),
        ("kick", W(4, 16), 0.45),
        ("stamp", W_END(4, 16) - 0.1, 0.6),
        ("whoosh", T["S5"] - 0.1, 0.5),
        ("slide", W(5, 8) - 0.1, 0.5),
        ("notch", W(5, 8), 0.7),
        ("slide", W(5, 10) - 0.1, 0.5),
        ("notch", W(5, 10), 0.7),
        ("slide", W(5, 12) - 0.1, 0.5),
        ("notch", W(5, 12), 0.7),
        ("ratchet", W_END(5, 12) - 0.2, 0.5),
        ("stamp", W_END(5, 12) + 0.55, 0.65),
        ("kids", T["S6"] + 0.1, 0.3),
        ("ratchet", W(6, 4) - 0.6, 0.5),
        ("notch", W(6, 4), 0.75),
        ("swing", W(6, 6), 0.35),
        ("cheer", W(6, 10), 0.4),
        ("whoosh", T["S7"] - 0.2, 0.45),
        ("riser", W(7, 5) - 4.0, 0.4),
        ("bloom", W(7, 5), 0.65),
        ("chime", W(7, 7), 0.6),
        ("sparkle", W(7, 7) + 0.1, 0.5),
        ("chime", T["CARD"] + 0.1, 0.5),
        ("sparkle", T["CARD"] + 0.3, 0.45),
    ]
    out += [("coin", at, 0.3) for at in coin_lands]
    out += [("pop", W(4, 0) + i * 0.22, 0.5) for i in range(6)]
    out += [("pop", W(3, 5) + 0.1 + i * 0.22, 0.35) for i in range(5)]
    out += [("coin", W(5, 0) + 0.3 + i * 0.5, 0.22) for i in range(10)]
    return out
