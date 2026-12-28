#!/usr/bin/env python3
"""Independently verify deployed podcast feed and byte-range audio playback.

A successful response to a Range request is not sufficient: some servers ignore
the header and return HTTP 200. For podcast seeking, demand HTTP 206 and a
matching Content-Range for every published episode.
"""
import json
import re
import time
from pathlib import Path
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = "https://udeudeude.github.io/Living-Patterns-Podcast/"
RANGE = "bytes=0-31"
ALLOWED_MIME = {"audio/mpeg", "audio/mp3", "application/octet-stream"}


def verify_once(episodes, origin=ORIGIN, opener=urlopen):
    """Perform one live check; opener injection permits offline regression tests."""
    published = [e for e in episodes if e.get("status") == "published"]
    assert published, "No published episodes"
    assert len(published) == len(episodes), "Unexpected unpublished canonical entry"
    assert all(1 <= e["number"] <= 16 for e in published), "Episode outside approved bounds"
    expected = [origin + e["audio"] for e in published]
    assert len(set(expected)) == len(expected), "Duplicate published audio URL"

    feed_request = Request(
        origin + "feed.xml",
        headers={"Cache-Control": "no-cache", "User-Agent": "Living-Patterns-Feed-Validator/3.0"},
    )
    with opener(feed_request, timeout=20) as response:
        assert response.status == 200, "Feed not served with HTTP 200"
        rss = ET.fromstring(response.read())

    items = rss.findall("./channel/item")
    urls = []
    for item in items:
        enclosure = item.find("enclosure")
        assert enclosure is not None, "Podcast item lacks audio enclosure"
        assert enclosure.get("type") == "audio/mpeg", "Unexpected enclosure MIME type"
        urls.append(enclosure.get("url"))
    assert len(items) == len(expected), f"Deployed feed has {len(items)}, expected {len(expected)}"
    assert len(set(urls)) == len(urls), "Duplicate audio enclosure in deployed feed"
    assert set(urls) == set(expected), "Deployed feed does not match canonical published files"

    for url in sorted(urls):
        request = Request(url, headers={"Range": RANGE, "Cache-Control": "no-cache"})
        with opener(request, timeout=20) as response:
            assert response.status == 206, f"Audio server ignored byte range: {url}"
            content_range = response.headers.get("Content-Range", "")
            match = re.fullmatch(r"bytes 0-31/([1-9][0-9]*)", content_range)
            assert match and int(match.group(1)) >= 32, (
                f"Invalid Content-Range {content_range!r}: {url}"
            )
            mime = response.headers.get("Content-Type", "").split(";")[0].lower().strip()
            assert mime in ALLOWED_MIME, f"Unexpected audio MIME type {mime!r}: {url}"
            sample = response.read(33)
            assert len(sample) == 32, f"Incorrect audio byte-range length {len(sample)}: {url}"
        print("VERIFIED RANGE 0-31", url, flush=True)
    return len(items)


def main():
    episodes = json.loads((ROOT / "data/episodes.json").read_text(encoding="utf-8"))
    for attempt in range(1, 17):
        try:
            count = verify_once(episodes)
            print(f"PASS: public podcast feed has {count} published, byte-range-playable episodes.", flush=True)
            return
        except Exception as exc:
            if attempt == 16:
                raise
            print(f"Site not yet updated (attempt {attempt}): {exc!r}", flush=True)
            time.sleep(30)


if __name__ == "__main__":
    main()
