#!/usr/bin/env python3
"""Fail closed if the six original published episodes or their audio are changed.

The lock records the original metadata as a Git blob hash and each approved
MP3 as its Git blob hash. It deliberately excludes episodes 7-16, which are
added one at a time. This is an independent immutable baseline: comparing a
candidate against itself does not protect episode four (or any other original).
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL_METADATA_BLOB = "361118a37534701a0ceb174b2514dbd9ceac82de"
ORIGINAL_AUDIO = {
    1: ("2026-08-18-begin-with-the-place-that-already-works-spacious-v4.mp3",
        "523d1f5401a0eaf91c6eb201548ecfb7ba6694ea"),
    2: ("2026-08-19-make-room-for-the-middle-spacious-v4.mp3",
        "e17696f5d7a553d6f4fdde23d428871e21fd912a"),
    3: ("2026-08-21-give-the-pause-a-shape-spacious-v4.mp3",
        "e377f22f9f538e85c64112190694dc51fec72e39"),
    4: ("2026-08-22-let-the-repair-remain-legible-spacious-v4.mp3",
        "14ee52a207bd875481fb8739416d9e703950b2d2"),
    5: ("2026-09-09-let-the-boundary-become-inhabited-spacious-v4.mp3",
        "4b3b417d99d56d3df3a4a7016b4a099d3a7c74c9"),
    6: ("2026-09-10-allow-the-useful-irregularity-spacious-v4.mp3",
        "9c1e2e53e65cb2ae6c5e5da670181b0fc360c179"),
}


def git_blob_hash_bytes(data):
    digest = hashlib.sha1()
    digest.update(f"blob {len(data)}\\0".encode("ascii").replace(b"\\0", b"\\x00"))
    digest.update(data)
    return digest.hexdigest()


def git_blob_hash_file(path):
    size = path.stat().st_size
    digest = hashlib.sha1()
    digest.update(f"blob {size}\\0".encode("ascii").replace(b"\\0", b"\\x00"))
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def check():
    episodes = json.loads((ROOT / "data/episodes.json").read_text(encoding="utf-8"))
    assert len(episodes) >= 6, "Missing original published episodes"
    first_six = episodes[:6]
    assert [item["number"] for item in first_six] == list(range(1, 7)), (
        "Original published episodes are missing or reordered"
    )
    assert all(item["status"] == "published" for item in first_six), (
        "Original published episode status changed"
    )

    # This matches the original six-entry data/episodes.json exactly before
    # the trial; later releases are excluded from the fingerprint.
    canonical = (json.dumps(first_six, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    assert git_blob_hash_bytes(canonical) == ORIGINAL_METADATA_BLOB, (
        "Original six canonical records changed; restore the approved baseline"
    )
    for item in first_six:
        number = item["number"]
        approved_filename, approved_blob = ORIGINAL_AUDIO[number]
        assert item["audio"] == approved_filename, (
            f"Episode {number}: original published audio filename changed"
        )
        audio = ROOT / approved_filename
        assert audio.is_file(), f"Episode {number}: approved master missing"
        assert git_blob_hash_file(audio) == approved_blob, (
            f"Episode {number}: original published MP3 was modified"
        )
        print(f"PASS: original episode {number} metadata and audio are locked")
    print("PASS: original six preserved byte-for-byte, including episode four")


if __name__ == "__main__":
    check()
