#!/usr/bin/env python3
"""Fail-closed audit of the exact ORIGINAL E14 private recording; not a release gate."""
import hashlib
import json
from pathlib import Path

from test_episode_14_score import check as check_editorial, extract

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "drafts/editorial-rebuild-14.md"
SCORE = ROOT / "production/episode-14-performance-score.json"
MP3 = ROOT / "unpublished/episode-14-within-earshot.mp3"
MANIFEST = ROOT / "unpublished/episode-14-audio-manifest.json"
PINNED_SCRIPT_BLOB = "4ddc3ba3869db05b8247c5f49f79a85fc0e5484c"
PINNED_SCORE_BLOB = "cfd87e57934a70e615836d1a12aa32eec3f3f1a9"
PINNED_MP3_SHA256 = "7a5bfb30b2929296e3af3767cda67a3918a6ce79416127a053d5986bf98576ef"
PINNED_MP3_BYTES = 4011615


def blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def verify():
    check_editorial()
    assert blob(SCRIPT.read_bytes()) == PINNED_SCRIPT_BLOB
    assert blob(SCORE.read_bytes()) == PINNED_SCORE_BLOB
    score = json.loads(SCORE.read_text(encoding="utf-8"))
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    assert score["source_blob_sha"] == manifest["original_script_blob_sha"] == PINNED_SCRIPT_BLOB
    assert manifest["pause_score_blob_sha"] == PINNED_SCORE_BLOB
    assert manifest["number"] == score["episode"] == 14
    assert manifest["title"] == "Within earshot"
    assert manifest["audio_status"] == "machine_checked_original_unpublished_needs_listening"
    assert manifest["publication"] == "NOT AUTHORIZED BY THIS WORKFLOW"
    assert manifest["narrator"] == score["narrator"] == "bm_george"
    assert manifest["speed"] == score["target_speed"] == 0.78
    assert manifest["sample_rate"] == 24000
    assert len(manifest["segments"]) == len(score["segments"]) == 30
    assert len({s["pause_after_seconds"] for s in score["segments"]}) == 30
    for i, (actual, planned) in enumerate(zip(manifest["segments"], score["segments"])):
        assert actual["index"] == i
        assert actual["text"] == planned["text"]
        assert actual["role"] == planned["role"]
        assert actual["editorial_reason"] == planned["reason"]
        assert abs(actual["following_pause_seconds"] - planned["pause_after_seconds"]) < 0.001
        assert actual["duration_seconds"] > 0.4 and actual["chunks"] >= 1
        if i:
            previous = manifest["segments"][i - 1]
            calculated = (previous["start_seconds"] + previous["duration_seconds"]
                          + previous["following_pause_seconds"])
        else:
            calculated = score["pre_roll_seconds"]
        assert abs(actual["start_seconds"] - calculated) < 0.005
    last = manifest["segments"][-1]
    assert abs(last["start_seconds"] + last["duration_seconds"]
               + last["following_pause_seconds"] - manifest["duration_seconds"]) < 0.005
    assert 250 < manifest["duration_seconds"] < 252
    assert manifest["atmosphere"]["key"] == "no ambience"
    assert manifest["mix"]["no_added_ambience"] is True
    assert manifest["mix"]["voice_triggered_ducking_db"] == 0
    assert manifest["mix"]["music"] is False
    words = manifest["transcription_check"]
    assert words["engine"] == "faster-whisper base.en CPU"
    assert words["script_word_count"] == 351
    assert words["recognized_word_count"] == 351
    assert words["token_similarity"] >= 0.99
    assert MP3.stat().st_size == manifest["size_bytes"] == PINNED_MP3_BYTES
    assert hashlib.sha256(MP3.read_bytes()).hexdigest() == manifest["audio_sha256"] == PINNED_MP3_SHA256
    episodes = json.loads((ROOT / "data/episodes.json").read_text(encoding="utf-8"))
    assert [e["number"] for e in episodes] == list(range(1, len(episodes) + 1))
    assert len(episodes) <= 16
    if len(episodes) >= 14:
        manuscript = SCRIPT.read_text(encoding="utf-8")
        paragraphs = extract(r"^## Reflection\n\n(.*?)\n\n## Ending", manuscript).split("\n\n")
        ending = extract(r"^## Ending\n\n\*\*.*?\*\*\n\n(.*?)\n\n## Concept note", manuscript)
        assert episodes[13]["number"] == 14 and episodes[13]["title"] == manifest["title"]
        assert episodes[13]["reflection"] == paragraphs
        assert episodes[13]["ending"] == ending
        assert hashlib.sha256((ROOT / episodes[13]["audio"]).read_bytes()).hexdigest() == PINNED_MP3_SHA256
    assert json.loads((ROOT / "data/release-ready.json").read_text()) == []
    assert json.loads((ROOT / "data/release-control.json").read_text())["enabled"] is False
    for obsolete in ("publish-trial.yml", "replenish-trial.yml", "render-trial.yml"):
        assert not (ROOT / ".github/workflows" / obsolete).exists(), "Unsafe mass-release workflow restored"
    print("PASS: E14 approved 30-segment source, pacing, complete original MP3 and transcript pinned")
    print("PASS: E14 unpublished; prior episodes and old release queue protected")
    return score, manifest


if __name__ == "__main__":
    verify()
