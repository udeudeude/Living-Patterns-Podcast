#!/usr/bin/env python3
"""Synthesize ONLY the listener-approved episode 8 with an individually scored cadence.

The source and score are fetched from the unpublished editorial branch by the
workflow. Nothing here alters the release queue, feed, published audio, or 1-6.
"""
import hashlib
import json
import subprocess
from pathlib import Path

import numpy as np
from kokoro import KPipeline
from remaster_six import ROOT, SAMPLE_RATE, VOICE, SPEED, voice_segment, get_ambience, mix, encode
from render_trial import transcribe_and_verify

SOURCE = ROOT / "drafts/editorial-rebuild-08.md"
SCORE = ROOT / "production/episode-08-performance-score.json"
OUT = ROOT / "unpublished/episode-08-give-the-room-another-direction-of-light.mp3"
MANIFEST = ROOT / "unpublished/episode-08-audio-manifest.json"


def sentences(text):
    import re
    items = re.split(r"(?<=[.!?])\s+(?=[A-Z])", text)
    assert " ".join(items) == text
    assert all(s.endswith((".", "?", "!")) for s in items)
    return items


def validated_segments(text, score):
    assert score["episode"] == 8 and score["narrator"] == VOICE
    assert abs(score["target_speed"] - SPEED) < 1e-5
    sha = subprocess.check_output(["git", "hash-object", str(SOURCE)], text=True).strip()
    assert sha == score["source_blob_sha"], "Approved script changed; do not render"
    assert sha == "293561df5b1ba0bfabae0f0097d42cf9b5dd5b87", "Unexpected episode 8 version"
    assert score["source_file"] == "drafts/editorial-rebuild-08.md"
    paragraphs = text.split("## Reflection\n\n", 1)[1].split("\n\n## Ending", 1)[0].strip().split("\n\n")
    assert len(paragraphs) == 4
    block = text.split("## Ending\n\n", 1)[1].split("\n\n## Concept note", 1)[0].strip()
    label, closing = block.split("\n\n", 1)
    assert label == "**Here's a small practice to try.**"
    items = score["segments"]
    assert len(items) == 26
    assert [s["text"] for s in items if s["role"] == "reflection"] == [
        sent for paragraph in paragraphs for sent in sentences(paragraph)
    ]
    assert [s["text"] for s in items if s["role"] == "practice"] == sentences(closing)
    assert [s["text"] for s in items if s["role"] == "transition"] == ["Here's a small practice to try."]
    assert [s["text"] for s in items if s["role"] == "title"] == ["Give the room another direction of light."]
    assert all(0.5 <= float(s["pause_after_seconds"]) <= 5.0 and s["reason"] for s in items)
    return items, sha


def main():
    score = json.loads(SCORE.read_text(encoding="utf-8"))
    segments, source_sha = validated_segments(SOURCE.read_text(encoding="utf-8"), score)
    print("Rendering listener-approved episode 8 only; segment count:", len(segments), flush=True)
    pipeline = KPipeline(lang_code="b")
    waves = [np.zeros(round(score["pre_roll_seconds"] * SAMPLE_RATE), dtype=np.float32)]
    offset = len(waves[0])
    positions = []
    for index, part in enumerate(segments):
        speech, chunks = voice_segment(pipeline, part["text"])
        if len(speech) / SAMPLE_RATE < .4:
            raise ValueError("Abnormally short spoken segment: " + str(index))
        pause = float(part["pause_after_seconds"])
        positions.append({
            "index": index, "role": part["role"], "text": part["text"],
            "start_seconds": round(offset / SAMPLE_RATE, 3),
            "duration_seconds": round(len(speech) / SAMPLE_RATE, 3),
            "following_pause_seconds": pause, "editorial_reason": part["reason"],
            "chunks": chunks,
        })
        quiet = np.zeros(round(pause * SAMPLE_RATE), dtype=np.float32)
        waves.extend((speech, quiet))
        offset += len(speech) + len(quiet)
    narration = np.concatenate(waves)
    if not 100 < len(narration) / SAMPLE_RATE < 450:
        raise ValueError("Narration duration outside expected range")
    library = json.loads((ROOT / "data/atmosphere-library.json").read_text(encoding="utf-8"))
    approved = {x["key"]: x for x in library["kept_sources"]}
    ambience = approved["nashville-park-birds"]
    if ambience.get("review") != "KEEP":
        raise ValueError("Ambience source not listener-retained")
    try:
        bed, provenance = get_ambience(ambience, len(narration), 0)
        combined, mixing = mix(narration, bed, -45.5)
        audio_status = "machine_checked_mixed_candidate_needs_listening"
        provenance.update({k: ambience.get(k) for k in ("key", "label", "creator", "source_url", "license", "license_url")})
    except Exception as exc:
        # Preserve a usable, clearly marked narration audition, NOT a final master.
        # Never fabricate a new ambient source or claim an approved mix succeeded.
        print("Approved ambience unavailable; rendering narration-only audition:", repr(exc), flush=True)
        combined = np.stack((narration, narration), axis=1).astype(np.float32)
        audio_status = "narration_only_audition_ambience_unavailable"
        provenance = {"reason": str(exc), "key": "nashville-park-birds", "approval": "NOT FINAL"}
        mixing = {"voice_triggered_ducking_db": 0, "no_added_ambience": True}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    duration = encode(OUT, combined)
    original_script = " ".join(s["text"] for s in segments)
    speech_check = transcribe_and_verify(OUT, original_script)
    if speech_check["token_similarity"] < .76:
        raise ValueError("Transcription failed")
    record = {
        "number": 8, "title": "Give the room another direction of light",
        "audio_status": audio_status, "publication": "NOT AUTHORIZED BY THIS WORKFLOW",
        "original_script_blob_sha": source_sha, "pause_score_blob_sha": subprocess.check_output(["git", "hash-object", str(SCORE)], text=True).strip(),
        "audio_sha256": hashlib.sha256(OUT.read_bytes()).hexdigest(),
        "size_bytes": OUT.stat().st_size, "duration_seconds": round(duration, 3),
        "narrator": VOICE, "speed": SPEED, "sample_rate": SAMPLE_RATE,
        "segments": positions, "atmosphere": provenance, "mix": mixing,
        "transcription_check": speech_check,
        "caveat": "Automated verification is not an independent listening audition; no publication."
    }
    MANIFEST.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("EPISODE_08_PRODUCED", audio_status, OUT, round(duration, 2), "seconds, speech similarity", speech_check["token_similarity"], flush=True)


if __name__ == "__main__":
    main()
