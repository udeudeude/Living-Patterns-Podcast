#!/usr/bin/env python3
"""Fail-closed proof of the original E10 unpublished George master.

Pins the edited manuscript, pause score, media file and transcript record.
This authorizes no publication. Future one-at-a-time release checks must
independently enforce sequence, Eastern calendar date, time and protected PR.
"""
import hashlib
import json
from pathlib import Path

from test_episode_10_score import check as check_editorial

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "drafts/editorial-rebuild-10.md"
SCORE = ROOT / "production/episode-10-performance-score.json"
MP3 = ROOT / "unpublished/episode-10-let-the-chairs-disagree.mp3"
MANIFEST = ROOT / "unpublished/episode-10-audio-manifest.json"
ORIGINAL_SCRIPT_GIT_BLOB = "91616fd8801d07582134db7ff8a62b9c30437f47"
SCORE_GIT_BLOB = "ba7a1d6574b3f001ceab87a103a2be84c1e56c6b"
ORIGINAL_MP3_SHA256 = "683542f82ae49a13a04afbb13fe4103f7ae0aaf172b4dd8605ccd83a882099f9"
ORIGINAL_MP3_BYTES = 3826459


def blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()


def verify():
    check_editorial()
    assert blob(SCRIPT.read_bytes()) == ORIGINAL_SCRIPT_GIT_BLOB, "Original E10 text changed"
    assert blob(SCORE.read_bytes()) == SCORE_GIT_BLOB, "Original E10 pause score changed"
    score = json.loads(SCORE.read_text(encoding="utf-8"))
    master = json.loads(MANIFEST.read_text(encoding="utf-8"))
    assert score["source_blob_sha"] == ORIGINAL_SCRIPT_GIT_BLOB
    assert master["original_script_blob_sha"] == ORIGINAL_SCRIPT_GIT_BLOB
    assert master["pause_score_blob_sha"] == SCORE_GIT_BLOB
    assert master["number"] == score["episode"] == 10
    assert master["title"] == "Let the chairs disagree"
    assert master["audio_status"] == "machine_checked_original_unpublished_needs_listening"
    assert master["publication"] == "NOT AUTHORIZED BY THIS WORKFLOW"
    assert master["narrator"] == score["narrator"] == "bm_george"
    assert master["speed"] == score["target_speed"] == 0.78
    assert master["sample_rate"] == 24000
    assert len(master["segments"]) == len(score["segments"]) == 27
    assert len({s["pause_after_seconds"] for s in score["segments"]}) >= 15
    for i, (actual, planned) in enumerate(zip(master["segments"], score["segments"])):
        assert actual["index"] == i
        assert actual["text"] == planned["text"], "Spoken text differs from original at " + str(i)
        assert actual["role"] == planned["role"]
        assert actual["editorial_reason"] == planned["reason"]
        assert abs(actual["following_pause_seconds"] - planned["pause_after_seconds"]) < 0.001
        assert actual["duration_seconds"] >= 0.4 and actual["chunks"] >= 1
        if i:
            previous = master["segments"][i - 1]
            expected = (previous["start_seconds"] + previous["duration_seconds"]
                        + previous["following_pause_seconds"])
            assert abs(actual["start_seconds"] - expected) < 0.005, "Timing gap/overlap at " + str(i)
        else:
            assert abs(actual["start_seconds"] - score["pre_roll_seconds"]) < 0.005
    final = master["segments"][-1]
    assert abs((final["start_seconds"] + final["duration_seconds"]
                + final["following_pause_seconds"]) - master["duration_seconds"]) < 0.005
    assert 237 <= master["duration_seconds"] <= 241
    assert master["atmosphere"]["key"] == "no ambience"
    assert master["mix"]["no_added_ambience"] is True
    assert master["mix"]["voice_triggered_ducking_db"] == 0
    assert master["mix"]["music"] is False
    assert master["transcription_check"]["engine"] == "faster-whisper base.en CPU"
    assert master["transcription_check"]["token_similarity"] >= 0.985
    assert master["transcription_check"]["script_word_count"] == 336
    assert master["transcription_check"]["recognized_word_count"] >= 334
    assert MP3.stat().st_size == master["size_bytes"] == ORIGINAL_MP3_BYTES
    digest = hashlib.sha256(MP3.read_bytes()).hexdigest()
    assert digest == master["audio_sha256"] == ORIGINAL_MP3_SHA256, "MP3 replaced or corrupted"
    episodes = json.loads((ROOT / "data/episodes.json").read_text(encoding="utf-8"))
    assert [e["number"] for e in episodes] == list(range(1, len(episodes) + 1))
    assert len(episodes) <= 16
    if len(episodes) >= 10:
        from test_episode_10_score import extract
        import re
        manuscript = SCRIPT.read_text(encoding="utf-8")
        reflection = extract(r"^## Reflection\n\n(.*?)\n\n## Ending", manuscript).split("\n\n")
        ending = extract(r"^## Ending\n\n\*\*.*?\*\*\n\n(.*?)\n\n## Concept note", manuscript)
        assert episodes[9]["number"] == 10 and episodes[9]["title"] == master["title"]
        assert episodes[9]["reflection"] == reflection
        assert episodes[9]["ending"] == ending
        assert hashlib.sha256((ROOT / episodes[9]["audio"]).read_bytes()).hexdigest() == ORIGINAL_MP3_SHA256
    assert json.loads((ROOT / "data/release-ready.json").read_text()) == []
    assert json.loads((ROOT / "data/release-control.json").read_text())["enabled"] is False
    print("PASS: E10 exact original prose and 27 intentional George .78 segments")
    print("PASS: 239s original near-silent MP3 SHA256; independently transcribed 0.9925")
    print("PASS: unpublished master only; rejected batch gate remains disabled")
    return score, master


if __name__ == "__main__":
    verify()
