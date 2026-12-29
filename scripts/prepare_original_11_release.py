#!/usr/bin/env python3
"""Prepare a single source-locked original E11 candidate on a separate branch.

No publication; requires published exact E10, >=20 hours, a new Eastern day,
January 2 2027 or later, immutable MP3 and permanently disabled bulk reserve.
"""
import json
import re
import shutil
import subprocess
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from check_original_11_asset import ROOT, MP3, PINNED_MP3_SHA256, verify

EPISODE = 11
EASTERN = ZoneInfo("America/New_York")
EARLIEST = datetime(2027, 1, 2, 12, 13, tzinfo=timezone.utc)
STEM = "a-bridge-for-five-minutes"


def read_manuscript():
    source = (ROOT / "drafts/editorial-rebuild-11.md").read_text(encoding="utf-8")
    def get(pattern):
        match = re.search(pattern, source, re.M | re.S)
        assert match, "Missing original E11 manuscript section: " + pattern
        return match.group(1).strip()
    title = get(r"^\*\*Working title:\*\* ([^\n]+)$")
    description = get(r"^\*\*Description:\*\* ([^\n]+)$")
    reflection = get(r"^## Reflection\n\n(.*?)\n\n## Ending").split("\n\n")
    label = get(r"^## Ending\n\n\*\*(.*?)\*\*")
    ending = get(r"^## Ending\n\n\*\*.*?\*\*\n\n(.*?)\n\n## Concept note")
    assert title == "A bridge for five minutes" and len(reflection) == 4
    return dict(title=title, description=description, reflection=reflection,
                ending_label=label, ending=ending)


def prepare(now=None):
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        raise ValueError("Release candidate needs timezone-aware timestamp")
    manuscript = read_manuscript()
    score, master = verify()
    assert master["audio_sha256"] == PINNED_MP3_SHA256
    assert master["publication"] == "NOT AUTHORIZED BY THIS WORKFLOW"
    now_utc = now.astimezone(timezone.utc)
    path = ROOT / "data/episodes.json"
    before_bytes = path.read_bytes()
    published = json.loads(before_bytes)
    if len(published) >= EPISODE:
        if published[10]["title"] != manuscript["title"]:
            raise RuntimeError("STOP: published E11 differs from pinned original")
        print("SKIP: E11 already published, duplicate forbidden")
        return False
    if len(published) != 10 or [e["number"] for e in published] != list(range(1, 11)):
        print("SKIP: original E10 must already be published; cannot stage E11")
        return False
    last = published[-1]
    if last["number"] != 10 or last["title"] != "Let the chairs disagree":
        raise RuntimeError("STOP: preceding original E10 title does not match")
    previous = datetime.fromisoformat(last["published_at"].replace("Z", "+00:00"))
    if now_utc < EARLIEST:
        print("SKIP: E11 cannot release before Jan 2 2027")
        return False
    if (now_utc - previous).total_seconds() < 20 * 3600:
        print("SKIP: minimum 20 elapsed hours after E10 not yet reached")
        return False
    if previous.astimezone(EASTERN).date() >= now_utc.astimezone(EASTERN).date():
        print("SKIP: Eastern calendar date matches preceding E10")
        return False
    assert json.loads((ROOT / "data/release-ready.json").read_text()) == []
    assert json.loads((ROOT / "data/release-control.json").read_text())["enabled"] is False
    date = now_utc.astimezone(EASTERN).strftime("%Y-%m-%d")
    output = ROOT / f"{date}-11-{STEM}-spacious-v4.mp3"
    if output.exists():
        raise RuntimeError("STOP: public E11 audio destination already exists")
    seconds = round(master["duration_seconds"])
    entry = {
        "number": 11, "status": "published", **manuscript,
        "guid": "living-patterns-original-episode-11-2027",
        "published_at": now_utc.isoformat().replace("+00:00", "Z"),
        "updated_at": now_utc.isoformat().replace("+00:00", "Z"),
        "audio": output.name, "duration": f"{seconds // 60}:{seconds % 60:02d}",
        "tags": ["adventure playground", "children's authorship", "improvisation"],
        "related": [6, 10],
        "concept_note": (
            "An original reflection after Christopher Alexander and collaborators, "
            "A Pattern Language (1977), pattern 73, Adventure Playground: "
            "children need suitable loose materials they can rearrange and reinvent."
        ),
    }
    shutil.copyfile(MP3, output)
    try:
        path.write_text(json.dumps(published + [entry], indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8")
        subprocess.run(["python3", "scripts/build.py"], cwd=ROOT, check=True)
        subprocess.run(["python3", "scripts/build.py", "--check"], cwd=ROOT, check=True)
        result = json.loads(path.read_text(encoding="utf-8"))
        assert result[:-1] == published and result[-1] == entry
        assert json.loads((ROOT / "data/release-ready.json").read_text()) == []
        assert json.loads((ROOT / "data/release-control.json").read_text())["enabled"] is False
    except Exception:
        path.write_bytes(before_bytes)
        output.unlink(missing_ok=True)
        raise
    print("STAGED ORIGINAL E11 FOR PROTECTED PR REVIEW, NOT LIVE", entry["published_at"], output.name)
    return True


if __name__ == "__main__":
    prepare()
