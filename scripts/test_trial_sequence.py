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
    # With the rejected reserve permanently disabled, a separately reviewed
    # episode can be published without reactivating the withdrawn batch.
    if control.get("enabled") is False:
        numbers = [e["number"] for e in originals]
        assert len(originals) >= 6 and len(originals) <= LAST, "Published episode count outside pilot"
        assert numbers == list(range(1, len(originals) + 1)), "Missing or duplicate published episode"
        assert all(e["status"] == "published" for e in originals), "Unpublished episode in canonical feed"
        assert reserve == [], "Rejected reserve remains eligible for publication"
        assert not (ROOT / "2026-12-28-07-oregon-experiment-spacious-v4.mp3").exists(), "Rejected recording remains publicly hosted"
        validate(show, originals, preview)
        feed = ET.fromstring(build_feed(show, originals))
        assert len(feed.findall("./channel/item")) == len(originals), "Feed doesn't match published episodes"
        if len(originals) < LAST:
            try:
                select_next(originals, reserve, datetime.now(timezone.utc))
            except ValueError as exc:
                assert "missing" in str(exc)
            else:
                raise AssertionError("Withdrawn reserve produced a release candidate")
        else:
            assert select_next(originals, reserve, datetime.now(timezone.utc)) is None
        print(f"PASS: editorial hold and {len(originals)} separately reviewed episodes; no rejected reserve")
        return
    # On a release PR, canonical data already contains episode 7 (and later
    # releases). The rehearsal must remain valid throughout the trial, not
    # assume that publication has never begun.
    assert FIRST - 1 <= len(originals) <= LAST, "Unexpected published inventory size"
    assert [e["number"] for e in originals] == list(range(1, len(originals) + 1)), (
        "Published episodes are not contiguous"
    )
    assert all(e["status"] == "published" for e in originals)
    assert [episode["number"] for episode in reserve] == list(range(FIRST, LAST + 1))
    assert control == {
        "enabled": True, "first": FIRST, "last": LAST,
        "not_before": "2026-12-28T12:13:00Z",
    }, "Trial release control changed"
    approved = deepcopy(originals[:FIRST - 1])
    actual_published = deepcopy(originals)
    # Always replay the whole ten-day trial from the untouched six originals,
    # even after real releases have entered the canonical feed.
    simulation = deepcopy(approved)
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
        if number <= len(actual_published):
            # Published records must still match what the checked reserve
            # would have released. Their real timestamp may differ from the
            # deterministic rehearsal timestamp.
            existing = actual_published[number - 1]
            expected = dict(selected, published_at=existing["published_at"],
                            updated_at=existing["updated_at"])
            assert existing == expected, (
                f"Already-published episode {number} diverges from approved master"
            )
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
    # Exercise the next release using the actual partially published feed.
    # This catches regressions hidden by a rehearsal that always starts at 6.
    resumed = deepcopy(actual_published)
    for number in range(len(resumed) + 1, LAST + 1):
        when = start + timedelta(days=number - FIRST)
        selected = select_next(resumed, reserve, when)
        assert selected is not None and selected["number"] == number, (
            f"Resumed publication selected wrong episode {number}"
        )
        resumed.append(selected)
        validate(show, resumed, preview)
    assert resumed[:len(actual_published)] == actual_published, (
        "Resumed publication altered an existing episode"
    )
    assert select_next(resumed, reserve, start + timedelta(days=10)) is None
    assert originals == actual_published, "Dry run mutated canonical input"
    print("PASS: ten-day rehearsal and resume from live inventory, feeds valid, stop at 16")


if __name__ == "__main__":
    test_trial_sequence()
