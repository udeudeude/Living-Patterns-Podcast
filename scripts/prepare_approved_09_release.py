#!/usr/bin/env python3
"""Stage ONLY source-pinned, individually approved Episode 9 for protected-main PR.

This file can never publish itself. It refuses dates before 2026-12-31 UTC,
an absent/different Episode 8, insufficient 20-hour spacing, a second release
on the same Eastern date, altered approved words/MP3, enabled old batch
reserve, duplicated episode, or any attempt to replace published audio.
"""
import json
import re
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from check_approved_09_asset import ROOT, MP3, APPROVED_MP3_SHA256, verify

EASTERN = ZoneInfo("America/New_York")
EPISODE = 9
EARLIEST = datetime(2026, 12, 31, 12, 13, tzinfo=timezone.utc)
NAME_STEM = "give-the-room-another-direction-of-light"
TARGET_STEM = "let-privacy-arrive-gradually"

def read_manuscript():
    text = (ROOT / "drafts/editorial-rebuild-09.md").read_text(encoding="utf-8")
    def extract(regex):
        match = re.search(regex, text, re.M | re.S)
        assert match is not None, "Approved Episode 9 passage missing: " + regex
        return match.group(1).strip()
    title = extract(r"^\*\*Working title:\*\* ([^\n]+)$")
    description = extract(r"^\*\*Description \(editorial metadata, not spoken\):\*\* ([^\n]+)$")
    reflection = extract(r"^## Reflection\n\n(.*?)\n\n## Ending").split("\n\n")
    label = extract(r"^## Ending\n\n\*\*(.*?)\*\*")
    ending = extract(r"^## Ending\n\n\*\*.*?\*\*\n\n(.*?)\n\n## Concept note")
    assert title == "Let Privacy Arrive Gradually" and len(reflection) == 4
    return dict(title=title, description=description, reflection=reflection,
                ending_label=label, ending=ending)

def prepare(now=None):
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        raise ValueError("Release timestamp must be timezone-aware")
    script = read_manuscript()
    score, master = verify()  # includes source blob, each line, MP3 SHA and fixed-gain license check
    now_utc = now.astimezone(timezone.utc)
    path = ROOT / "data/episodes.json"
    original_bytes = path.read_bytes()
    existing = json.loads(original_bytes)
    if len(existing) >= EPISODE:
        if existing[8]["title"] != script["title"]:
            raise RuntimeError("STOP: published episode 9 is different from approved source")
        print("SKIP: Episode 9 already published, duplicate release refused")
        return False
    if len(existing) != 8 or [e["number"] for e in existing] != list(range(1, EPISODE)):
        print("SKIP: Episode 8 not yet published, or publication order not poised at 9")
        return False
    last = existing[-1]
    if last["number"] != 8 or last["title"] != "Give the room another direction of light":
        raise RuntimeError("STOP: previously published Episode 8 does not match approved title")
    previous = datetime.fromisoformat(last["published_at"].replace("Z", "+00:00"))
    if now_utc < EARLIEST:
        print("SKIP: Episode 9 is not eligible before Dec 31 2026")
        return False
    if (now_utc - previous).total_seconds() < 20 * 3600:
        print("SKIP: minimum 20-hour gap since approved Episode 8 not elapsed")
        return False
    if previous.astimezone(EASTERN).date() >= now_utc.astimezone(EASTERN).date():
        print("SKIP: Episode 8 already published on same Eastern day")
        return False
    date = now_utc.astimezone(EASTERN).strftime("%Y-%m-%d")
    target = f"{date}-09-{TARGET_STEM}-spacious-v4.mp3"
    output = ROOT / target
    if output.exists():
        raise RuntimeError("STOP: stale candidate audio path already exists")
    duration = round(master["duration_seconds"])
    ambient = master["atmosphere"]
    approved = {
        "number": EPISODE, "status": "published", **script,
        "guid": "living-patterns-approved-episode-09-2026-12-31",
        "published_at": now_utc.isoformat().replace("+00:00", "Z"),
        "updated_at": now_utc.isoformat().replace("+00:00", "Z"),
        "audio": target, "duration": f"{duration // 60}:{duration % 60:02d}",
        "tags": ["intimacy gradient", "privacy", "degrees of welcome"],
        "related": [5, 8],
        "concept_note": (
            "An original reflection after Christopher Alexander and collaborators, "
            "A Pattern Language (1977), pattern 127, Intimacy Gradient: "
            "a sequence of degrees of welcome is more humane than binary inclusion."
        ),
        "ambience": {
            "label": ambient["label"], "creator": ambient["creator"],
            "source_url": ambient["source_url"], "license": ambient["license"],
            "license_url": ambient.get("license_url") or "",
        },
    }
    assert APPROVED_MP3_SHA256 == master["audio_sha256"]
    assert json.loads((ROOT / "data/release-ready.json").read_text()) == []
    assert json.loads((ROOT / "data/release-control.json").read_text())["enabled"] is False
    shutil.copyfile(MP3, output)
    try:
        path.write_text(json.dumps(existing + [approved], indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8")
        subprocess.run(["python3", "scripts/build.py"], cwd=ROOT, check=True)
        subprocess.run(["python3", "scripts/build.py", "--check"], cwd=ROOT, check=True)
        after = json.loads(path.read_text(encoding="utf-8"))
        assert after[:-1] == existing, "Earlier published manuscripts were changed"
        assert after[-1] == approved
        assert json.loads((ROOT / "data/release-ready.json").read_text()) == []
        assert json.loads((ROOT / "data/release-control.json").read_text())["enabled"] is False
    except Exception:
        path.write_bytes(original_bytes)
        output.unlink(missing_ok=True)
        raise
    print("STAGED REVIEW-ONLY EPISODE 9", target, approved["published_at"], approved["title"])
    return True

if __name__ == "__main__":
    prepare()
