#!/usr/bin/env python3
"""Read-only, independent audit of the disposable Archive-to-Apple test RSS.

Run from a networked host (for example GitHub Actions). Never uploads, changes
the real podcast, logs account secrets, or submits a podcast to a directory.
The Archive item is temporary and is deliberately NOT a permanent dependency.
"""
import hashlib
import re
import time
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET

FEED = "https://udeudeude.github.io/Living-Patterns-Podcast/auditions/archive-delivery-test/feed.xml"
MEDIA = ("https://archive.org/download/living-patterns-audio-delivery-test-20261229-2230/"
         "living-patterns-temporary-streaming-test.mp3")
ITUNES = "{http://www.itunes.com/dtds/podcast-1.0.dtd}"
ATOM = "{http://www.w3.org/2005/Atom}"
EXPECTED_SIZE = 657074
EXPECTED_SHA256 = "eb72255e52529f39a286858ae02beb7e0e44420aad51530a8799f9110f157dd3"
EXPECTED_GUID = "living-patterns-archive-test-20261229-2230"
USER_AGENT = "LivingPatterns-Archive-Podcast-App-Delivery-Audit/1.0"
RANGES = ((0, 1023), (328537, 329560), (656050, 657073))


def _request(url, method="GET", byte_range=None):
    headers = {"User-Agent": USER_AGENT, "Cache-Control": "no-cache",
               "Accept-Encoding": "identity"}
    if byte_range is not None:
        first, last = byte_range
        headers["Range"] = f"bytes={first}-{last}"
    return Request(url, headers=headers, method=method)


def _content_type(response):
    return response.headers.get("Content-Type", "").split(";")[0].strip().lower()


def verify_once(opener=urlopen):
    """Verify the deployed RSS and the *actual* downloadable Archive enclosure."""
    with opener(_request(FEED), timeout=30) as response:
        assert response.status == 200, "Test RSS is not deployed with HTTP 200"
        assert _content_type(response) in (
            "application/rss+xml", "application/xml", "text/xml", "text/plain"
        ), "Unexpected deployed RSS content type"
        payload = response.read(128 * 1024 + 1)
    assert len(payload) <= 128 * 1024, "Unexpectedly large test feed"
    rss = ET.fromstring(payload)
    assert rss.tag == "rss" and rss.get("version") == "2.0", "Not RSS 2.0"
    channel = rss.find("channel")
    assert channel is not None, "Missing podcast channel"
    assert channel.findtext("title") == "Living Patterns Archive Audio Test (Temporary)"
    assert channel.findtext(ITUNES + "block", "").strip().lower() == "yes", (
        "Test podcast must be barred from directories"
    )
    self_links = [node.get("href") for node in channel.findall(ATOM + "link")
                  if node.get("rel") == "self"]
    assert self_links == [FEED], "Test feed self URL mismatch"
    items = channel.findall("item")
    assert len(items) == 1, "Test feed must contain exactly one disposable item"
    item = items[0]
    assert item.findtext("guid") == EXPECTED_GUID, "Test item GUID changed"
    enclosure = item.find("enclosure")
    assert enclosure is not None, "Test episode lacks enclosure"
    assert enclosure.get("url") == MEDIA, "Test RSS points at unexpected audio"
    assert enclosure.get("type") == "audio/mpeg", "Test RSS has wrong audio MIME"
    assert enclosure.get("length") == str(EXPECTED_SIZE), "RSS byte length changed"

    with opener(_request(MEDIA, method="HEAD"), timeout=40) as response:
        assert response.status == 200, "Archive MP3 HEAD is not HTTP 200"
        assert _content_type(response) == "audio/mpeg", "Archive media MIME changed"
        assert response.headers.get("Content-Length") == str(EXPECTED_SIZE), (
            "Archive MP3 HEAD byte length differs from RSS"
        )
        assert response.headers.get("Accept-Ranges", "").strip().lower() == "bytes", (
            "Archive server does not advertise byte-seek capability"
        )

    with opener(_request(MEDIA), timeout=90) as response:
        assert response.status == 200, "Complete Archive MP3 GET is not HTTP 200"
        assert _content_type(response) == "audio/mpeg", "Archive MP3 GET MIME changed"
        assert response.headers.get("Content-Length") == str(EXPECTED_SIZE), (
            "Complete MP3 length header differs"
        )
        sha = hashlib.sha256()
        received = bytearray()
        while True:
            chunk = response.read(128 * 1024)
            if not chunk:
                break
            received.extend(chunk)
            sha.update(chunk)
            assert len(received) <= EXPECTED_SIZE, "Archive served too many bytes"
    assert len(received) == EXPECTED_SIZE, "Complete Archive MP3 is truncated"
    assert sha.hexdigest() == EXPECTED_SHA256, "Archive audio differs from original test"

    for first, last in RANGES:
        length = last - first + 1
        with opener(_request(MEDIA, byte_range=(first, last)), timeout=40) as response:
            assert response.status == 206, f"Seeking ignored for bytes {first}-{last}"
            assert _content_type(response) == "audio/mpeg", "Range media MIME changed"
            assert response.headers.get("Content-Range") == (
                f"bytes {first}-{last}/{EXPECTED_SIZE}"
            ), "Content-Range is missing, malformed or incorrect"
            assert response.headers.get("Content-Length") == str(length), (
                "Range response has incorrect byte length"
            )
            sample = response.read(length + 1)
        assert len(sample) == length, "Range payload has unexpected length"
        assert sample == received[first:last + 1], "Range bytes differ from full MP3"
    print("PASS: deployed isolated RSS is unlisted with one correct Archive enclosure.")
    print("PASS: actual Archive HEAD 200, three HTTP 206 seeks and complete MP3 SHA-256.")
    return True


def main():
    # Pages/Archive eventual propagation is normal; never relax exact assertions.
    for attempt in range(1, 7):
        try:
            verify_once()
            return
        except Exception as exc:
            if attempt == 6:
                raise
            print(f"Deployed test not ready (attempt {attempt}): {exc!r}", flush=True)
            time.sleep(15)


if __name__ == "__main__":
    main()
