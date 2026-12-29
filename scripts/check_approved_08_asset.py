#!/usr/bin/env python3
"""Fail-closed check for the individually approved E08 script and audio.

This deliberately ignores the withdrawn 7-16 batch reserve. A passing check
does not authorize publication or assert that a person auditioned the sound.
"""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANUSCRIPT = ROOT / "drafts/editorial-rebuild-08.md"
SCORE = ROOT / "production/episode-08-performance-score.json"
MANIFEST = ROOT / "unpublished/episode-08-audio-manifest.json"
AUDIO = ROOT / "unpublished/episode-08-give-the-room-another-direction-of-light.mp3"
APPROVED_SCRIPT_GIT_BLOB = "293561df5b1ba0bfabae0f0097d42cf9b5dd5b87"
APPROVED_AUDIO_SHA256 = "40c6b92bb0ee9f4d7c9a3c55e127731ddf78e55a1771b31db12361aea0d5fcc9"


def require(ok, message):
    if not ok:
        raise AssertionError(message)


def get_script():
    data = MANUSCRIPT.read_bytes()
    git_hash = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\x00" + data).hexdigest()
    require(git_hash == APPROVED_SCRIPT_GIT_BLOB, "Approved episode 8 manuscript changed")
    script = data.decode("utf-8")
    def extract(regex):
        m = re.search(regex, script, flags=re.S | re.M)
        require(m is not None, f"Cannot parse approved episode 8: {regex}")
        return m.group(1).strip()
    title = extract(r"^\*\*Working title:\*\* ([^\\n]+)$")
    description = extract(r"^\*\*Description:\*\* ([^\\n]+)$")
    paragraphs = extract(r"^## Reflection\n\n(.*?)\n\n## Ending").split("\n\n")
    label = extract(r"^## Ending\n\n\*\*(.+?)\*\*")
    ending = extract(r"^## Ending\n\n\*\*.+?\*\*\n\n(.*?)\n\n## Concept note")
    require(len(paragraphs) == 4, "Approved episode 8 requires exactly four paragraphs")
    return {"title": title, "description": description, "reflection": paragraphs,
            "ending_label": label, "ending": ending}


def split_sentences(paragraph):
    return re.split(r"(?<=[.!?])\s+(?=[A-Z])", paragraph.strip())


def verify():
    script = get_script()
    score = json.loads(SCORE.read_text(encoding="utf-8"))
    master = json.loads(MANIFEST.read_text(encoding="utf-8"))
    require(score["source_blob_sha"] == APPROVED_SCRIPT_GIT_BLOB,
            "Timing score targets another manuscript")
    require(master["original_script_blob_sha"] == APPROVED_SCRIPT_GIT_BLOB
            and master["pause_score_blob_sha"] == "6cdc76f2b83caaf7e5a5514ee2320c25ffc5ee51",
            "Narration was produced from another script or timing score")
    require(master["number"] == score["episode"] == 8, "Incorrect episode")
    require(master["publication"] == "NOT AUTHORIZED BY THIS WORKFLOW",
            "Audio manifest's non-publication safeguard removed")
    require(master["narrator"] == score["narrator"] == "bm_george"
            and master["speed"] == score["target_speed"] == 0.78,
            "Unexpected narrator/speed")
    spoken = ([script["title"].rstrip(".!?") + "."]
              + [line for p in script["reflection"] for line in split_sentences(p)]
              + [script["ending_label"]] + split_sentences(script["ending"]))
    require(len(spoken) == 26, "Incomplete approved script sentence inventory")
    score_lines = [s["text"] for s in score["segments"]]
    master_lines = [s["text"] for s in master["segments"]]
    require(spoken == score_lines == master_lines, "Audio score or master differs from every approved sentence")
    require(all(abs(m["following_pause_seconds"] - s["pause_after_seconds"]) < 0.0001
                for m, s in zip(master["segments"], score["segments"])),
            "Actual pause score differs from approved editorial timing")
    require(len({s["pause_after_seconds"] for s in score["segments"]}) >= 12,
            "Pauses are suspiciously uniform")
    require(master["mix"]["voice_triggered_ducking_db"] == 0
            and master["mix"]["start_end_fades_only"] is True,
            "Prohibited ambient volume pumping")
    require(master["atmosphere"]["license"] == "CC0"
            and master["atmosphere"]["key"] == "nashville-park-birds",
            "Unexpected ambience/license")
    library = json.loads((ROOT / "data/atmosphere-library.json").read_text())
    approved = {s["key"]: s for s in library["kept_sources"]}
    require("nashville-park-birds" in approved, "Atmosphere not in approved source library")
    require(master["transcription_check"]["token_similarity"] >= 0.985,
            "Independent transcript differs from approved script")
    require(AUDIO.stat().st_size == master["size_bytes"] > 700000,
            "Unpublished recording size differs from approved manifest")
    digest = hashlib.sha256(AUDIO.read_bytes()).hexdigest()
    require(digest == master["audio_sha256"] == APPROVED_AUDIO_SHA256,
            "Unpublished recording bytes do not match validated audio master")
    require(215 < master["duration_seconds"] < 223, "Unexpected duration")

    published = json.loads((ROOT / "data/episodes.json").read_text())
    numbers = [e["number"] for e in published]
    require(len(numbers) >= 7 and len(numbers) <= 16 and numbers == list(range(1, len(numbers) + 1)),
            "Unexpected release order or inventory")
    require(published[6]["title"] == "Know where the hills are",
            "Previously rejected episode 7 is present instead of approved episode 7")
    if len(published) >= 8:
        require(published[7]["title"] == script["title"], "Published episode 8 changed title")
        require(published[7]["reflection"] == script["reflection"]
                and published[7]["ending"] == script["ending"],
                "Published episode 8 has different words from the approved script")
    control = json.loads((ROOT / "data/release-control.json").read_text())
    require(control["enabled"] is False, "Withdrawn batch publishing gate must stay disabled")
    require(json.loads((ROOT / "data/release-ready.json").read_text()) == [],
            "Withdrawn mass-production reserve must stay empty")
    require(not (ROOT / "2026-12-28-07-oregon-experiment-spacious-v4.mp3").exists(),
            "Rejected episode 7 is still available")
    print("PASS: E08 exact user-approved words, individual pauses, approved voice, fixed ambience, original MP3 SHA-256")
    print("PASS: approved episodes and old six preserved; withdrawn batch gate disabled")
    return script, score, master


if __name__ == "__main__":
    verify()
