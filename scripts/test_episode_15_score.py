#!/usr/bin/env python3
"""Lock E15's original manuscript and bespoke score; never publish or render automatically."""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "drafts/editorial-rebuild-15.md"
SCORE = ROOT / "production/episode-15-performance-score.json"
PINNED_SOURCE_BLOB = "012f2f9063720dfc2a9de00a5d702470f07ce16b"


def blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def extract(pattern, source):
    match = re.search(pattern, source, flags=re.M | re.S)
    assert match, "Missing original E15 section"
    return match.group(1).strip()


def sentences(text):
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z])", text.strip())
    assert all(p.endswith((".", "!", "?")) for p in parts)
    assert " ".join(parts) == text.strip()
    return parts


def check():
    source = SCRIPT.read_text(encoding="utf-8")
    score = json.loads(SCORE.read_text(encoding="utf-8"))
    assert blob(SCRIPT.read_bytes()) == PINNED_SOURCE_BLOB
    assert score["episode"] == 15 and score["source_blob_sha"] == PINNED_SOURCE_BLOB
    assert score["source_file"] == "drafts/editorial-rebuild-15.md"
    assert score["status"] == "internal_editorial_candidate_unpublished_no_audio_authorized"
    assert score["narrator"] == "bm_george" and score["target_speed"] == 0.78
    title = extract(r"^\*\*Working title:\*\* ([^\n]+)$", source)
    assert title == "A way through without a demand"
    paragraphs = extract(r"^## Reflection\n\n(.*?)\n\n## Ending", source).split("\n\n")
    assert len(paragraphs) == 4
    assert [len(sentences(p)) for p in paragraphs] == [5, 6, 7, 7]
    assert 300 <= len(" ".join(paragraphs).split()) <= 370
    label = extract(r"^## Ending\n\n\*\*(.*?)\*\*", source)
    ending = extract(r"^## Ending\n\n\*\*.*?\*\*\n\n(.*?)\n\n## Concept note", source)
    spoken = [title + "."]
    for paragraph in paragraphs:
        spoken.extend(sentences(paragraph))
    spoken.append(label)
    spoken.extend(sentences(ending))
    plan = score["segments"]
    assert len(spoken) == len(plan) == 29
    assert [segment["text"] for segment in plan] == spoken
    assert plan[0]["role"] == "title" and plan[-1]["role"] == "practice"
    assert all(segment["reason"] and len(segment["reason"]) > 35 for segment in plan)
    assert all(0.5 <= segment["pause_after_seconds"] <= 5 for segment in plan)
    assert len({segment["pause_after_seconds"] for segment in plan}) >= 25
    at = 1
    for n, paragraph in enumerate(paragraphs, 1):
        count = len(sentences(paragraph))
        assert all(s["role"] == "reflection" and s["paragraph"] == n for s in plan[at:at+count])
        at += count
    assert plan[at]["role"] == "transition"
    assert "walking through would feel like opening a door in the middle of a sentence." in source
    assert "The difference is not whether people meet." in source
    assert "It makes their encounters voluntary." in source
    episodes = json.loads((ROOT / "data/episodes.json").read_text(encoding="utf-8"))
    assert [e["number"] for e in episodes] == list(range(1, len(episodes)+1))
    assert len(episodes) <= 16
    if len(episodes) >= 15:
        assert episodes[14]["number"] == 15 and episodes[14]["title"] == title
        assert episodes[14]["reflection"] == paragraphs and episodes[14]["ending"] == ending
    assert json.loads((ROOT / "data/release-ready.json").read_text()) == []
    assert json.loads((ROOT / "data/release-control.json").read_text())["enabled"] is False
    for forbidden in ("publish-trial.yml", "replenish-trial.yml", "render-trial.yml"):
        assert not (ROOT / ".github/workflows" / forbidden).exists(), "Old batch workflow must remain absent"
    print("PASS: E15 29 source-locked original utterances and 29 independently chosen rests")
    print("PASS: no old masters, no public E15 release, retired mass-release gate remains removed")


if __name__ == "__main__":
    check()
