"""Tiny ElevenLabs helper. Key: env ELEVENLABS_API_KEY, else the file named by ELEVEN_KEY_FILE
(default ~/.secrets/elevenlabs.txt). The key is never printed."""
from __future__ import annotations
import json, os, urllib.request, uuid
from pathlib import Path

API = "https://api.elevenlabs.io/v1"

def key() -> str:
    env = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if env:
        return env
    f = Path(os.environ.get("ELEVEN_KEY_FILE", Path.home() / ".secrets" / "elevenlabs.txt"))
    if not f.exists():
        raise SystemExit("ElevenLabs key missing: set ELEVENLABS_API_KEY (or ELEVEN_KEY_FILE)")
    return f.read_text(encoding="utf-8").strip()

def post_json(path: str, body: dict, out: Path, timeout: int = 600) -> None:
    req = urllib.request.Request(f"{API}{path}", data=json.dumps(body).encode(),
                                 headers={"xi-api-key": key(), "Content-Type": "application/json"})
    out.write_bytes(urllib.request.urlopen(req, timeout=timeout).read())

def transcribe(mp3: Path) -> dict:
    b = "----" + uuid.uuid4().hex
    head = (f"--{b}\r\nContent-Disposition: form-data; name=\"model_id\"\r\n\r\nscribe_v1\r\n"
            f"--{b}\r\nContent-Disposition: form-data; name=\"language_code\"\r\n\r\nel\r\n"
            f"--{b}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"a.mp3\"\r\nContent-Type: audio/mpeg\r\n\r\n").encode()
    body = head + mp3.read_bytes() + f"\r\n--{b}--\r\n".encode()
    req = urllib.request.Request(f"{API}/speech-to-text", data=body,
                                 headers={"xi-api-key": key(), "Content-Type": f"multipart/form-data; boundary={b}"})
    return json.load(urllib.request.urlopen(req, timeout=180))
