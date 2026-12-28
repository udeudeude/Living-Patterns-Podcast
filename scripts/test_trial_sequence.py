#!/usr/bin/env python3
"""Dry-run all ten releases without publishing or changing canonical files.

Run against the actual ready manifests and encoded MP3s before the first
scheduled release. A candidate must build a valid feed at *every* step, not
just after the final episode. This does not modify the Git worktree.
"""
import json
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from xml.etree import ElementTree as ET

from build import build_feed, validate
from release_next import FIRST, LAST, ROOT, select_next


def test_trial_sequence():
    originals = json.loads((ROOT / "data/episodes.json").read_text(encoding="utf-8"))
    reserve = json.loads((ROOT / "data/release-ready.json").read_text(encoding="utf-8"))
    show = json.loads((ROOT / "data/show.json").read_text(encoding="utf-8"))
    preview = json.loads((ROOT / "data/preview.json").read_text(encoding="utf-8"))
    control = json.loads((ROOT / "data/release-control.json").read_text(encoding="utf-8"))
    assert [episode["number"] for episode in originals] == list(range(1, FIRST))
    assert [episode["number"] for episode in reserve] == list(range(FIRST, LAST + 1))
    assert control == {
        "enabled": True, "first": FIRST, "last": LAST,
        "not_before": "2026-12-28T12:13:00Z",
    }, "Trial release control changed"
    approved = deepcopy(originals)
    simulation = deepcopy(originals)
    start = datetime(2026, 12, 28, 12, 13, tzinfo=timezone.utc)
    itunes_episode = "{http://www.itunes.com/dtds/podcast-1.0.dtd}episode"

    for number in range(FIRST, LAST + 1):
        when = start + timedelta(days=number - FIRST)
        selected = select_next(simulation, reserve, when)
        assert selected is not None and selected["number"] == number, (
            f"Episode {number}: wrong release selected"
        )
        assert selected["status"] == "published"
        assert selected["published_at"] == when.isoformat().replace("+00:00", "Z")
        assert selected["audio"] == reserve[number - FIRST]["audio"]
        assert selected["guid"] == reserve[number - FIRST]["guid"]
        assert "audio_sha256" not in selected, "Internal approval metadata leaked into publication"
        simulation.append(selected)
        assert simulation[:len(approved)] == approved, "Original published episode altered"
        assert [item["number"] for item in simulation] == list(range(1, number + 1))
        validate(show, simulation, preview)
        feed = ET.fromstring(build_feed(show, simulation))
        items = feed.findall("./channel/item")
        actual_numbers = [int(item.findtext(itunes_episode)) for item in items]
        assert actual_numbers == list(range(number, 0, -1)), (
            f"Episode {number}: invalid feed episode sequence: {actual_numbers}"
        )
        guid_to_episode = {item["guid"]: item for item in simulation}
        for item in items:
            guid = item.findtext("guid")
            expected = guid_to_episode[guid]
            enclosure = item.find("enclosure")
            assert enclosure is not None
            assert enclosure.get("url", "").endswith("/" + expected["audio"])
            assert int(enclosure.get("length", "0")) >= 700000
        print(f"PASS: episode {number}, feed entries {len(items)}, original six unchanged")

    assert select_next(simulation, reserve, start + timedelta(days=10)) is None, (
        "Release must stop after episode 16"
    )
    assert originals == approved, "Dry run mutated canonical input"
    print("PASS: ten daily releases simulated, valid feeds at every step, hard stop at 16")


if __name__ == "__main__":
    test_trial_sequence()
