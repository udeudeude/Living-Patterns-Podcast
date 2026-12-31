#!/usr/bin/env python3
"""Independently audit *entire* deployed MP3s, not just their first 32 bytes.

The podcast RSS verifier checks feed metadata and byte-range response headers.
This second pass ensures each playable enclosure also supports HEAD and seeking
near the end, and cryptographically matches the local approved audio master.
Only GET/HEAD requests are made; no repository, feed or audio is changed.
"""
import hashlib
from pathlib import Path
from urllib.request import Request, urlopen

from verify_live_feed import ALLOWED_MIME, ORIGIN, ROOT

USER_AGENT = "Living-Patterns-Full-Audio-Audit/1.0"
READ_BLOCK = 128 * 1024


def _headers_match(response, expected_mime=True):
    mime = response.headers.get("Content-Type", "").split(";")[0].strip().lower()
    if expected_mime:
        assert mime in ALLOWED_MIME, f"Unexpected served MP3 MIME: {mime!r}"


def _master_sha(path):
    sha = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(READ_BLOCK), b""):
            sha.update(block)
    return sha.hexdigest()


def audit_media(episodes, origin=ORIGIN, opener=urlopen, root=ROOT):
    """Audit every published entry; opener/root may be injected for local tests."""
    root = Path(root).resolve()
    published = [ep for ep in episodes if ep.get("status") == "published"]
    assert len(published) == len(episodes) and published, "Unexpected podcast inventory"
    for episode in published:
        name = episode["audio"]
        assert isinstance(name, str) and name.endswith(".mp3"), "Invalid MP3 filename"
        assert Path(name).name == name, "MP3 must be directly under the repository root"
        approved = root / name
        assert approved.is_file(), f"Approved local master missing: {name}"
        byte_count = approved.stat().st_size
        assert byte_count >= 64, f"Suspiciously small approved MP3: {name}"
        local_digest = _master_sha(approved)
        url = origin + name

        # HEAD must return a correct byte count without transferring the audio.
        head_request = Request(url, headers={
            "User-Agent": USER_AGENT, "Cache-Control": "no-cache",
            "Accept-Encoding": "identity",
        }, method="HEAD")
        with opener(head_request, timeout=30) as response:
            assert response.status == 200, f"HEAD failed: {url}"
            _headers_match(response)
            length = response.headers.get("Content-Length", "")
            assert length.isdecimal() and int(length) == byte_count, (
                f"HEAD size differs from approved MP3: {url}"
            )
            advertised_ranges = response.headers.get("Accept-Ranges", "").lower()
            assert advertised_ranges in ("", "bytes"), f"HEAD disallows seeking: {url}"

        # An interior/end seek must deliver actual approved bytes, not just 206.
        span = min(64, byte_count)
        start = byte_count - span
        end = byte_count - 1
        seek_request = Request(url, headers={
            "User-Agent": USER_AGENT, "Range": f"bytes={start}-{end}",
            "Cache-Control": "no-cache", "Accept-Encoding": "identity",
        })
        with opener(seek_request, timeout=30) as response:
            assert response.status == 206, f"Audio ignored end-seek byte range: {url}"
            _headers_match(response)
            header = response.headers.get("Content-Range", "")
            assert header == f"bytes {start}-{end}/{byte_count}", (
                f"Invalid end-seek Content-Range {header!r}: {url}"
            )
            range_length = response.headers.get("Content-Length", "")
            assert range_length.isdecimal() and int(range_length) == span, (
                f"Incorrect end-seek Content-Length: {url}"
            )
            served_tail = response.read(span + 1)
            assert len(served_tail) == span, f"Incorrect end-seek payload size: {url}"
        with approved.open("rb") as handle:
            handle.seek(start)
            assert served_tail == handle.read(span), f"Deployed end differs from master: {url}"

        # A correct prefix and suffix do not establish byte identity: read the
        # entire deployed file and check a SHA-256 digest against the real master.
        complete_request = Request(url, headers={
            "User-Agent": USER_AGENT, "Cache-Control": "no-cache",
            "Accept-Encoding": "identity",
        })
        with opener(complete_request, timeout=60) as response:
            assert response.status == 200, f"Full MP3 download failed: {url}"
            _headers_match(response)
            served_length = response.headers.get("Content-Length", "")
            assert served_length.isdecimal() and int(served_length) == byte_count, (
                f"Full-download content length differs from approved master: {url}"
            )
            sha = hashlib.sha256()
            received = 0
            while True:
                block = response.read(READ_BLOCK)
                if not block:
                    break
                sha.update(block)
                received += len(block)
                assert received <= byte_count, f"Audio exceeds declared size: {url}"
        assert received == byte_count, f"Truncated full audio download: {url}"
        assert sha.hexdigest() == local_digest, f"Deployed full MP3 SHA differs from master: {url}"
        print(f"VERIFIED HEAD + END 206 + FULL SHA256 E{episode['number']:02d}: {name}",
              flush=True)
    return len(published)


if __name__ == "__main__":
    import json
    episodes = json.loads((ROOT / "data/episodes.json").read_text(encoding="utf-8"))
    import sys
    if "--latest-only" in sys.argv:
        assert len(episodes) > 0 and all(ep.get("status") == "published" for ep in episodes)
        episodes = [episodes[-1]]
    count = audit_media(episodes)
    print(f"PASS: {count} deployed audio files fully verified byte-for-byte", flush=True)
