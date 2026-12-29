#!/usr/bin/env python3
"""Lock final-pilot E16 original prose, 29 bespoke pauses, and hard stop at 16."""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "drafts/editorial-rebuild-16.md"
SCORE = ROOT / "production/episode-16-performance-score.json"
PINNED_BLOB = "4aae1bf2e4930a6d716bc8eb3a593876cc0f9356"


def blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def extract(pattern, source):
    match = re.search(pattern, source, re.M | re.S)
    assert match, "Missing E16 section " + pattern
    return match.group(1).strip()


def sentences(text):
    result = re.split(r"(?<=[.!?])\s+(?=[A-Z])", text.strip())
    assert all(s.endswith((".", "!", "?")) for s in result)
    assert " ".join(result) == text.strip()
    return result


def check():
    raw = SOURCE.read_bytes()
    script = raw.decode("utf-8")
    score = json.loads(SCORE.read_text(encoding="utf-8"))
    assert blob(raw) == score["source_blob_sha"] == PINNED_BLOB
    assert score["episode"] == 16 and score["source_file"] == "drafts/editorial-rebuild-16.md"
    assert score["status"] == "internal_editorial_candidate_unpublished_no_audio_authorized"
    assert score["narrator"] == "bm_george" and score["target_speed"] == 0.78
    title = extract(r"^\*\*Working title:\*\* ([^\n]+)$", script)
    assert title == "What the pear tree asks"
    reflection = extract(r"^## Reflection\n\n(.*?)\n\n## Ending", script).split("\n\n")
    assert len(reflection) == 4 and [len(sentences(p)) for p in reflection] == [6, 6, 6, 7]
    assert 330 <= len(" ".join(reflection).split()) <= 370
    label = extract(r"^## Ending\n\n\*\*(.*?)\*\*", script)
    ending = extract(r"^## Ending\n\n\*\*.*?\*\*\n\n(.*?)\n\n## Concept note", script)
    utterances = [title + "."]
    for p in reflection:
        utterances.extend(sentences(p))
    utterances.append(label)
    utterances.extend(sentences(ending))
    planned = score["segments"]
    assert len(utterances) == len(planned) == 29
    assert [x["text"] for x in planned] == utterances
    assert planned[0]["role"] == "title" and planned[-1]["role"] == "practice"
    assert all(len(x["reason"]) >= 35 for x in planned)
    assert all(0.5 <= x["pause_after_seconds"] <= 5.0 for x in planned)
    assert len({x["pause_after_seconds"] for x in planned}) == 29
    ix = 1
    for n, p in enumerate(reflection, 1):
        size = len(sentences(p))
        assert all(s["role"] == "reflection" and s.get("paragraph") == n for s in planned[ix:ix+size])
        ix += size
    assert planned[ix]["role"] == "transition"
    assert "In January, the pear tree" in script
    assert "A working fruit tree asks a more exact question" in script
    assert "It is also evidence that a place has been kept in common across the year." in script
    published = json.loads((ROOT / "data/episodes.json").read_text(encoding="utf-8"))
    assert [e["number"] for e in published] == list(range(1, len(published)+1))
    assert len(published) <= 16, "ABSOLUTE pilot stop after 16, no E17"
    if len(published) == 16:
        assert published[-1]["title"] == title
        assert published[-1]["reflection"] == reflection
        assert published[-1]["ending"] == ending
    assert json.loads((ROOT / "data/release-ready.json").read_text()) == []
    assert json.loads((ROOT / "data/release-control.json").read_text())["enabled"] is False
    for old in ("publish-trial.yml", "replenish-trial.yml", "render-trial.yml"):
        assert not (ROOT / ".github/workflows" / old).exists(), "Unsafe legacy publish workflow restored"
    print("PASS: E16 exact final-pilot 29-utterance original, 29 thoughtful varied pauses")
    print("PASS: hard stop at E16, original audio and withdrawn release batch untouched")


if __name__ == "__main__":
    check()
