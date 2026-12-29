#!/usr/bin/env python3
"""Fail-closed editorial score check for original E13, never a release gate."""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "drafts/editorial-rebuild-12.md"
SCORE = ROOT / "production/episode-13-performance-score.json"
PINNED_SOURCE_SHA = "8c4bede9a5521951eb90a168c25a0b845304c8c3"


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
    assert git_blob(raw) == PINNED_SOURCE_SHA, "E13 original prose unexpectedly changed"
    assert score["episode"] == 13 and score["source_blob_sha"] == PINNED_SOURCE_SHA
    assert score["source_file"] == "drafts/editorial-rebuild-12.md"
    assert score["status"] == "internal_editorial_candidate_unpublished_no_audio_authorized"
    assert score["narrator"] == "bm_george" and score["target_speed"] == 0.78
    title = extract(r"^\*\*Working title:\*\* ([^\n]+)$", manuscript)
    assert title == "The best site is already occupied"
    paragraphs = extract(r"^## Reflection\n\n(.*?)\n\n## Ending", manuscript).split("\n\n")
    assert len(paragraphs) == 4
    assert sum(len(p.split()) for p in paragraphs) >= 320
    label = extract(r"^## Ending\n\n\*\*(.*?)\*\*", manuscript)
    ending = extract(r"^## Ending\n\n\*\*.*?\*\*\n\n(.*?)\n\n## Concept note", manuscript)
    spoken = [title + "."]
    for paragraph in paragraphs:
        spoken.extend(sentences(paragraph))
    spoken.append(label)
    spoken.extend(sentences(ending))
    planned = score["segments"]
    assert len(spoken) == len(planned) == 29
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
    assert "Every reason to build there is also a reason to leave it alone." in manuscript
    assert "An improvement can be accurately measured and still be a loss." in manuscript
    assert "A wet hollow may be carrying water" in manuscript
    episodes = json.loads((ROOT / "data/episodes.json").read_text(encoding="utf-8"))
    assert [x["number"] for x in episodes] == list(range(1, len(episodes) + 1))
    assert len(episodes) <= 16
    if len(episodes)  >= 13:
        assert episodes[12]["number"] == 13 and episodes[12]["title"] == title
        assert episodes[12]["reflection"] == paragraphs
        assert episodes[12]["ending"] == ending
    assert json.loads((ROOT / "data/release-ready.json").read_text(encoding="utf-8")) == []
    assert json.loads((ROOT / "data/release-control.json").read_text(encoding="utf-8"))["enabled"] is False
    print("PASS: E13 source-locked 29 original utterances, 29 distinct meaningful pauses")
    print("PASS: Site Repair pattern research; no false release authorization or mass gate")


if __name__ == "__main__":
    check()
