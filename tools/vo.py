"""Generate narration segments (Angelos, eleven_v4) into audio/vo/NN.mp3; skips existing files."""

from __future__ import annotations

import json
import sys
import urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import eleven  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
VOICE = "WAiDT3LdFjZHIgDuqoqD"  # Angelos - Warm & Expressive Narrator (el)
SEGMENTS = [
    "[serious] Δάνειο. Η λέξη που φοβόμαστε.",
    "Μέχρι σήμερα, ο Δήμος δανειζόταν για να καλύψει υποχρεώσεις. Το δύο χιλιάδες είκοσι τέσσερα πληρώσαμε εξακόσιες δώδεκα χιλιάδες ευρώ σε δόσεις.",
    "[confident] Για πρώτη φορά, ο Δήμος δανείζεται για έργα. Αναπτυξιακό δάνειο.",
    "Έτσι μεγαλώνει κάθε μεγάλη επιχείρηση: επενδύει σήμερα σε κάτι που αποδίδει για χρόνια.",
    "Δεκαοκτώ παιδικές χαρές. Πάνω από ογδόντα δρόμοι, εκατόν ογδόντα χιλιάδες τετραγωνικά ασφάλτου. Πάνω από έντεκα αθλητικοί χώροι.",
    "Και τα έργα αποδίδουν. Λιγότερα κάθε χρόνο για φθορές, για συντηρήσεις, για επισκευές.",
    "Η αποπληρωμή ξεκινά το δύο χιλιάδες είκοσι εννιά. Τα έργα, τα βλέπουμε από σήμερα.",
    "[warmly] Το ερώτημα δεν είναι αν δανειζόμαστε. Είναι για τι.",
]


def main() -> None:
    only = {int(a) for a in sys.argv[1:]}
    for i, text in enumerate(SEGMENTS):
        out = ROOT / "audio" / "vo" / f"{i:02d}.mp3"
        if out.exists() and i not in only:
            continue
        try:
            eleven.post_json(
                f"/text-to-speech/{VOICE}?output_format=mp3_44100_128",
                {"text": text, "model_id": "eleven_v4", "language_code": "el"},
                out,
                180,
            )
            print("vo", i)
        except urllib.error.HTTPError as e:
            sys.exit(f"vo {i}: HTTP {e.code} {e.read()[:300]!r}")
    (ROOT / "audio" / "vo" / "segments.json").write_text(
        json.dumps(SEGMENTS, ensure_ascii=False, indent=1), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
