#!/usr/bin/env python3
"""Upload ONE self-created, temporary, noindex audio test to Internet Archive.

Only the main-only GitHub Actions workflow is authorized to run this with
repository secrets. Never use unapproved podcast masters for transport tests.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import urllib.parse
import urllib.request
import wave

import internetarchive

IDENTIFIER = "living-patterns-audio-delivery-test-20261229-2230"
FILENAME = "living-patterns-temporary-streaming-test.mp3"
TITLE = "Living Patterns - Temporary Audio Delivery Test"
URL = "https://archive.org/download/" + IDENTIFIER + "/" + FILENAME
HERE = Path("archive-upload-test")
HERE.mkdir(exist_ok=True)
OUTPUT = HERE / "archive-test-result.json"


def synthesize():
    """Generate only new, harmless speech. No series script is used."""
    first = HERE / "opening.wav"
    second = HERE / "ending.wav"
    samples = [
        ("This is a temporary audio delivery test for the Living Patterns podcast. "
         "This is not an episode. It contains no unpublished podcast content.", first),
        ("This is the second part of the technical recording. "
         "We are testing whether listeners can seek to a later point in the audio.", second),
    ]
    for phrase, dest in samples:
        subprocess.run(
            ["espeak-ng", "-v", "en-gb", "-s", "140", "-w", str(dest), phrase],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )

    def audio(path):
        with wave.open(str(path), "rb") as w:
            params = w.getparams()
            return params, w.readframes(w.getnframes())

    a, a_bytes = audio(first)
    b, b_bytes = audio(second)
    if (a.nchannels, a.sampwidth, a.framerate) != (b.nchannels, b.sampwidth, b.framerate):
        raise RuntimeError("Incompatible source WAV parameters")
    unit = a.nchannels * a.sampwidth
    first_start = round(a.framerate * 0.8)
    second_start = round(a.framerate * 29.5)
    first_length = len(a_bytes) // unit
    second_length = len(b_bytes) // unit
    if first_start + first_length >= second_start:
        raise RuntimeError("Test narration exceeds assigned recording slot")
    total = max(second_start + second_length + round(2 * a.framerate),
                round(41 * a.framerate))
    wav_path = HERE / "streaming-test.wav"
    with wave.open(str(wav_path), "wb") as w:
        w.setnchannels(a.nchannels)
        w.setsampwidth(a.sampwidth)
        w.setframerate(a.framerate)
        w.writeframes(bytes(first_start * unit))
        w.writeframes(a_bytes)
        w.writeframes(bytes((second_start - first_start - first_length) * unit))
        w.writeframes(b_bytes)
        remaining = total - second_start - second_length
        w.writeframes(bytes(remaining * unit))
    mp3 = HERE / FILENAME
    subprocess.run([
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y",
        "-i", str(wav_path), "-codec:a", "libmp3lame", "-b:a", "128k",
        "-ar", "44100", "-ac", "1", str(mp3)
    ], check=True, stdout=subprocess.DEVNULL)
    if not 350000 <= mp3.stat().st_size <= 1500000:
        raise RuntimeError("Unexpected test audio file size")
    return mp3


def get_metadata():
    req = urllib.request.Request(
        "https://archive.org/metadata/" + IDENTIFIER,
        headers={"User-Agent": "LivingPatternsAudioHostTest/1.0"},
    )
    with urllib.request.urlopen(req, timeout=25) as response:
        return json.load(response)


def inspect_media(local):
    reqhead = urllib.request.Request(URL, method="HEAD")
    with urllib.request.urlopen(reqhead, timeout=25) as resp:
        head = {
            "status": resp.status,
            "mime": resp.headers.get("Content-Type", "").split(";")[0],
            "length": resp.headers.get("Content-Length"),
            "accept_ranges": resp.headers.get("Accept-Ranges"),
        }
    local_size = local.stat().st_size
    if (head["status"] != 200 or head["mime"] != "audio/mpeg"
            or head["length"] != str(local_size)):
        raise RuntimeError("HEAD media validation mismatch")
    ranges = {}
    for label, start in [("start", 0), ("seek", local_size // 2),
                         ("tail", local_size - 1024)]:
        end = start + 1023
        req = urllib.request.Request(
            URL, headers={"Range": f"bytes={start}-{end}",
                          "User-Agent": "LivingPatternsAudioHostTest/1.0"},
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            partial = resp.read(1025)
            details = {
                "status": resp.status,
                "content_range": resp.headers.get("Content-Range"),
                "length": resp.headers.get("Content-Length"),
                "bytes": len(partial),
            }
        if (details["status"] != 206
            or details["content_range"] != f"bytes {start}-{end}/{local_size}"
            or details["length"] != "1024" or len(partial) != 1024):
            raise RuntimeError("MP3 Range verification failed: " + label)
        with local.open("rb") as f:
            f.seek(start)
            if f.read(1024) != partial:
                raise RuntimeError("Archive media bytes differ from source at " + label)
        ranges[label] = details
    with urllib.request.urlopen(
        urllib.request.Request(URL, headers={"User-Agent": "LivingPatternsAudioHostTest/1.0"}),
        timeout=60,
    ) as response:
        downloaded_hash = hashlib.sha256(response.read()).hexdigest()
    local_hash = hashlib.sha256(local.read_bytes()).hexdigest()
    if downloaded_hash != local_hash:
        raise RuntimeError("Uploaded item whole-file SHA256 differs")
    return {"head": head, "ranges": ranges, "sha256": local_hash, "verified": True}


def main():
    credentials = ("IA_ACCESS_KEY_ID", "IA_SECRET_ACCESS_KEY")
    if any(not os.environ.get(x) for x in credentials):
        raise RuntimeError("Required GitHub Actions secrets absent")
    created_at = time.monotonic()
    local = synthesize()
    item = internetarchive.get_item(IDENTIFIER)
    if item.exists:
        if item.metadata.get("title") != TITLE:
            raise RuntimeError("Identifier belongs to a different item")
        print("Existing exact test item found; will not reupload.", flush=True)
    else:
        metadata = {
            "title": TITLE,
            "mediatype": "audio",
            "collection": "test_collection",
            "creator": "Living Patterns technical audio test",
            "description": (
                "Temporary, original synthetic spoken audio recorded solely "
                "to verify podcast media delivery and seeking. Not a podcast "
                "episode, not a recording of any Living Patterns essay. "
                "Created for a one-time hosting compatibility test; "
                "test_collection removes items after approximately 30 days."
            ),
            "date": "2026-12-29",
            "language": "eng",
            "subject": "technical test;podcast delivery;audio seeking",
            "noindex": "true",
            "licenseurl": "https://creativecommons.org/publicdomain/zero/1.0/",
        }
        responses = item.upload(
            {FILENAME: str(local)},
            metadata=metadata,
            access_key=os.environ["IA_ACCESS_KEY_ID"],
            secret_key=os.environ["IA_SECRET_ACCESS_KEY"],
            queue_derive=True,
            verify=True,
            retries=2,
            verbose=False,
        )
        statuses = [r.status_code for r in responses]
        if not statuses or not all(x in (200, 201) for x in statuses):
            raise RuntimeError("Upload response codes were not successful")
        print("Temporary Archive test item accepted.", flush=True)
    upload_elapsed = round(time.monotonic() - created_at, 2)
    results = {
        "identifier": IDENTIFIER,
        "details_url": "https://archive.org/details/" + IDENTIFIER,
        "media_url": URL,
        "source_size": local.stat().st_size,
        "source_sha256": hashlib.sha256(local.read_bytes()).hexdigest(),
        "upload_elapsed_seconds": upload_elapsed,
        "test_collection_expected_auto_removal_days": 30,
        "feed_changes": False,
    }
    OUTPUT.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    for attempt in range(18):
        try:
            remote = get_metadata()
            md = remote.get("metadata", {})
            c = md.get("collection", [])
            if not isinstance(c, list):
                c = [c]
            results["metadata"] = {
                "title": md.get("title"),
                "mediatype": md.get("mediatype"),
                "test_collection": "test_collection" in c,
                "noindex_present": "noindex" in md,
                "file_present": any(f.get("name") == FILENAME for f in remote.get("files", [])),
            }
            if not all([results["metadata"]["test_collection"],
                        results["metadata"]["noindex_present"],
                        results["metadata"]["file_present"]]):
                raise RuntimeError("Required noindex/test collection/audio metadata not present")
            results["media"] = inspect_media(local)
            results["ready_seconds_after_start"] = round(time.monotonic() - created_at, 2)
            results["result"] = "PASS"
            OUTPUT.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
            print("IA_TEMPORARY_AUDIO_TEST_RESULT=" + json.dumps(results, sort_keys=True), flush=True)
            return
        except Exception as exc:
            if attempt == 17:
                results["result"] = "UPLOAD_ACCEPTED_BUT_MEDIA_VERIFICATION_PENDING_OR_FAILED"
                results["last_error"] = str(exc)[:240]
                OUTPUT.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
                print("IA_TEMPORARY_AUDIO_TEST_RESULT=" + json.dumps(results, sort_keys=True), flush=True)
                raise RuntimeError("Audio uploaded but required public stream checks remain unverified") from None
            time.sleep(8)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("IA_TEST_ERROR=" + str(exc)[:240], flush=True)
        raise SystemExit(1)
