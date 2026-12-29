#!/usr/bin/env python3
"""Stage ONLY original source-pinned Episode 10 for an independently reviewed PR.

Never writes to protected main, never activates withdrawn bulk reservations,
and never releases before approved E09 or before Jan 1 2027, Eastern next
day, and >=20 elapsed hours since the previous published episode.
"""
import json
import re
import shutil
import subprocess
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from check_original_10_asset import ROOT, MP3, ORIGINAL_MP3_SHA256, verify

EASTERN = ZoneInfo("America/New_York")
EPISODE = 10
EARLIEST = datetime(2027, 1, 1, 12, 13, tzinfo=timezone.utc)
TARGET_STEM = "let-the-chairs-disagree"


def read_manuscript():
    text = (ROOT / "drafts/editorial-rebuild-10.md").read_text(encoding="utf-8")
    def extract(regex):
        match = re.search(regex, text, re.M | re.S)
        assert match, "Original E10 section missing: " + regex
        return match.group(1).strip()
    title = extract(r"^\*\*Working title:\*\* ([^\n]+)$")
    description = extract(r"^\*\*Description:\*\* ([^\n]+)$")
    reflection = extract(r"^## Reflection\n\n(.*?)\n\n## Ending").split("\n\n")
    label = extract(r"^## Ending\n\n\*\*(.*?)\*\*")
    ending = extract(r"^## Ending\n\n\*\*.*?\*\*\n\n(.*?)\n\n## Concept note")
    assert title == "Let the chairs disagree" and len(reflection) == 4
    return dict(title=title, description=description, reflection=reflection,
                ending_label=label, ending=ending)


def prepare(now=None):
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        raise ValueError("Require timezone-aware timestamp")
    script = read_manuscript()
    score, master = verify()
    assert master["audio_sha256"] == ORIGINAL_MP3_SHA256
    assert master["number"] == 10 and master["publication"] == "NOT AUTHORIZED BY THIS WORKFLOW"
    assert master["atmosphere"]["key"] == "no ambience"
    now_utc = now.astimezone(timezone.utc)
    path = ROOT / "data/episodes.json"
    original = path.read_bytes()
    episodes = json.loads(original)
    if len(episodes) >= EPISODE:
        if episodes[9]["title"] != script["title"]:
            raise RuntimeError("STOP: existing published E10 is different")
        print("SKIP: E10 already released; refuse duplicate")
        return False
    if len(episodes) != 9 or [e["number"] for e in episodes] != list(range(1, 10)):
        print("SKIP: exact approved E09 must already be published before E10")
        return False
    last = episodes[-1]
    if last["title"] != "Let Privacy Arrive Gradually" or last["number"] != 9:
        raise RuntimeError("STOP: prior E09 does not match user-approved script")
    previous = datetime.fromisoformat(last["published_at"].replace("Z", "+00:00"))
    if now_utc < EARLIEST:
        print("SKIP: original E10 release cannot precede January 1 2027")
        return False
    if (now_utc - previous).total_seconds() < 20 * 3600:
        print("SKIP: previous approved E09 is less than 20 elapsed hours old")
        return False
    if previous.astimezone(EASTERN).date() >= now_utc.astimezone(EASTERN).date():
        print("SKIP: same Eastern calendar day as previous episode")
        return False
    assert json.loads((ROOT / "data/release-ready.json").read_text()) == []
    assert json.loads((ROOT / "data/release-control.json").read_text())["enabled"] is False
    date = now_utc.astimezone(EASTERN).strftime("%Y-%m-%d")
    filename = f"{date}-10-{TARGET_STEM}-spacious-v4.mp3"
    dest = ROOT / filename
    if dest.exists():
        raise RuntimeError("STOP: untracked existing Episode 10 public MP3 filename")
    seconds = round(master["duration_seconds"])
    item = {
        "number": 10, "status": "published", **script,
        "guid": "living-patterns-original-episode-10-2027",
        "published_at": now_utc.isoformat().replace("+00:00", "Z"),
        "updated_at": now_utc.isoformat().replace("+00:00", "Z"),
        "audio": filename, "duration": f"{seconds // 60}:{seconds % 60:02d}",
        "tags": ["different chairs", "changing bodies", "informal rooms"],
        "related": [6, 9],
        "concept_note": (
            "An original interpretation of Christopher Alexander and collaborators, "
            "A Pattern Language (1977), pattern 251, Different Chairs: different postures "
            "and changing bodily needs require varied seating."
        ),
    }
    shutil.copyfile(MP3, dest)
    try:
        path.write_text(json.dumps(episodes + [item], indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8")
        subprocess.run(["python3", "scripts/build.py"], cwd=ROOT, check=True)
        subprocess.run(["python3", "scripts/build.py", "--check"], cwd=ROOT, check=True)
        after = json.loads(path.read_text(encoding="utf-8"))
        assert after[:-1] == episodes and after[-1] == item
        assert json.loads((ROOT / "data/release-ready.json").read_text()) == []
        assert json.loads((ROOT / "data/release-control.json").read_text())["enabled"] is False
    except Exception:
        path.write_bytes(original)
        dest.unlink(missing_ok=True)
        raise
    print("STAGED UNPUBLISHED E10 PR CANDIDATE ONLY", item["published_at"], filename)
    return True


if __name__ == "__main__":
    prepare()
