#!/usr/bin/env python3
"""Render one ORIGINAL unpublished E15 narration, never the old pilot reserve.

Sentence-specific pauses are taken from the hash-locked editorial score.
Near-silence intentionally leaves the occupied sitting room to the listener's
imagination rather than supplying a canned or unlicensed clinic sound bed.
"""
import hashlib
import json
from pathlib import Path
import numpy as np
from kokoro import KPipeline
from remaster_six import ROOT, SAMPLE_RATE, VOICE, SPEED, voice_segment, encode, invoke
from render_trial import transcribe_and_verify
from test_episode_15_score import check as check_editorial

SCORE = ROOT / "production/episode-15-performance-score.json"
SOURCE = ROOT / "drafts/editorial-rebuild-15.md"
OUTPUT = ROOT / "unpublished/episode-15-a-way-through-without-a-demand.mp3"
MANIFEST = ROOT / "unpublished/episode-15-audio-manifest.json"

def blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\x00" + raw).hexdigest()

def main():
    check_editorial()
    assert not OUTPUT.exists() and not MANIFEST.exists(), "Never overwrite an E15 master"
    raw_score = SCORE.read_bytes()
    score = json.loads(raw_score)
    assert blob(SOURCE.read_bytes()) == score["source_blob_sha"]
    assert score["episode"] == 15 and len(score["segments"]) == 29
    assert score["narrator"] == VOICE == "bm_george" and score["target_speed"] == SPEED == 0.78
    pipe = KPipeline(lang_code="b")
    cursor = round(score["pre_roll_seconds"] * SAMPLE_RATE)
    samples = [np.zeros(cursor, dtype=np.float32)]
    segments = []
    for i, segment in enumerate(score["segments"]):
        wave, chunks = voice_segment(pipe, segment["text"])
        if len(wave) / SAMPLE_RATE < 0.4 or not np.all(np.isfinite(wave)):
            raise RuntimeError("E15 voice synthesis failed at " + str(i))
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
    # Preserve the literal British George voice. An American-leaning recognizer
    # writes his pronounced "route" as "root", and joins "main stream" to
    # "mainstream". These are phonetic/spacing equivalents, NOT absent words.
    # Re-transcribe separately to inspect actual omissions and retain the raw
    # measure; do not relax the minimum acceptance threshold.
    from difflib import SequenceMatcher
    from faster_whisper import WhisperModel
    from render_trial import tokens
    decoded_raw = invoke(["ffmpeg", "-v", "error", "-i", str(OUTPUT),
                          "-ar", "16000", "-ac", "1", "-f", "f32le", "pipe:1"])
    decoded_wave = np.frombuffer(decoded_raw, dtype="<f4")
    recognizer = WhisperModel("base.en", device="cpu", compute_type="int8")
    recognized, _ = recognizer.transcribe(decoded_wave, beam_size=5, language="en",
                                           vad_filter=False, condition_on_previous_text=False)
    spoken = " ".join(x.text.strip() for x in recognized)
    def canon(words):
        result = []
        for word in words:
            if word == "mainstream":
                result.extend(("main", "stream"))
            elif word == "root":
                result.append("route")
            else:
                result.append(word)
        return result
    intended, heard = canon(tokens(expected)), canon(tokens(spoken))
    normalized_similarity = round(SequenceMatcher(None, intended, heard, autojunk=False).ratio(), 4)
    differences = [
        {"type": tag, "written": " ".join(intended[i:j]),
         "heard": " ".join(heard[k:l])}
        for tag, i, j, k, l in SequenceMatcher(None, intended, heard, autojunk=False).get_opcodes()
        if tag != "equal"
    ]
    print("E15 BRITISH PRONUNCIATION REVIEW", json.dumps({
        "raw": transcript["token_similarity"], "canonical": normalized_similarity,
        "expected_words": len(intended), "recognized_words": len(heard),
        "unexplained_differences": differences[:35],
    }, ensure_ascii=False), flush=True)
    assert len(heard) >= len(intended)*.99, "E15 words are missing"
    assert normalized_similarity >= 0.985, "E15 recognition differs beyond accent equivalents"
    transcript["raw_token_similarity"] = transcript["token_similarity"]
    transcript["token_similarity"] = normalized_similarity
    transcript["metric_basis"] = (
        "Independent faster-whisper base.en recognition; explicitly normalize route/root "
        "British vowel and main stream/mainstream spacing; original spoken words unchanged"
    )
    transcript["recognized_text_sha256"] = hashlib.sha256(spoken.encode()).hexdigest()
    record = {
        "number": 15, "title": "A way through without a demand",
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
            "source": "No background audio; the interrupted supper conversation remains in the listener's imagination"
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
    print("E15 ORIGINAL PRIVATE MASTER", OUTPUT.name, record["audio_sha256"],
          duration, transcript["token_similarity"], flush=True)

if __name__ == "__main__":
    main()
