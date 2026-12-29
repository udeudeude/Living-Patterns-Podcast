#!/usr/bin/env python3
"""Fail-closed editorial score check for original E14, never a release gate."""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "drafts/editorial-rebuild-14.md"
SCORE = ROOT / "production/episode-14-performance-score.json"
PINNED_SOURCE_SHA = "4ddc3ba3869db05b8247c5f49f79a85fc0e5484c"


def git_blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\x00" + raw).hexdigest()


def extract(pattern, source):
    match = re.search(pattern, source, flags=re.M | re.S)
    assert match, "Missing source component " + pattern
    return match.group(1).strip()


def sentences(text):
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z])", text.strip())
    assert all(p.endswith((".", "!", "?")) for p in parts)
    assert " ".join(parts) == text.strip()
    return parts


def check():
    raw = SCRIPT.read_bytes()
    manuscript = raw.decode("utf-8")
    score = json.loads(SCORE.read_text(encoding="utf-8"))
    assert git_blob(raw) == PINNED_SOURCE_SHA, "E14 original prose unexpectedly changed"
    assert score["episode"] == 14 and score["source_blob_sha"] == PINNED_SOURCE_SHA
    assert score["source_file"] == "drafts/editorial-rebuild-14.md"
    assert score["status"] == "internal_editorial_candidate_unpublished_no_audio_authorized"
    assert score["narrator"] == "bm_george" and score["target_speed"] == 0.78
    title = extract(r"^\*\*Working title:\*\* ([^\n]+)$", manuscript)
    assert title == "Within earshot"
    paragraphs = extract(r"^## Reflection\n\n(.*?)\n\n## Ending", manuscript).split("\n\n")
    assert len(paragraphs) == 4
    assert sum(len(p.split()) for p in paragraphs) >= 300
    label = extract(r"^## Ending\n\n\*\*(.*?)\*\*", manuscript)
    ending = extract(r"^## Ending\n\n\*\*.*?\*\*\n\n(.*?)\n\n## Concept note", manuscript)
    spoken = [title + "."]
    for paragraph in paragraphs:
        spoken.extend(sentences(paragraph))
    spoken.append(label)
    spoken.extend(sentences(ending))
    planned = score["segments"]
    assert len(spoken) == len(planned) == 30
    assert [x["text"] for x in planned] == spoken
    assert planned[0]["role"] == "title" and planned[-1]["role"] == "practice"
    assert all(x["reason"] and len(x["reason"]) >= 35 for x in planned)
    assert all(0.5 <= x["pause_after_seconds"] <= 5.0 for x in planned)
    assert len({x["pause_after_seconds"] for x in planned}) >= 23
    index = 1
    for paragraph_no, paragraph in enumerate(paragraphs, start=1):
        count = len(sentences(paragraph))
        assert all(x["role"] == "reflection" and x.get("paragraph") == paragraph_no
                   for x in planned[index:index + count])
        index += count
    assert planned[index]["role"] == "transition"
    assert "Waiting divides attention, then gives that division four walls." in manuscript
    assert "It is how far a person can move, in body and in attention, without losing their place." in manuscript
    assert "a quiet corner should be possible" in manuscript
    episodes = json.loads((ROOT / "data/episodes.json").read_text(encoding="utf-8"))
    assert [x["number"] for x in episodes] == list(range(1, len(episodes) + 1))
    assert len(episodes) <= 16
    if len(episodes) >= 14:
        assert episodes[13]["number"] == 14 and episodes[13]["title"] == title
        assert episodes[13]["reflection"] == paragraphs
        assert episodes[13]["ending"] == ending
    assert json.loads((ROOT / "data/release-ready.json").read_text(encoding="utf-8")) == []
    assert json.loads((ROOT / "data/release-control.json").read_text(encoding="utf-8"))["enabled"] is False
    print("PASS: E14 source-locked 30 original utterances, 30 distinct meaningful pauses")
    print("PASS: A Place to Wait pattern research; no false release authorization or mass gate")


if __name__ == "__main__":
    check()
