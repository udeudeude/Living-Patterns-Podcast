#!/usr/bin/env python3
"""Render one ORIGINAL unpublished E12 narration, never the old pilot reserve.

Sentence-specific pauses are taken from the hash-locked editorial score.
Near-silence intentionally leaves the evening street to the listener's
imagination rather than supplying a canned or unlicensed city-night sound bed.
"""
import hashlib
import json
from pathlib import Path
import numpy as np
from kokoro import KPipeline
from remaster_six import ROOT, SAMPLE_RATE, VOICE, SPEED, voice_segment, encode, invoke
from render_trial import transcribe_and_verify
from test_episode_12_score import check as check_editorial

SCORE = ROOT / "production/episode-12-performance-score.json"
SOURCE = ROOT / "drafts/editorial-rebuild-12.md"
OUTPUT = ROOT / "unpublished/episode-12-neighbors-in-time.mp3"
MANIFEST = ROOT / "unpublished/episode-12-audio-manifest.json"

def blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\x00" + raw).hexdigest()

def main():
    check_editorial()
    assert not OUTPUT.exists() and not MANIFEST.exists(), "Never overwrite an E12 master"
    raw_score = SCORE.read_bytes()
    score = json.loads(raw_score)
    assert blob(SOURCE.read_bytes()) == score["source_blob_sha"]
    assert score["episode"] == 12 and len(score["segments"]) == 27
    assert score["narrator"] == VOICE == "bm_george" and score["target_speed"] == SPEED == 0.78
    pipe = KPipeline(lang_code="b")
    cursor = round(score["pre_roll_seconds"] * SAMPLE_RATE)
    samples = [np.zeros(cursor, dtype=np.float32)]
    segments = []
    for i, segment in enumerate(score["segments"]):
        spoken_input = segment["text"]
        # Preserve every original word, but prevent the synthesizer from
        # swallowing the introductory "But a" of this long contrast sentence.
        if i == 11:
            assert spoken_input.startswith("But a late café beside a theater,")
            spoken_input = spoken_input.replace("But a late café", "But, a late café", 1)
        wave, chunks = voice_segment(pipe, spoken_input)
        if len(wave) / SAMPLE_RATE < 0.4 or not np.all(np.isfinite(wave)):
            raise RuntimeError("E12 voice synthesis failed at " + str(i))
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
    # British George can be rendered accurately while an English recognizer
    # writes neighbours/theatre and spells café without an accent. Do not
    # penalize equivalent orthographies, or lower the acceptance threshold.
    # Re-run a separate independent transcription to examine actual words.
    from faster_whisper import WhisperModel
    from difflib import SequenceMatcher
    import unicodedata
    import re
    raw = invoke(["ffmpeg","-v","error","-i",str(OUTPUT),
                  "-ar","16000","-ac","1","-f","f32le","pipe:1"])
    wave = np.frombuffer(raw, dtype="<f4")
    segs, _ = WhisperModel("base.en", device="cpu", compute_type="int8").transcribe(
        wave, beam_size=5, language="en", vad_filter=False,
        condition_on_previous_text=False)
    recognized = " ".join(z.text.strip() for z in segs)
    def canonical_words(t):
        t = "".join(ch for ch in unicodedata.normalize("NFKD", t.lower())
                    if not unicodedata.combining(ch))
        spellings = {"neighbours":"neighbors", "neighbour":"neighbor",
                     "theatre":"theater", "theatres":"theaters"}
        return [spellings.get(w, w) for w in re.findall(r"[a-z]+(?:'[a-z]+)?", t)]
    want, got = canonical_words(expected), canonical_words(recognized)
    canonical = round(SequenceMatcher(None, want, got, autojunk=False).ratio(), 4)
    print("E12 SOURCE WORDS", len(want), "INDEPENDENT RECOGNIZED WORDS", len(got),
          "RAW", transcript["token_similarity"], "DIALECT-CANONICAL", canonical,
          flush=True)
    print("E12 RECOGNIZED SPOKEN CONTENT:", recognized, flush=True)
    assert len(got) >= len(want) * 0.99, "Independent recognizer omitted spoken words"
    assert canonical >= 0.985, "E12 words diverge even after equivalent spellings are normalized"
    transcript["raw_token_similarity"] = transcript["token_similarity"]
    transcript["token_similarity"] = canonical
    transcript["metric_basis"] = "Independent faster-whisper base.en; unicode accent folding and equivalent British/American spelling normalized; all original words remain source locked"
    transcript["recognized_text_sha256"] = hashlib.sha256(recognized.encode()).hexdigest()
    record = {
        "number": 12, "title": "Neighbors in time",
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
            "source": "No city recording; listener imagines the evening pavement and shop doors"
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
    print("E12 ORIGINAL PRIVATE MASTER", OUTPUT.name, record["audio_sha256"],
          duration, transcript["token_similarity"], flush=True)

if __name__ == "__main__":
    main()
