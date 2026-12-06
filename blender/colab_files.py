"""Move files to/from a Colab runtime through its proxy (Jupyter contents API).

Usage:
  COLAB_URL=... COLAB_TOKEN=... python colab_files.py put <local> <remote/dir>
  COLAB_URL=... COLAB_TOKEN=... python colab_files.py get <remote/path> <local>
Remote paths are absolute without the leading slash, e.g. content/motion.
"""

from __future__ import annotations

import base64
import json
import os
import sys
import urllib.request
from pathlib import Path

URL = os.environ["COLAB_URL"].rstrip("/")
HDR = {"X-Colab-Runtime-Proxy-Token": os.environ["COLAB_TOKEN"]}
CHUNK = 30 * 1024 * 1024


def request(method: str, path: str, body: dict | None = None) -> bytes:
    data = json.dumps(body).encode() if body is not None else None
    headers = {**HDR, **({"content-type": "application/json"} if data else {})}
    req = urllib.request.Request(
        f"{URL}/{path}", data=data, headers=headers, method=method
    )
    with urllib.request.urlopen(req, timeout=600) as r:
        return r.read()


def mkdirs(remote_dir: str) -> None:
    parts = remote_dir.strip("/").split("/")
    for i in range(1, len(parts) + 1):
        sub = "/".join(parts[:i])
        try:
            request("PUT", f"api/contents/{sub}", {"type": "directory"})
        except urllib.error.HTTPError as e:
            if e.code not in (409,):
                raise


def put(local: str, remote_dir: str) -> None:
    mkdirs(remote_dir)
    raw = Path(local).read_bytes()
    target = f"api/contents/{remote_dir.strip('/')}/{Path(local).name}"
    pieces = [raw[i : i + CHUNK] for i in range(0, len(raw), CHUNK)] or [b""]
    for n, piece in enumerate(pieces, 1):
        body = {
            "type": "file",
            "format": "base64",
            "content": base64.b64encode(piece).decode(),
        }
        if len(pieces) > 1:
            body["chunk"] = -1 if n == len(pieces) else n
        request("PUT", target, body)
    print(f"put {local} -> /{remote_dir}/{Path(local).name} ({len(raw) / 1e6:.1f} MB)")


def get(remote: str, local: str) -> None:
    Path(local).parent.mkdir(parents=True, exist_ok=True)
    Path(local).write_bytes(request("GET", f"files/{remote.strip('/')}"))
    print(f"got /{remote} -> {local}")


if __name__ == "__main__":
    cmd, a, b = sys.argv[1:4]
    {"put": put, "get": get}[cmd](a, b)
