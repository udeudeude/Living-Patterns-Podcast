#!/usr/bin/env python3
"""End-to-end offline rehearsal of tomorrow's single-approved-episode release.

Runs *only in an ephemeral CI checkout* after other canonical checks; no git
commit/push, and no scheduled/publication action. Test only approved E08, not
the withdrawn 7-16 reserve.
"""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from xml.etree import ElementTree as ET

from check_approved_08_asset import ROOT, APPROVED_AUDIO_SHA256, verify
from prepare_approved_08_release import prepare

manifest, _, master = verify()
episodes_file = ROOT / "data/episodes.json"
before_bytes = episodes_file.read_bytes()
before = json.loads(before_bytes)
if len(before) == 7:
    early = datetime(2026, 12, 29, 21, 0, tzinfo=timezone.utc)
    assert prepare(early) is False, "Early release bypassed the 20-hour gate"
    assert episodes_file.read_bytes() == before_bytes, "Early release modified data"
    due = datetime(2026, 12, 30, 12, 13, tzinfo=timezone.utc)
    assert prepare(due) is True, "Approved episode 8 did not prepare when due"
    after = json.loads(episodes_file.read_text())
    assert len(after) == 8 and after[:7] == before, "Existing published episodes were modified"
    latest = after[7]
    assert latest["number"] == 8 and latest["title"] == manifest["title"]
    assert latest["reflection"] == manifest["reflection"] and latest["ending"] == manifest["ending"]
    assert latest["published_at"] == "2026-12-30T12:13:00Z"
    audio_file = ROOT / latest["audio"]
    assert hashlib.sha256(audio_file.read_bytes()).hexdigest() == APPROVED_AUDIO_SHA256
    feed = ET.fromstring((ROOT / "feed.xml").read_text())
    items = feed.findall("./channel/item")
    assert len(items) == 8
    assert items[0].findtext("title") == manifest["title"]
    assert items[0].find("enclosure").get("url").endswith("/" + latest["audio"])
    assert int(items[0].find("enclosure").get("length")) == audio_file.stat().st_size
    assert prepare(datetime(2026, 12, 31, 12, 13, tzinfo=timezone.utc)) is False, (
        "A later run must not repeat E08"
    )
    assert json.loads((ROOT / "data/release-ready.json").read_text()) == []
    assert json.loads((ROOT / "data/release-control.json").read_text())["enabled"] is False
    print("PASS: too-early release refused, due E08 generated, eight-entry RSS valid, older seven untouched")
elif len(before) >= 8:
    assert before[7]["title"] == manifest["title"]
    assert prepare(datetime(2027, 1, 1, 12, 13, tzinfo=timezone.utc)) is False
    assert episodes_file.read_bytes() == before_bytes
    print("PASS: episode 8 is already published; repeat preparation refused")
else:
    raise AssertionError("Episode 7 must be published before the E08 rehearsal")
