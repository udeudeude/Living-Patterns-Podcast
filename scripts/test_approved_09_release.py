#!/usr/bin/env python3
"""Rehearse approved E09 staging entirely in a disposable CI checkout."""
import hashlib
import json
from datetime import datetime, timezone
from xml.etree import ElementTree as ET

from check_approved_09_asset import ROOT, APPROVED_MP3_SHA256, verify
from prepare_approved_09_release import prepare, read_manuscript

score, master = verify()
script = read_manuscript()
data_path = ROOT / "data/episodes.json"
before_bytes = data_path.read_bytes()
before = json.loads(before_bytes)
assert 7 <= len(before) <= 16

if len(before) == 7:
    # Rehearsal only; stage exactly approved E08 in the disposable CI checkout.
    from prepare_approved_08_release import prepare as prepare_e08
    assert prepare_e08(datetime(2026, 12, 30, 12, 13, tzinfo=timezone.utc))
    with_e08 = json.loads(data_path.read_text())
    assert with_e08[:7] == before and len(with_e08) == 8
elif len(before) == 8:
    with_e08 = before
else:
    assert before[8]["title"] == script["title"]
    assert prepare(datetime(2027, 1, 2, 14, 0, tzinfo=timezone.utc)) is False
    assert data_path.read_bytes() == before_bytes
    print("PASS: E09 is already published; duplicate staging refused")
    raise SystemExit(0)

assert prepare(datetime(2026, 12, 30, 23, 13, tzinfo=timezone.utc)) is False, (
    "Same Eastern day / insufficient gap incorrectly permitted"
)
assert json.loads(data_path.read_text()) == with_e08
due = datetime(2026, 12, 31, 12, 13, tzinfo=timezone.utc)
assert prepare(due) is True, "Approved E09 failed to stage after legal release window"
after = json.loads(data_path.read_text())
assert len(after) == 9 and after[:8] == with_e08, "Previously published episodes changed"
e = after[8]
assert e["number"] == 9 and e["title"] == script["title"]
assert e["reflection"] == script["reflection"]
assert e["ending_label"] == script["ending_label"]
assert e["ending"] == script["ending"]
assert e["published_at"] == "2026-12-31T12:13:00Z"
audio = ROOT / e["audio"]
assert hashlib.sha256(audio.read_bytes()).hexdigest() == APPROVED_MP3_SHA256
feed = ET.fromstring((ROOT / "feed.xml").read_text())
items = feed.findall("./channel/item")
assert len(items) == 9 and items[0].findtext("title") == script["title"]
assert items[0].find("enclosure").get("url").endswith("/" + e["audio"])
assert int(items[0].find("enclosure").get("length")) == audio.stat().st_size
assert prepare(datetime(2027, 1, 1, 12, 13, tzinfo=timezone.utc)) is False, (
    "Repeated staging unexpectedly allowed"
)
assert json.loads((ROOT / "data/release-ready.json").read_text()) == []
assert json.loads((ROOT / "data/release-control.json").read_text())["enabled"] is False
print("PASS: E09 refused early, single due-date release valid, nine-episode RSS, exact MP3 and E01-E08 unchanged")
