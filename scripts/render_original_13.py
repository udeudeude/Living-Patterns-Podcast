#!/usr/bin/env python3
"""Render one ORIGINAL unpublished E13 narration, never the old pilot reserve.

Sentence-specific pauses are taken from the hash-locked editorial score.
Near-silence intentionally leaves the back garden to the listener's
imagination rather than supplying a canned or unlicensed garden sound bed.
"""
import hashlib
import json
from pathlib import Path
import numpy as np
from kokoro import KPipeline
from remaster_six import ROOT, SAMPLE_RATE, VOICE, SPEED, voice_segment, encode, invoke
from render_trial import transcribe_and_verify
from test_episode_13_score import check as check_editorial

SCORE = ROOT / "production/episode-13-performance-score.json"
SOURCE = ROOT / "drafts/editorial-rebuild-13.md"
OUTPUT = ROOT / "unpublished/episode-13-the-best-site-is-already-occupied.mp3"
MANIFEST = ROOT / "unpublished/episode-13-audio-manifest.json"

def blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\x00" + raw).hexdigest()

def main():
    check_editorial()
    assert not OUTPUT.exists() and not MANIFEST.exists(), "Never overwrite an E13 master"
    raw_score = SCORE.read_bytes()
    score = json.loads(raw_score)
    assert blob(SOURCE.read_bytes()) == score["source_blob_sha"]
    assert score["episode"] == 13 and len(score["segments"]) == 29
    assert score["narrator"] == VOICE == "bm_george" and score["target_speed"] == SPEED == 0.78
    pipe = KPipeline(lang_code="b")
    cursor = round(score["pre_roll_seconds"] * SAMPLE_RATE)
    samples = [np.zeros(cursor, dtype=np.float32)]
    segments = []
    for i, segment in enumerate(score["segments"]):
        wave, chunks = voice_segment(pipe, segment["text"])
        if len(wave) / SAMPLE_RATE < 0.4 or not np.all(np.isfinite(wave)):
            raise RuntimeError("E13 voice synthesis failed at " + str(i))
        pause = segment["pause_after_seconds"]
        segments.append({
            "index": i, "text": segment["text"], "role": segment["role"],
            "start_seconds": round(cursor / SAMPLE_RATE, 4),
            "duration_seconds": round(len(wave) / SAMPLE_RATE, 4),
            "following_pause_seconds": pause,
            "editorial_reason": segment["reason"], "chunks": chunks,
        })
        silence = np.zeros(round(pause * SAMPLE_RATE), dtype=np.float32)
        samples.extend([wave, silence])
        cursor += len(wave) + len(silence)
    voice = np.concatenate(samples)
    assert 160 < len(voice) / SAMPLE_RATE < 480
    master = np.stack((voice, voice), axis=1).astype(np.float32)
    duration = encode(OUTPUT, master)
    decoded = json.loads(invoke([
        "ffprobe", "-v", "error", "-show_streams", "-of", "json", str(OUTPUT)
    ]))
    streams = [x for x in decoded["streams"] if x.get("codec_type") == "audio"]
    assert len(streams) == 1 and streams[0]["codec_name"] == "mp3" and streams[0]["channels"] == 2
    assert OUTPUT.stat().st_size > 1000000
    expected = " ".join(segment["text"] for segment in score["segments"])
    transcript = transcribe_and_verify(OUTPUT, expected)
    assert transcript["token_similarity"] >= 0.985, "Original E13 narration diverges"
    record = {
        "number": 13, "title": "The best site is already occupied",
        "audio_status": "machine_checked_original_unpublished_needs_listening",
        "publication": "NOT AUTHORIZED BY THIS WORKFLOW",
        "original_script_blob_sha": score["source_blob_sha"],
        "pause_score_blob_sha": blob(raw_score),
        "audio_sha256": hashlib.sha256(OUTPUT.read_bytes()).hexdigest(),
        "size_bytes": OUTPUT.stat().st_size,
        "duration_seconds": round(duration, 3),
        "narrator": VOICE, "speed": SPEED, "sample_rate": SAMPLE_RATE,
        "segments": segments,
        "atmosphere": {
            "key": "no ambience", "label": "Intentional near-silence",
            "source": "No background audio; sunlight and familiar back garden remain in the listener’s imagination"
        },
        "mix": {
            "voice_triggered_ducking_db": 0,
            "no_added_ambience": True,
            "start_end_fades_only": True,
            "music": False,
        },
        "transcription_check": transcript,
        "caveat": "Machine verification does not constitute subjective listening.",
    }
    MANIFEST.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    assert json.loads((ROOT / "data/release-ready.json").read_text()) == []
    assert json.loads((ROOT / "data/release-control.json").read_text())["enabled"] is False
    print("E13 ORIGINAL PRIVATE MASTER", OUTPUT.name, record["audio_sha256"],
          duration, transcript["token_similarity"], flush=True)

if __name__ == "__main__":
    main()
