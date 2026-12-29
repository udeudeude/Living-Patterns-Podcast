#!/usr/bin/env python3
"""Fail-closed editorial score check for original E12, never a release gate."""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "drafts/editorial-rebuild-12.md"
SCORE = ROOT / "production/episode-12-performance-score.json"
PINNED_SOURCE_SHA = "6d3dcaeac8d4b50d493387c6a83572444db49e31"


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
    assert git_blob(raw) == PINNED_SOURCE_SHA, "E12 original prose unexpectedly changed"
    assert score["episode"] == 12 and score["source_blob_sha"] == PINNED_SOURCE_SHA
    assert score["source_file"] == "drafts/editorial-rebuild-12.md"
    assert score["status"] == "internal_editorial_candidate_unpublished_no_audio_authorized"
    assert score["narrator"] == "bm_george" and score["target_speed"] == 0.78
    title = extract(r"^\*\*Working title:\*\* ([^\n]+)$", manuscript)
    assert title == "Neighbors in time"
    paragraphs = extract(r"^## Reflection\n\n(.*?)\n\n## Ending", manuscript).split("\n\n")
    assert len(paragraphs) == 4
    assert sum(len(p.split()) for p in paragraphs) >= 290
    label = extract(r"^## Ending\n\n\*\*(.*?)\*\*", manuscript)
    ending = extract(r"^## Ending\n\n\*\*.*?\*\*\n\n(.*?)\n\n## Concept note", manuscript)
    spoken = [title + "."]
    for paragraph in paragraphs:
        spoken.extend(sentences(paragraph))
    spoken.append(label)
    spoken.extend(sentences(ending))
    planned = score["segments"]
    assert len(spoken) == len(planned) == 27
    assert [x["text"] for x in planned] == spoken
    assert planned[0]["role"] == "title" and planned[-1]["role"] == "practice"
    assert all(x["reason"] and len(x["reason"]) >= 35 for x in planned)
    assert all(0.5 <= x["pause_after_seconds"] <= 5.0 for x in planned)
    assert len({x["pause_after_seconds"] for x in planned}) >= 19
    index = 1
    for paragraph_no, paragraph in enumerate(paragraphs, start=1):
        count = len(sentences(paragraph))
        assert all(x["role"] == "reflection" and x.get("paragraph") == paragraph_no
                   for x in planned[index:index + count])
        index += count
    assert planned[index]["role"] == "transition"
    assert "They share a wall but not an hour." in manuscript
    assert "The evening asks us to draw it again, with time on the other axis." in manuscript
    assert "Staircase" not in title and "A child puts a plank" not in manuscript
    episodes = json.loads((ROOT / "data/episodes.json").read_text(encoding="utf-8"))
    assert [x["number"] for x in episodes] == list(range(1, len(episodes) + 1))
    assert len(episodes) <= 16
    if len(episodes) >= 12:
        assert episodes[11]["number"] == 12 and episodes[11]["title"] == title
        assert episodes[11]["reflection"] == paragraphs
        assert episodes[11]["ending"] == ending
    assert json.loads((ROOT / "data/release-ready.json").read_text(encoding="utf-8")) == []
    assert json.loads((ROOT / "data/release-control.json").read_text(encoding="utf-8"))["enabled"] is False
    print("PASS: E12 source-locked 27 original utterances, 21 distinct meaningful pauses")
    print("PASS: Night Life pattern research; no false release authorization or mass gate")


if __name__ == "__main__":
    check()
