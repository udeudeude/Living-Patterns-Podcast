#!/usr/bin/env python3
"""Render only the restored, user-approved Episode 9 into an UNPUBLISHED master.

Does not touch RSS, published files, canonical episodes, reserve or release gate.
All 23 utterances are pinned to the approved manuscript and individual pauses.
Uses the established Kokoro 0.9.4 British George and fixed very quiet CC0
atmosphere from the previously listener-kept library. Fails closed on error.
"""
import hashlib
import json
import subprocess
from pathlib import Path

import numpy as np
from kokoro import KPipeline

from remaster_six import (
    ROOT, SAMPLE_RATE, VOICE, SPEED, voice_segment, get_ambience, mix, encode,
    invoke,
)
from render_trial import transcribe_and_verify
from test_approved_09_score import check as check_approved_script

SCORE_PATH = ROOT / "production/episode-09-performance-score.json"
OUTPUT = ROOT / "unpublished/episode-09-let-privacy-arrive-gradually.mp3"
MANIFEST = ROOT / "unpublished/episode-09-audio-manifest.json"
AMBIENCE_KEY = "awning-rain"  # pre-approved CC0, contrasts E08's Nashville birds
AMBIENCE_START_SECONDS = 5
REST_LEVEL_DBFS = -46.0  # remaster_six.mix subtracts 12: fixed -58 dBFS


def git_blob_sha(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\x00" + raw).hexdigest()


def main():
    check_approved_script()
    assert not OUTPUT.exists() and not MANIFEST.exists(), "Refusing to replace an existing E09 master"
    source = (ROOT / "drafts/editorial-rebuild-09.md").read_bytes()
    score_raw = SCORE_PATH.read_bytes()
    score = json.loads(score_raw)
    assert git_blob_sha(source) == score["source_blob_sha"]
    assert score["episode"] == 9
    assert VOICE == score["narrator"] == "bm_george"
    assert SPEED == score["target_speed"] == 0.78

    pipeline = KPipeline(lang_code="b")
    cursor = round(float(score["pre_roll_seconds"]) * SAMPLE_RATE)
    samples = [np.zeros(cursor, dtype=np.float32)]
    sections = []
    for i, segment in enumerate(score["segments"]):
        text = segment["text"]
        speech, chunks = voice_segment(pipeline, text)
        if len(speech) / SAMPLE_RATE < 0.4 or not np.all(np.isfinite(speech)):
            raise RuntimeError("Invalid voice synthesis at segment " + str(i))
        sections.append({
            "index": i,
            "text": text,
            "role": segment["role"],
            "start_seconds": round(cursor / SAMPLE_RATE, 4),
            "duration_seconds": round(len(speech) / SAMPLE_RATE, 4),
            "following_pause_seconds": segment["pause_after_seconds"],
            "editorial_reason": segment["reason"],
            "chunks": chunks,
        })
        gap = np.zeros(round(float(segment["pause_after_seconds"]) * SAMPLE_RATE),
                       dtype=np.float32)
        samples.extend([speech, gap])
        cursor += len(speech) + len(gap)
    voice = np.concatenate(samples)
    if not 150 < len(voice) / SAMPLE_RATE < 450:
        raise RuntimeError("Implausible Episode 9 narration duration")
    library = json.loads((ROOT / "data/atmosphere-library.json").read_text())
    approved = {rec["key"]: rec for rec in library["kept_sources"]}
    assert AMBIENCE_KEY in approved and approved[AMBIENCE_KEY]["license"] == "CC0"
    atmo, field = get_ambience(approved[AMBIENCE_KEY], len(voice),
                               AMBIENCE_START_SECONDS)
    master, mix_record = mix(voice, atmo, REST_LEVEL_DBFS)
    assert mix_record["voice_triggered_ducking_db"] == 0
    assert mix_record["start_end_fades_only"] is True
    assert -60 < mix_record["background_mixed_rms_dbfs"] < -56
    duration = encode(OUTPUT, master)
    if not 150 < duration < 450:
        raise RuntimeError("Rendered MP3 duration unexpected")
    probe = json.loads(invoke(["ffprobe", "-v", "error", "-show_streams",
                               "-of", "json", str(OUTPUT)]))
    audio = [x for x in probe["streams"] if x.get("codec_type") == "audio"]
    assert len(audio) == 1 and audio[0]["codec_name"] == "mp3"
    assert int(audio[0]["channels"]) == 2
    assert OUTPUT.stat().st_size > 1000000

    expected = " ".join(s["text"] for s in score["segments"])
    transcript = transcribe_and_verify(OUTPUT, expected)
    if transcript["token_similarity"] < .985:
        raise RuntimeError("Narration transcript diverges from source: " +
                           str(transcript["token_similarity"]))
    checksum = hashlib.sha256(OUTPUT.read_bytes()).hexdigest()
    manifest = {
        "number": 9,
        "title": "Let Privacy Arrive Gradually",
        "audio_status": "machine_checked_mixed_candidate_needs_listening",
        "publication": "NOT AUTHORIZED BY THIS WORKFLOW",
        "original_script_blob_sha": score["source_blob_sha"],
        "pause_score_blob_sha": git_blob_sha(score_raw),
        "audio_sha256": checksum,
        "size_bytes": OUTPUT.stat().st_size,
        "duration_seconds": round(duration, 3),
        "narrator": VOICE,
        "speed": SPEED,
        "sample_rate": SAMPLE_RATE,
        "segments": sections,
        "atmosphere": {**field, **{
            "key": AMBIENCE_KEY,
            "label": approved[AMBIENCE_KEY]["label"],
            "creator": approved[AMBIENCE_KEY]["creator"],
            "source_url": approved[AMBIENCE_KEY]["source_url"],
            "license": approved[AMBIENCE_KEY]["license"],
            "license_url": approved[AMBIENCE_KEY].get("license_url"),
        }},
        "mix": mix_record,
        "transcription_check": transcript,
        "caveat": "Automated transcription does not replace an attentive listening review.",
    }
    MANIFEST.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8")
    print("E09 UNPUBLISHED MASTER", OUTPUT.name, checksum, duration,
          "token similarity", transcript["token_similarity"], flush=True)
    # This program deliberately cannot modify the live feed or authorize itself.
    assert json.loads((ROOT / "data/release-ready.json").read_text()) == []
    assert json.loads((ROOT / "data/release-control.json").read_text())["enabled"] is False


if __name__ == "__main__":
    main()
