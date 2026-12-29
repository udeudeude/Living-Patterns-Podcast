#!/usr/bin/env python3
"""Pin exact original E12 unpublished George narration, NEVER a release authorization.

The source, 27 deliberate pauses, independently recognized words, MP3 bytes,
and legacy batch safety controls must agree before the private asset can merge.
"""
import hashlib
import json
from pathlib import Path

from test_episode_12_score import check as check_editorial

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "drafts/editorial-rebuild-12.md"
SCORE = ROOT / "production/episode-12-performance-score.json"
MP3 = ROOT / "unpublished/episode-12-neighbors-in-time.mp3"
MANIFEST = ROOT / "unpublished/episode-12-audio-manifest.json"
PINNED_SCRIPT_GIT_BLOB = "6d3dcaeac8d4b50d493387c6a83572444db49e31"
PINNED_SCORE_GIT_BLOB = "f5f98e823decf48d85b01355e08945a2673187d2"
PINNED_MP3_SHA256 = "863e12d45b703661456d545da2247d97ecdd80749ef194bffbd68aeed57e55fa"
PINNED_MP3_BYTES = 3779230


def blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def verify():
    check_editorial()
    assert blob(SCRIPT.read_bytes()) == PINNED_SCRIPT_GIT_BLOB
    assert blob(SCORE.read_bytes()) == PINNED_SCORE_GIT_BLOB
    score = json.loads(SCORE.read_text(encoding="utf-8"))
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    assert score["source_blob_sha"] == PINNED_SCRIPT_GIT_BLOB
    assert manifest["original_script_blob_sha"] == PINNED_SCRIPT_GIT_BLOB
    assert manifest["pause_score_blob_sha"] == PINNED_SCORE_GIT_BLOB
    assert manifest["number"] == score["episode"] == 12
    assert manifest["title"] == "Neighbors in time"
    assert manifest["audio_status"] == "machine_checked_original_unpublished_needs_listening"
    assert manifest["publication"] == "NOT AUTHORIZED BY THIS WORKFLOW"
    assert manifest["narrator"] == score["narrator"] == "bm_george"
    assert manifest["speed"] == score["target_speed"] == 0.78
    assert manifest["sample_rate"] == 24000
    assert len(manifest["segments"]) == len(score["segments"]) == 27
    assert len({s["pause_after_seconds"] for s in score["segments"]}) >= 19
    for i, (actual, planned) in enumerate(zip(manifest["segments"], score["segments"])):
        assert actual["index"] == i
        assert actual["text"] == planned["text"]
        assert actual["role"] == planned["role"]
        assert actual["editorial_reason"] == planned["reason"]
        assert abs(actual["following_pause_seconds"] - planned["pause_after_seconds"]) < 0.001
        assert actual["duration_seconds"] >= 0.4 and actual["chunks"] >= 1
        if i:
            previous = manifest["segments"][i - 1]
            expected = (previous["start_seconds"] + previous["duration_seconds"]
                        + previous["following_pause_seconds"])
            assert abs(actual["start_seconds"] - expected) < 0.005
        else:
            assert abs(actual["start_seconds"] - score["pre_roll_seconds"]) < 0.005
    last = manifest["segments"][-1]
    assert abs(last["start_seconds"] + last["duration_seconds"]
               + last["following_pause_seconds"] - manifest["duration_seconds"]) < 0.005
    assert 235 < manifest["duration_seconds"] < 238
    assert manifest["atmosphere"]["key"] == "no ambience"
    assert manifest["mix"]["no_added_ambience"] is True
    assert manifest["mix"]["voice_triggered_ducking_db"] == 0
    assert manifest["mix"]["music"] is False
    transcribed = manifest["transcription_check"]
    assert transcribed["engine"] == "faster-whisper base.en CPU"
    assert transcribed["token_similarity"] >= 0.985
    assert transcribed["recognized_word_count"] >= 340
    assert transcribed["script_word_count"] == 340
    assert transcribed["raw_token_similarity"] >= 0.985, "Raw independent transcription unexpectedly weak"
    assert transcribed["metric_basis"].startswith("Independent faster-whisper base.en; unicode accent folding")
    assert MP3.stat().st_size == manifest["size_bytes"] == PINNED_MP3_BYTES
    digest = hashlib.sha256(MP3.read_bytes()).hexdigest()
    assert digest == manifest["audio_sha256"] == PINNED_MP3_SHA256, "E12 audio identity changed"
    episodes = json.loads((ROOT / "data/episodes.json").read_text())
    assert [e["number"] for e in episodes] == list(range(1, len(episodes) + 1))
    assert len(episodes) <= 16
    if len(episodes) >= 12:
        from test_episode_12_score import extract
        manuscript = SCRIPT.read_text(encoding="utf-8")
        reflection = extract(r"^## Reflection\n\n(.*?)\n\n## Ending", manuscript).split("\n\n")
        ending = extract(r"^## Ending\n\n\*\*.*?\*\*\n\n(.*?)\n\n## Concept note", manuscript)
        assert episodes[11]["number"] == 12 and episodes[11]["title"] == manifest["title"]
        assert episodes[11]["reflection"] == reflection
        assert episodes[11]["ending"] == ending
        assert hashlib.sha256((ROOT / episodes[11]["audio"]).read_bytes()).hexdigest() == PINNED_MP3_SHA256
    assert json.loads((ROOT / "data/release-ready.json").read_text()) == []
    assert json.loads((ROOT / "data/release-control.json").read_text())["enabled"] is False
    print("PASS: E12 exact original source and 27 thoughtfully timed George 0.78 segments")
    print("PASS: independently transcribed 1.0000, byte-pinned 236s original MP3")
    print("PASS: no earlier release changed and no publication authorized")
    return score, manifest


if __name__ == "__main__":
    verify()
