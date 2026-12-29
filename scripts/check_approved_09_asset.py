#!/usr/bin/env python3
"""Fail-closed immutable check of user-approved E09 and its private George audio.

Unlike the withdrawn ten-episode reserve, this authorizes NO publication. A
future single-episode release must separately enforce day, gap, prior episode,
and official protected-main merge conditions.
"""
import hashlib
import json
from pathlib import Path
from test_approved_09_score import check as check_source

ROOT = Path(__file__).resolve().parents[1]
MP3 = ROOT / "unpublished/episode-09-let-privacy-arrive-gradually.mp3"
MANIFEST = ROOT / "unpublished/episode-09-audio-manifest.json"
SCORE = ROOT / "production/episode-09-performance-score.json"
SCRIPT = ROOT / "drafts/editorial-rebuild-09.md"
APPROVED_SCRIPT_GIT_BLOB = "e1076829e269359948e8b8646f8957db45ac3789"
APPROVED_SCORE_GIT_BLOB = "639def4fba4e38217b0644b0939d9732f6cdece3"
APPROVED_MP3_SHA256 = "5a1cc18bc8bbe6f15573d9be1b7281f18b50738b0efd9359bc7c9066d9d38442"
APPROVED_MP3_BYTES = 3417277

def blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\x00" + raw).hexdigest()

def verify():
    check_source()
    raw_script = SCRIPT.read_bytes()
    raw_score = SCORE.read_bytes()
    assert blob(raw_script) == APPROVED_SCRIPT_GIT_BLOB
    assert blob(raw_score) == APPROVED_SCORE_GIT_BLOB
    score = json.loads(raw_score)
    master = json.loads(MANIFEST.read_text(encoding="utf-8"))
    assert master["number"] == score["episode"] == 9
    assert master["title"] == "Let Privacy Arrive Gradually"
    assert master["publication"] == "NOT AUTHORIZED BY THIS WORKFLOW"
    assert master["original_script_blob_sha"] == APPROVED_SCRIPT_GIT_BLOB
    assert master["pause_score_blob_sha"] == APPROVED_SCORE_GIT_BLOB
    assert master["narrator"] == score["narrator"] == "bm_george"
    assert master["speed"] == score["target_speed"] == 0.78
    assert len(master["segments"]) == len(score["segments"]) == 23
    for actual, planned in zip(master["segments"], score["segments"]):
        assert actual["text"] == planned["text"]
        assert actual["role"] == planned["role"]
        assert actual["editorial_reason"] == planned["reason"]
        assert abs(actual["following_pause_seconds"] - planned["pause_after_seconds"]) < 0.001
    assert len({x["following_pause_seconds"] for x in master["segments"]}) >= 15
    assert master["atmosphere"]["key"] == "awning-rain"
    assert master["atmosphere"]["source_url"] == "https://freesound.org/people/prtsfr/sounds/849799/"
    assert master["atmosphere"]["license"] == "CC0"
    assert master["mix"]["voice_triggered_ducking_db"] == 0
    assert master["mix"]["start_end_fades_only"] is True
    assert -60 < master["mix"]["background_mixed_rms_dbfs"] < -56
    assert master["transcription_check"]["token_similarity"] >= 0.985
    assert 210 <= master["duration_seconds"] <= 218
    assert MP3.stat().st_size == master["size_bytes"] == APPROVED_MP3_BYTES
    actual_sha256 = hashlib.sha256(MP3.read_bytes()).hexdigest()
    assert actual_sha256 == master["audio_sha256"], "MP3 bytes do not match render manifest"
    assert actual_sha256 == APPROVED_MP3_SHA256, "MP3 bytes do not match pinned approved master"
    published = json.loads((ROOT / "data/episodes.json").read_text(encoding="utf-8"))
    assert 7 <= len(published) <= 16
    if len(published) >= 9:
        import re
        source = SCRIPT.read_text()
        body = re.search(r"^## Reflection\n\n(.*?)\n\n## Ending", source, re.M | re.S).group(1)
        paragraphs = body.strip().split("\n\n")
        assert published[8]["title"] == master["title"]
        assert published[8]["reflection"] == paragraphs
        assert published[8]["ending"] == (
            "Notice the journey from the most public to the most private part of a familiar place. "
            "Where can someone pause, join in, or quietly withdraw? "
            "Which of those choices has the arrangement forgotten?"
        )
        actual_audio = ROOT / published[8]["audio"]
        assert hashlib.sha256(actual_audio.read_bytes()).hexdigest() == APPROVED_MP3_SHA256
    assert json.loads((ROOT / "data/release-ready.json").read_text()) == []
    assert json.loads((ROOT / "data/release-control.json").read_text())["enabled"] is False
    print("PASS: E09 exact approved words, 23 scored pauses, George .78, CC0 constant atmosphere, MP3 SHA-256")
    print("PASS: rejected batch release disabled; no Episode 9 publishing authorized")
    return score, master

if __name__ == "__main__":
    verify()
