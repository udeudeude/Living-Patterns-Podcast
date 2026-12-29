#!/usr/bin/env python3
"""Protect the ORIGINAL unpublished E11 manuscript and sentence-by-sentence score.

Only checks the editorial candidate. It must not stage, synthesize, or publish.
Designed to fail closed if the source prose changes without a deliberately
re-scored revision. The withdrawn bulk reserve is never trusted.
"""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "drafts/editorial-rebuild-11.md"
SCORE = ROOT / "production/episode-11-performance-score.json"


def blob_hash(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\x00" + raw).hexdigest()


def extract(pattern, source):
    match = re.search(pattern, source, flags=re.M | re.S)
    assert match is not None, "Missing exact E11 section: " + pattern
    return match.group(1).strip()


def split_sentences(text):
    segments = re.split(r"(?<=[.!?])\s+(?=[A-Z])", text.strip())
    assert all(s.endswith((".", "!", "?")) for s in segments)
    assert " ".join(segments) == text.strip()
    return segments


def check():
    raw = SOURCE.read_bytes()
    manuscript = raw.decode("utf-8")
    score = json.loads(SCORE.read_text(encoding="utf-8"))
    assert score["episode"] == 11
    assert score["source_file"] == "drafts/editorial-rebuild-11.md"
    assert blob_hash(raw) == "030325cb847addcda9da8d5c33d35d902912274a", "E11 script changed without deliberate revision"
    assert score["source_blob_sha"] == blob_hash(raw), "E11 prose changed without re-scoring"
    assert score["narrator"] == "bm_george" and score["target_speed"] == 0.78
    assert score["status"] == "internal_editorial_candidate_unpublished_no_audio_authorized"
    title = extract(r"^\*\*Working title:\*\* ([^\n]+)$", manuscript)
    assert title == "A bridge for five minutes"
    paragraphs = extract(r"^## Reflection\n\n(.*?)\n\n## Ending", manuscript).split("\n\n")
    assert len(paragraphs) == 4
    assert sum(len(p.split()) for p in paragraphs) >= 250
    label = extract(r"^## Ending\n\n\*\*(.*?)\*\*", manuscript)
    ending = extract(r"^## Ending\n\n\*\*.*?\*\*\n\n(.*?)\n\n## Concept note", manuscript)
    spoken = [title + "."]
    for p in paragraphs:
        spoken.extend(split_sentences(p))
    spoken.append(label)
    spoken.extend(split_sentences(ending))
    scored = score["segments"]
    assert len(scored) == len(spoken) == 29
    assert [x["text"] for x in scored] == spoken, "Lost, edited, duplicated or re-ordered sentence"
    assert scored[0]["role"] == "title" and scored[-1]["role"] == "practice"
    assert all(x["reason"] and len(x["reason"]) >= 35 for x in scored)
    assert all(0.5 <= x["pause_after_seconds"] <= 5.0 for x in scored)
    assert len({x["pause_after_seconds"] for x in scored}) >= 15, "Mechanical pause pattern"
    position = 1
    for n, p in enumerate(paragraphs, start=1):
        count = len(split_sentences(p))
        assert all(x["role"] == "reflection" and x["paragraph"] == n
                   for x in scored[position:position + count])
        position += count
    assert scored[position]["role"] == "transition"
    # A future renderer may read the score, but this editorial-only process can
    # never unlock the withdrawn batch release or publish out of order.
    episodes = json.loads((ROOT / "data/episodes.json").read_text())
    assert [e["number"] for e in episodes] == list(range(1, len(episodes) + 1))
    assert len(episodes) <= 16
    if len(episodes) >= 11:
        assert episodes[10]["title"] == title
        assert episodes[10]["reflection"] == paragraphs
        assert episodes[10]["ending"] == ending
    assert json.loads((ROOT / "data/release-ready.json").read_text()) == []
    assert json.loads((ROOT / "data/release-control.json").read_text())["enabled"] is False
    assert "A child puts a plank across a muddy rut." in manuscript
    assert "The more revealing question may be what its children can alter." in manuscript
    print("PASS: 29 exact original E11 segments, source blob, varied intentional pauses, legacy gate closed")


if __name__ == "__main__":
    check()
