#!/usr/bin/env python3
"""Rehearse exact E10 alone in a disposable GitHub Actions checkout.

Simulates earlier individually approved releases when not yet published;
never commits or pushes a public feed from the test runner.
"""
import hashlib
import json
from datetime import datetime, timedelta, timezone
from xml.etree import ElementTree as ET
from zoneinfo import ZoneInfo

from check_original_10_asset import ROOT, ORIGINAL_MP3_SHA256, verify
from prepare_original_10_release import prepare, read_manuscript

score, master = verify()
script = read_manuscript()
data_path = ROOT / "data/episodes.json"
original_bytes = data_path.read_bytes()
original = json.loads(original_bytes)
assert 7 <= len(original) <= 16
if len(original) >= 10:
    assert original[9]["title"] == script["title"]
    assert prepare(datetime(2027, 1, 5, 13, 13, tzinfo=timezone.utc)) is False
    assert data_path.read_bytes() == original_bytes
    print("PASS: already published E10, no duplicate")
    raise SystemExit(0)

if len(original) == 7:
    from prepare_approved_08_release import prepare as prepare_e08
    assert prepare_e08(datetime(2026, 12, 30, 12, 13, tzinfo=timezone.utc))
    after_e08 = json.loads(data_path.read_text())
    assert after_e08[:7] == original and len(after_e08) == 8

if len(json.loads(data_path.read_text())) == 8:
    from prepare_approved_09_release import prepare as prepare_e09
    assert prepare_e09(datetime(2026, 12, 31, 12, 13, tzinfo=timezone.utc))

before_e10 = json.loads(data_path.read_text())
assert len(before_e10) == 9 and before_e10[:len(original)] == original
assert before_e10[-1]["title"] == "Let Privacy Arrive Gradually"
prior = datetime.fromisoformat(before_e10[-1]["published_at"].replace("Z", "+00:00"))

assert prepare(datetime(2026, 12, 31, 23, 13, tzinfo=timezone.utc)) is False
assert json.loads(data_path.read_text()) == before_e10
due = max(datetime(2027, 1, 1, 12, 13, tzinfo=timezone.utc), prior + timedelta(hours=20, minutes=1))
eastern = ZoneInfo("America/New_York")
while due.astimezone(eastern).date() <= prior.astimezone(eastern).date():
    due += timedelta(days=1)
assert prepare(due) is True, "Original E10 failed after valid previous source/date/gap"
after = json.loads(data_path.read_text())
assert len(after) == 10 and after[:9] == before_e10
episode = after[9]
assert episode["number"] == 10 and episode["title"] == script["title"]
assert episode["reflection"] == script["reflection"]
assert episode["ending_label"] == script["ending_label"]
assert episode["ending"] == script["ending"]
assert episode["published_at"] == due.isoformat().replace("+00:00", "Z")
audio = ROOT / episode["audio"]
assert hashlib.sha256(audio.read_bytes()).hexdigest() == ORIGINAL_MP3_SHA256
feed = ET.fromstring((ROOT / "feed.xml").read_text(encoding="utf-8"))
items = feed.findall("./channel/item")
assert len(items) == 10 and items[0].findtext("title") == script["title"]
assert items[0].find("enclosure").get("url").endswith("/" + episode["audio"])
assert int(items[0].find("enclosure").get("length")) == audio.stat().st_size
assert prepare(due + timedelta(days=1)) is False, "Duplicate staging permitted"
assert json.loads((ROOT / "data/release-ready.json").read_text()) == []
assert json.loads((ROOT / "data/release-control.json").read_text())["enabled"] is False
print("PASS: E10 refused early, source/media exact, older 9 untouched, correct ten-item RSS, duplicate refused")
