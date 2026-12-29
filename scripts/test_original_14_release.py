#!/usr/bin/env python3
"""Rehearse all E08-E14 strict sequence, Eastern date, SHA and RSS protections."""
import hashlib
import json
from datetime import datetime, timedelta, timezone
from xml.etree import ElementTree as ET
from zoneinfo import ZoneInfo

from check_original_14_asset import ROOT, PINNED_MP3_SHA256, verify
from prepare_original_14_release import prepare, read_manuscript

score, master = verify()
script = read_manuscript()
data = ROOT / "data/episodes.json"
initial_bytes = data.read_bytes()
initial = json.loads(initial_bytes)
assert 7 <= len(initial) <= 16
if len(initial) >= 14:
    assert initial[13]["title"] == script["title"]
    assert prepare(datetime(2027, 1, 9, 12, 13, tzinfo=timezone.utc)) is False
    assert data.read_bytes() == initial_bytes
    print("PASS: E14 duplicate forbidden")
    raise SystemExit(0)

eastern = ZoneInfo("America/New_York")

def due_after(earliest):
    previous = datetime.fromisoformat(json.loads(data.read_text())[-1]["published_at"].replace("Z", "+00:00"))
    candidate = max(earliest, previous + timedelta(hours=20, minutes=1))
    while candidate.astimezone(eastern).date() <= previous.astimezone(eastern).date():
        candidate += timedelta(days=1)
    return candidate

if len(json.loads(data.read_text())) == 7:
    from prepare_approved_08_release import prepare as p08
    assert p08(due_after(datetime(2026, 12, 30, 12, 13, tzinfo=timezone.utc)))
if len(json.loads(data.read_text())) == 8:
    from prepare_approved_09_release import prepare as p09
    assert p09(due_after(datetime(2026, 12, 31, 12, 13, tzinfo=timezone.utc)))
if len(json.loads(data.read_text())) == 9:
    from prepare_original_10_release import prepare as p10
    assert p10(due_after(datetime(2027, 1, 1, 12, 13, tzinfo=timezone.utc)))
if len(json.loads(data.read_text())) == 10:
    from prepare_original_11_release import prepare as p11
    assert p11(due_after(datetime(2027, 1, 2, 12, 13, tzinfo=timezone.utc)))
if len(json.loads(data.read_text())) == 11:
    from prepare_original_12_release import prepare as p12
    assert p12(due_after(datetime(2027, 1, 3, 12, 13, tzinfo=timezone.utc)))
if len(json.loads(data.read_text())) == 12:
    from prepare_original_13_release import prepare as p13
    assert p13(due_after(datetime(2027, 1, 4, 12, 13, tzinfo=timezone.utc)))
before = json.loads(data.read_text())
assert len(before) == 13 and before[:len(initial)] == initial
assert before[-1]["title"] == "The best site is already occupied"
assert prepare(datetime(2027, 1, 4, 23, 13, tzinfo=timezone.utc)) is False
assert json.loads(data.read_text()) == before

due = due_after(datetime(2027, 1, 5, 12, 13, tzinfo=timezone.utc))
assert prepare(due) is True
after = json.loads(data.read_text())
assert len(after) == 14 and after[:13] == before
episode = after[13]
assert episode["number"] == 14 and episode["title"] == script["title"]
assert episode["description"] == script["description"]
assert episode["reflection"] == script["reflection"]
assert episode["ending_label"] == script["ending_label"]
assert episode["ending"] == script["ending"]
assert episode["published_at"] == due.isoformat().replace("+00:00", "Z")
audio = ROOT / episode["audio"]
assert hashlib.sha256(audio.read_bytes()).hexdigest() == PINNED_MP3_SHA256
items = ET.fromstring((ROOT / "feed.xml").read_text()).findall("./channel/item")
assert len(items) == 14 and items[0].findtext("title") == script["title"]
assert items[0].find("enclosure").get("url").endswith("/" + episode["audio"])
assert int(items[0].find("enclosure").get("length")) == audio.stat().st_size
assert prepare(due + timedelta(days=1)) is False
assert json.loads((ROOT / "data/release-ready.json").read_text()) == []
assert json.loads((ROOT / "data/release-control.json").read_text())["enabled"] is False
print("PASS: E14 exact script/audio; first 13 unchanged, due Jan5/new Eastern date/20h, fourteen RSS entries, duplicate refused")
