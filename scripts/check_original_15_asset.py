#!/usr/bin/env python3
"""Fail-closed audit of the exact ORIGINAL E15 private recording; not a release gate."""
import hashlib
import json
from pathlib import Path

from test_episode_15_score import check as check_editorial, extract

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "drafts/editorial-rebuild-16.md"
SCORE = ROOT / "production/episode-15-performance-score.json"
MP3 = ROOT / "unpublished/episode-15-a-way-through-without-a-demand.mp3"
MANIFEST = ROOT / "unpublished/episode-15-audio-manifest.json"
PINNED_SCRIPT_BLOB = "012f2f9063720dfc2a9de00a5d702470f07ce16b"
PINNED_SCORE_BLOB = "a77dc509109df7531fe36d0efeb0f0f362fd513b"
PINNED_MP3_SHA256 = "861f24de0c7115ce6c512c8cc15debb43e2779b996880578c2392efd6376b88b"
PINNED_MP3_BYTES = 3948503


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
    assert manifest["number"] == score["episode"] == 15
    assert manifest["title"] == "A way through without a demand"
    assert manifest["audio_status"] == "machine_checked_original_unpublished_needs_listening"
    assert manifest["publication"] == "NOT AUTHORIZED BY THIS WORKFLOW"
    assert manifest["narrator"] == score["narrator"] == "bm_george"
    assert manifest["speed"] == score["target_speed"] == 0.78
    assert manifest["sample_rate"] == 24000
    assert len(manifest["segments"]) == len(score["segments"]) == 29
    assert len({s["pause_after_seconds"] for s in score["segments"]}) == 29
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
    assert 245 < manifest["duration_seconds"] < 249
    assert manifest["atmosphere"]["key"] == "no ambience"
    assert manifest["mix"]["no_added_ambience"] is True
    assert manifest["mix"]["voice_triggered_ducking_db"] == 0
    assert manifest["mix"]["music"] is False
    words = manifest["transcription_check"]
    assert words["engine"] == "faster-whisper base.en CPU"
    assert words["script_word_count"] == 361
    assert words["recognized_word_count"] >= 358
    assert words["token_similarity"] >= 0.985
    assert MP3.stat().st_size == manifest["size_bytes"] == PINNED_MP3_BYTES
    assert hashlib.sha256(MP3.read_bytes()).hexdigest() == manifest["audio_sha256"] == PINNED_MP3_SHA256
    episodes = json.loads((ROOT / "data/episodes.json").read_text(encoding="utf-8"))
    assert [e["number"] for e in episodes] == list(range(1, len(episodes) + 1))
    assert len(episodes) <= 16
    if len(episodes) >= 15:
        manuscript = SCRIPT.read_text(encoding="utf-8")
        paragraphs = extract(r"^## Reflection\n\n(.*?)\n\n## Ending", manuscript).split("\n\n")
        ending = extract(r"^## Ending\n\n\*\*.*?\*\*\n\n(.*?)\n\n## Concept note", manuscript)
        assert episodes[14]["number"] == 15 and episodes[14]["title"] == manifest["title"]
        assert episodes[14]["reflection"] == paragraphs
        assert episodes[14]["ending"] == ending
        assert hashlib.sha256((ROOT / episodes[14]["audio"]).read_bytes()).hexdigest() == PINNED_MP3_SHA256
    assert json.loads((ROOT / "data/release-ready.json").read_text()) == []
    assert json.loads((ROOT / "data/release-control.json").read_text())["enabled"] is False
    for obsolete in ("publish-trial.yml", "replenish-trial.yml", "render-trial.yml"):
        assert not (ROOT / ".github/workflows" / obsolete).exists(), "Unsafe mass-release workflow restored"
    print("PASS: E15 original 29-segment source, pacing, complete original MP3 and transcript pinned")
    print("PASS: E15 unpublished; prior episodes and old release queue protected")
    return score, manifest


if __name__ == "__main__":
    verify()
