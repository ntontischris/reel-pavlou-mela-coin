"""Word timings per VO segment -> audio/vo/words.json [[ [word,start,end], ... ], ...]."""
from __future__ import annotations
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import eleven
ROOT = Path(__file__).resolve().parent.parent
segs = json.loads((ROOT / "audio/vo/segments.json").read_text(encoding="utf-8"))
out = []
for i in range(len(segs)):
    j = eleven.transcribe(ROOT / f"audio/vo/{i:02d}.mp3")
    words = [[w["text"], round(w["start"], 3), round(w["end"], 3)] for w in j["words"] if w.get("type") == "word"]
    out.append(words)
    print(i, j["text"])
(ROOT / "audio/vo/words.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
