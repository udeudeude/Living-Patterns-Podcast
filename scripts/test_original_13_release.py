#!/usr/bin/env python3
"""Prove E13 time/identity/sequence gating in a disposable CI checkout."""
import hashlib
import json
from datetime import datetime, timedelta, timezone
from xml.etree import ElementTree as ET
from zoneinfo import ZoneInfo

from check_original_13_asset import ROOT, PINNED_MP3_SHA256, verify
from prepare_original_13_release import prepare, read_manuscript

score, master = verify()
script = read_manuscript()
data_path = ROOT / "data/episodes.json"
initial_bytes = data_path.read_bytes()
initial = json.loads(initial_bytes)
assert 7 <= len(initial) <= 16
if len(initial) >= 13:
    assert initial[12]["title"] == script["title"]
    assert prepare(datetime(2027, 1, 8, 12, 13, tzinfo=timezone.utc)) is False
    assert data_path.read_bytes() == initial_bytes
    print("PASS: E13 duplicate publication refused")
    raise SystemExit(0)

eastern = ZoneInfo("America/New_York")


def due_after(earliest):
    existing = json.loads(data_path.read_text())
    prior = datetime.fromisoformat(existing[-1]["published_at"].replace("Z", "+00:00"))
    due = max(earliest, prior + timedelta(hours=20, minutes=1))
    while due.astimezone(eastern).date() <= prior.astimezone(eastern).date():
        due += timedelta(days=1)
    return due


if len(initial) == 7:
    from prepare_approved_08_release import prepare as prepare_08
    assert prepare_08(due_after(datetime(2026, 12, 30, 12, 13, tzinfo=timezone.utc)))
if len(json.loads(data_path.read_text())) == 8:
    from prepare_approved_09_release import prepare as prepare_09
    assert prepare_09(due_after(datetime(2026, 12, 31, 12, 13, tzinfo=timezone.utc)))
if len(json.loads(data_path.read_text())) == 9:
    from prepare_original_10_release import prepare as prepare_10
    assert prepare_10(due_after(datetime(2027, 1, 1, 12, 13, tzinfo=timezone.utc)))

if len(json.loads(data_path.read_text())) == 10:
    from prepare_original_11_release import prepare as prepare_11
    assert prepare_11(due_after(datetime(2027, 1, 2, 12, 13, tzinfo=timezone.utc)))

if len(json.loads(data_path.read_text())) == 11:
    from prepare_original_12_release import prepare as prepare_12
    assert prepare_12(due_after(datetime(2027, 1, 3, 12, 13, tzinfo=timezone.utc)))

before_e13 = json.loads(data_path.read_text())
assert len(before_e13) == 12 and before_e13[:len(initial)] == initial
assert before_e13[-1]["title"] == "Neighbors in time"
assert prepare(datetime(2027, 1, 3, 23, 13, tzinfo=timezone.utc)) is False
assert json.loads(data_path.read_text()) == before_e13

due = due_after(datetime(2027, 1, 4, 12, 13, tzinfo=timezone.utc))
assert prepare(due) is True, "E13 did not stage after a lawful E12/day/gap"
after = json.loads(data_path.read_text())
assert len(after) == 13 and after[:12] == before_e13
episode = after[12]
assert episode["number"] == 13 and episode["title"] == script["title"]
assert episode["reflection"] == script["reflection"]
assert episode["ending_label"] == script["ending_label"]
assert episode["ending"] == script["ending"]
assert episode["published_at"] == due.isoformat().replace("+00:00", "Z")
audio = ROOT / episode["audio"]
assert hashlib.sha256(audio.read_bytes()).hexdigest() == PINNED_MP3_SHA256
items = ET.fromstring((ROOT / "feed.xml").read_text()).findall("./channel/item")
assert len(items) == 13 and items[0].findtext("title") == script["title"]
assert items[0].find("enclosure").get("url").endswith("/" + episode["audio"])
assert int(items[0].find("enclosure").get("length")) == audio.stat().st_size
assert prepare(due + timedelta(days=1)) is False
assert json.loads((ROOT / "data/release-ready.json").read_text()) == []
assert json.loads((ROOT / "data/release-control.json").read_text())["enabled"] is False
print("PASS: source-exact E13, E01-E12 preserved, strict dates/gaps, correct thirteen-item RSS, repeat refused")
