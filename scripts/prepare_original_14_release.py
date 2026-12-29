#!/usr/bin/env python3
"""Stage one E14 candidate only after published E13 on an earlier Eastern date,
>=20 elapsed hours, Jan 5 2027 or later. Does NOT publish or bypass review.
"""
import json
import re
import shutil
import subprocess
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from check_original_14_asset import ROOT, MP3, PINNED_MP3_SHA256, verify

EPISODE = 14
EASTERN = ZoneInfo("America/New_York")
EARLIEST = datetime(2027, 1, 5, 12, 13, tzinfo=timezone.utc)
STEM = "within-earshot"


def read_manuscript():
    source = (ROOT / "drafts/editorial-rebuild-14.md").read_text(encoding="utf-8")
    def get(pattern):
        match = re.search(pattern, source, re.M | re.S)
        assert match, "Missing E14 manuscript section: " + pattern
        return match.group(1).strip()
    title = get(r"^\*\*Working title:\*\* ([^\n]+)$")
    description = get(r"^\*\*Description:\*\* ([^\n]+)$")
    reflection = get(r"^## Reflection\n\n(.*?)\n\n## Ending").split("\n\n")
    label = get(r"^## Ending\n\n\*\*(.*?)\*\*")
    ending = get(r"^## Ending\n\n\*\*.*?\*\*\n\n(.*?)\n\n## Concept note")
    assert title == "Within earshot" and len(reflection) == 4
    return dict(title=title, description=description, reflection=reflection,
                ending_label=label, ending=ending)


def prepare(now=None):
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        raise ValueError("E14 release-candidate timestamp must have timezone")
    manuscript = read_manuscript()
    score, master = verify()
    assert master["audio_sha256"] == PINNED_MP3_SHA256
    assert master["publication"] == "NOT AUTHORIZED BY THIS WORKFLOW"
    now_utc = now.astimezone(timezone.utc)
    path = ROOT / "data/episodes.json"
    before_bytes = path.read_bytes()
    published = json.loads(before_bytes)
    if len(published) >= EPISODE:
        if published[13]["title"] != manuscript["title"]:
            raise RuntimeError("STOP: published E14 is not the pinned original")
        print("SKIP: E14 already published, duplicate forbidden")
        return False
    if len(published) != 13 or [e["number"] for e in published] != list(range(1, 14)):
        print("SKIP: exactly E01-E13 must already be published in order")
        return False
    last = published[-1]
    if last["number"] != 13 or last["title"] != "The best site is already occupied":
        raise RuntimeError("STOP: preceding E13 is not the source-locked original")
    previous = datetime.fromisoformat(last["published_at"].replace("Z", "+00:00"))
    if now_utc < EARLIEST:
        print("SKIP: E14 cannot stage before Jan 5 2027")
        return False
    if (now_utc - previous).total_seconds() < 20 * 3600:
        print("SKIP: E14 spacing must be at least 20 elapsed hours")
        return False
    if previous.astimezone(EASTERN).date() >= now_utc.astimezone(EASTERN).date():
        print("SKIP: E14 requires a different Eastern calendar day")
        return False
    assert json.loads((ROOT / "data/release-ready.json").read_text()) == []
    assert json.loads((ROOT / "data/release-control.json").read_text())["enabled"] is False
    for name in ("publish-trial.yml", "replenish-trial.yml", "render-trial.yml"):
        assert not (ROOT / ".github/workflows" / name).exists()
    date = now_utc.astimezone(EASTERN).strftime("%Y-%m-%d")
    output = ROOT / f"{date}-14-{STEM}-spacious-v4.mp3"
    if output.exists():
        raise RuntimeError("STOP: E14 public filename already exists")
    seconds = round(master["duration_seconds"])
    entry = {
        "number": 14, "status": "published", **manuscript,
        "guid": "living-patterns-original-episode-14-2027",
        "published_at": now_utc.isoformat().replace("+00:00", "Z"),
        "updated_at": now_utc.isoformat().replace("+00:00", "Z"),
        "audio": output.name, "duration": f"{seconds // 60}:{seconds % 60:02d}",
        "tags": ["waiting place", "attention", "freedom of movement"],
        "related": [5, 11],
        "concept_note": (
            "An independent reflection on Christopher Alexander and collaborators, "
            "A Pattern Language (1977), pattern 150, A Place to Wait. "
            "A waiting place can allow both activity and quiet within reach of a summons."
        ),
    }
    shutil.copyfile(MP3, output)
    try:
        path.write_text(json.dumps(published + [entry], indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8")
        subprocess.run(["python3", "scripts/build.py"], cwd=ROOT, check=True)
        subprocess.run(["python3", "scripts/build.py", "--check"], cwd=ROOT, check=True)
        after = json.loads(path.read_text(encoding="utf-8"))
        assert after[:-1] == published and after[-1] == entry
        assert json.loads((ROOT / "data/release-ready.json").read_text()) == []
        assert json.loads((ROOT / "data/release-control.json").read_text())["enabled"] is False
    except Exception:
        path.write_bytes(before_bytes)
        output.unlink(missing_ok=True)
        raise
    print("STAGED E14 FOR PROTECTED-MAIN PR REVIEW, NOT LIVE", entry["published_at"], output.name)
    return True


if __name__ == "__main__":
    prepare()
