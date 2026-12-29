#!/usr/bin/env python3
"""Fail closed on any change to the restored, user-approved episode 9 words.

Runs without synthesis, credentials, publication or access to withdrawn scripts.
The source digest pins the literal archival reconstruction from the prior
approved conversation; no later rewrite is authorized by this verifier.
"""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "drafts/editorial-rebuild-09.md"
SCORE = ROOT / "production/episode-09-performance-score.json"
APPROVED_SCRIPT_BLOB = "e1076829e269359948e8b8646f8957db45ac3789"


def extract(pattern, text):
    match = re.search(pattern, text, flags=re.M | re.S)
    assert match is not None, "Missing approved E09 section: " + pattern
    return match.group(1).strip()


def sentences(text):
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z])", text.strip())
    assert parts and all(p.endswith((".", "?", "!")) for p in parts)
    assert " ".join(parts) == text.strip()
    return parts


def check():
    raw = SOURCE.read_bytes()
    digest = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\x00" + raw).hexdigest()
    assert digest == APPROVED_SCRIPT_BLOB, "Approved episode 9 manuscript was changed"
    document = raw.decode("utf-8")
    score = json.loads(SCORE.read_text(encoding="utf-8"))
    assert score["episode"] == 9 and score["source_blob_sha"] == APPROVED_SCRIPT_BLOB
    assert score["source_file"] == "drafts/editorial-rebuild-09.md"
    assert score["narrator"] == "bm_george" and score["target_speed"] == 0.78
    title = extract(r"^\*\*Working title:\*\* ([^\n]+)$", document)
    assert title == "Let Privacy Arrive Gradually"
    paragraphs = extract(r"^## Reflection\n\n(.*?)\n\n## Ending", document).split("\n\n")
    assert len(paragraphs) == 4 and sum(len(p.split()) for p in paragraphs) >= 230
    assert paragraphs[0].startswith("Privacy is rarely a door alone.")
    assert paragraphs[-1].endswith("A good sequence of places can offer the same freedom without words.")
    label = extract(r"^## Ending\n\n\*\*(.*?)\*\*", document)
    assert label == "Here's a small practice to try."
    ending = extract(r"^## Ending\n\n\*\*.*?\*\*\n\n(.*?)\n\n## Concept note", document)
    assert ending.endswith("Which of those choices has the arrangement forgotten?")
    expected = [title + "."]
    for p in paragraphs:
        expected.extend(sentences(p))
    expected.append(label)
    expected.extend(sentences(ending))
    assert len(expected) == 23, "Unexpected segmentation of approved episode 9"
    sections = score["segments"]
    assert len(sections) == len(expected)
    assert [s["text"] for s in sections] == expected, "E09 score altered approved words"
    idx = 1
    for n, paragraph in enumerate(paragraphs, start=1):
        count = len(sentences(paragraph))
        assert all(s["role"] == "reflection" and s["paragraph"] == n
                   for s in sections[idx:idx + count])
        idx += count
    assert sections[idx]["role"] == "transition"
    assert all(s["reason"] and len(s["reason"]) > 35 for s in sections)
    assert all(0.5 <= s["pause_after_seconds"] <= 5 for s in sections)
    assert len({s["pause_after_seconds"] for s in sections}) >= 15
    episodes = json.loads((ROOT / "data/episodes.json").read_text())
    assert [e["number"] for e in episodes] == list(range(1, len(episodes) + 1))
    assert len(episodes) <= 16
    assert episodes[6]["title"] == "Know where the hills are"
    if len(episodes) >= 9:
        assert episodes[8]["title"] == title
        assert episodes[8]["reflection"] == paragraphs
        assert episodes[8]["ending_label"] == label
        assert episodes[8]["ending"] == ending
    assert json.loads((ROOT / "data/release-ready.json").read_text()) == []
    assert json.loads((ROOT / "data/release-control.json").read_text())["enabled"] is False
    assert "Give a visit somewhere to stop" not in "\n".join(paragraphs) + "\n" + ending
    print("PASS: E09 source SHA pinned, 23 exact approved segments, meaningful pauses; old reserve disabled")


if __name__ == "__main__":
    check()
