"""Assemble index.html from src/index.tpl: fonts, timing, words, render settings, inlined JS.

Render settings via env vars:  REEL_MB (motion-blur samples, 1 = off, Studio default),
REEL_SHUTTER (1/x seconds), REEL_FPS (grain refresh, capped at 24 Hz).
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from timing import ROOT, T, WORDS  # noqa: E402

MB_SAMPLES = int(os.environ.get("REEL_MB", "1"))
SHUTTER = 1 / float(os.environ.get("REEL_SHUTTER", "60"))
FPS = int(os.environ.get("REEL_FPS", "30"))

JS = [
    "kit",
    "post-shaders",
    "post",
    "sky",
    "cues",
    "camera",
    "fx",
    "mascot",
    "roller",
    "toys",
    "glyphs",
    "tint",
    "sites",
    "town",
    "hoods",
    "paving",
    "world",
    "plaza",
    "director",
    "captions",
    "timeline",
]
SECTIONS = {"hud": ("A", "S4"), "s-w": ("S4", "S5"), "s-sv": ("S5", "CARD"), "s-end": ("CARD", "END")}


def main() -> None:
    html = (ROOT / "src/index.tpl").read_text(encoding="utf-8")
    rep = {
        "__FONTFACE__": (ROOT / "fonts/fontface.css").read_text(encoding="utf-8"),
        "__SCRIPTS__": "\n".join(f'    <script src="js/{n}.js"></script>' for n in JS),
        "__END__": str(T["END"]),
        "__REEL_T__": json.dumps(T),
        "__REEL_W__": json.dumps(WORDS, ensure_ascii=False, separators=(",", ":")),
        "__FX__": json.dumps(
            {"mb": MB_SAMPLES, "shutter": round(SHUTTER, 6), "fps": FPS}
        ),
        **{
            f"__D_{sid}__": str(round(T[b] - T[a], 3))
            for sid, (a, b) in SECTIONS.items()
        },
        **{f"__T_{k}__": str(v) for k, v in T.items()},
    }
    for k, v in rep.items():
        html = html.replace(k, v)
    for name in JS:
        html = html.replace(
            f'<script src="js/{name}.js"></script>',
            "<script>\n"
            + (ROOT / f"js/{name}.js").read_text(encoding="utf-8")
            + "</script>",
        )
    (ROOT / "index.html").write_text(html, encoding="utf-8")
    print("index.html built")


if __name__ == "__main__":
    main()
