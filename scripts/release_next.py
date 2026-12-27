#!/usr/bin/env python3
"""Fail-closed selection for a ten-day Living Patterns release.

This module does not publish anything. It verifies the staged reserve and
produces the next canonical episode entry for a separate protected-branch PR.
"""
import json
import hashlib
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIRST, LAST = 7, 16

def select_next(published, staged, now):
    numbers = {e["number"] for e in published if e.get("status") == "published"}
    if len(numbers) != len(published) or any(n > LAST or n < 1 for n in numbers):
        raise ValueError("Unexpected published episode inventory")
    if not set(range(1, 7)).issubset(numbers):
        raise ValueError("Original published episodes missing")
    released = sorted(n for n in numbers if FIRST <= n <= LAST)
    if released != list(range(FIRST, FIRST + len(released))):
        raise ValueError("Non-contiguous trial publication")
    if len(released) == LAST - FIRST + 1:
        return None
    next_number = FIRST + len(released)
    matches = [e for e in staged if e.get("number") == next_number]
    if len(matches) != 1:
        raise ValueError("Next episode missing or duplicated")
    episode = dict(matches[0])
    if episode.get("status") != "ready" or episode.get("editorial_verified") is not True:
        raise ValueError("Editorial approval missing")
    if episode.get("audio_verified") is not True or episode.get("pronunciation_verified") is not True:
        raise ValueError("Audio approval missing")
    if not episode.get("source_ledger") or not episode.get("ambience_reviewed"):
        raise ValueError("Source/ambience review missing")
    if episode.get("audio") is None or not (ROOT / episode["audio"]).is_file():
        raise ValueError("Audio asset missing")
    audio = ROOT / episode["audio"]
    if audio.resolve().parent != ROOT or not audio.name.endswith("-spacious-v4.mp3"):
        raise ValueError("Unrecognized audio asset path")
    if audio.stat().st_size < 700000:
        raise ValueError("Audio asset implausibly small")
    digest = hashlib.sha256(audio.read_bytes()).hexdigest()
    if digest != episode.get("audio_sha256"):
        raise ValueError("Audio checksum mismatch")
    required = ("title", "description", "reflection", "ending", "ending_label",
                "guid", "duration", "tags", "concept_note", "audio")
    if any(not episode.get(key) for key in required):
        raise ValueError("Incomplete canonical metadata")
    episode["status"] = "published"
    episode["published_at"] = now.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
    episode["updated_at"] = episode["published_at"]
    for field in ("editorial_verified", "audio_verified", "pronunciation_verified",
                  "source_ledger", "ambience_reviewed"):
        episode.pop(field, None)
    episode.pop("audio_sha256", None)
    return episode

def main():
    control = json.loads((ROOT / "data/release-control.json").read_text())
    if not (control.get("enabled") is True and control.get("first") == FIRST and control.get("last") == LAST):
        raise SystemExit("STOP: release gate disabled or changed")
    published = json.loads((ROOT / "data/episodes.json").read_text())
    staged = json.loads((ROOT / "data/release-ready.json").read_text())
    item = select_next(published, staged, datetime.now(timezone.utc))
    if item is None:
        print("STOP: trial completed at episode 16")
        return
    print(json.dumps(item, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
