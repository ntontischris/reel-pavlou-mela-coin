"""Update the live viewer page. Usage: python3 status.py "text" [video_path_relative_to_www]"""

import json
import os
import sys
import time

WWW = "/content/www"
os.makedirs(f"{WWW}/stills", exist_ok=True)
stills = sorted(
    f"stills/{f}" for f in os.listdir(f"{WWW}/stills") if f.endswith((".jpg", ".png"))
)
json.dump(
    {
        "text": sys.argv[1] if len(sys.argv) > 1 else "",
        "video": sys.argv[2] if len(sys.argv) > 2 else None,
        "stills": stills,
        "stamp": int(time.time()),
    },
    open(f"{WWW}/status.json", "w"),
    ensure_ascii=False,
)
