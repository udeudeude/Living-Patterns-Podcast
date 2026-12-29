#!/usr/bin/env python3
"""Prepare *only* the individually approved E08 release, never the withdrawn reserve.

Publishes nothing directly. Writes a single checked candidate in the checkout;
GitHub Actions puts it on an unprotected branch for a separately reviewed PR.
Fails closed on an early date, gap <20 hours, another release that day, or edits
to earlier episodes. Does not automatically approve or release E09-E16.
"""
import json
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo
from check_approved_08_asset import ROOT, AUDIO, APPROVED_AUDIO_SHA256, verify

EASTERN = ZoneInfo("America/New_York")
EPISODE = 8


def prepare(now=None):
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        raise ValueError("A timezone-aware time is required")
    script, score, master = verify()
    data_path = ROOT / "data/episodes.json"
    original_bytes = data_path.read_bytes()
    existing = json.loads(original_bytes)
    if len(existing) >= EPISODE:
        print("SKIP: approved episode 8 already released; never release it twice")
        return False
    if [e["number"] for e in existing] != list(range(1, EPISODE)):
        raise RuntimeError("STOP: publication is no longer poised at episode 8")
    last = existing[-1]
    previous = datetime.fromisoformat(last["published_at"].replace("Z", "+00:00"))
    now_utc = now.astimezone(timezone.utc)
    if (now_utc - previous).total_seconds() < 20 * 3600:
        print("SKIP: 20-hour spacing after previous episode has not elapsed")
        return False
    if previous.astimezone(EASTERN).date() >= now_utc.astimezone(EASTERN).date():
        print("SKIP: a release already occurred this Eastern calendar day")
        return False
    if now_utc < datetime(2026, 12, 30, 12, 13, tzinfo=timezone.utc):
        print("SKIP: episode 8 must not be published on December 29")
        return False

    date = now_utc.astimezone(EASTERN).strftime("%Y-%m-%d")
    target = f"{date}-08-give-the-room-another-direction-of-light-spacious-v4.mp3"
    final_audio = ROOT / target
    if final_audio.exists():
        raise RuntimeError("STOP: candidate filename already exists without a publication entry")
    atmo = master["atmosphere"]
    duration = round(master["duration_seconds"])
    candidate = {
        "number": EPISODE, "status": "published",
        "title": script["title"], "description": script["description"],
        "reflection": script["reflection"], "ending_label": script["ending_label"],
        "ending": script["ending"],
        "guid": "living-patterns-approved-episode-08-2026-12-30",
        "published_at": now_utc.isoformat().replace("+00:00", "Z"),
        "updated_at": now_utc.isoformat().replace("+00:00", "Z"),
        "audio": target,
        "duration": f"{duration // 60}:{duration % 60:02d}",
        "tags": ["light on two sides", "glare", "inhabited rooms"],
        "related": [2, 5],
        "concept_note": (
            "From Christopher Alexander and collaborators, A Pattern Language (1977), "
            "pattern 159, Light on Two Sides of Every Room, pp. 746-751. "
            "Light from several directions reduces glare and lets people face one another."
        ),
        "ambience": {
            "label": atmo["label"], "creator": atmo["creator"],
            "source_url": atmo["source_url"], "license": atmo["license"],
            "license_url": atmo.get("license_url") or "",
        },
    }
    assert candidate["title"] != "A window is not merely a hole"
    assert APPROVED_AUDIO_SHA256 == master["audio_sha256"]
    assert all(e == previous_entry for e, previous_entry in zip(
        json.loads(original_bytes), existing
    ))
    # Copy the *exact approved* audio master instead of re-rendering from a rejected draft.
    shutil.copyfile(AUDIO, final_audio)
    try:
        data_path.write_text(json.dumps(existing + [candidate], indent=2, ensure_ascii=False) + "\n",
                             encoding="utf-8")
        subprocess.run(["python3", "scripts/build.py"], cwd=ROOT, check=True)
        subprocess.run(["python3", "scripts/build.py", "--check"], cwd=ROOT, check=True)
        after = json.loads(data_path.read_text(encoding="utf-8"))
        assert after[:-1] == existing, "Earlier published scripts must remain unchanged"
        assert after[-1] == candidate
        assert json.loads((ROOT / "data/release-ready.json").read_text()) == []
        assert json.loads((ROOT / "data/release-control.json").read_text())["enabled"] is False
    except Exception:
        # No partial release may be persisted by a failed builder.
        data_path.write_bytes(original_bytes)
        final_audio.unlink(missing_ok=True)
        raise
    print("STAGED PR ONLY, NOT RELEASED", candidate["number"], candidate["title"],
          candidate["published_at"], candidate["audio"])
    return True


if __name__ == "__main__":
    prepare()
