#!/usr/bin/env python3
"""Offline regression tests for live podcast publication verification."""
import io
import unittest
from xml.etree import ElementTree as ET

from verify_live_feed import verify_once, ORIGIN


EPISODES = [
    {"number": 1, "status": "published", "audio": "one.mp3"},
    {"number": 2, "status": "published", "audio": "two.mp3"},
]


class FakeResponse(io.BytesIO):
    def __init__(self, data, status, headers=None):
        super().__init__(data)
        self.status = status
        self.headers = headers or {}


def fake_opener(audio_status=206, content_range="bytes 0-31/1234", sample_size=32,
                feed_urls=None, audio_mime="audio/mpeg"):
    urls = feed_urls or [ORIGIN + e["audio"] for e in EPISODES]
    root = ET.Element("rss")
    channel = ET.SubElement(root, "channel")
    for url in urls:
        item = ET.SubElement(channel, "item")
        ET.SubElement(item, "enclosure", {"url": url, "type": "audio/mpeg"})
    feed = ET.tostring(root)

    def open_request(request, timeout):
        if request.full_url == ORIGIN + "feed.xml":
            return FakeResponse(feed, 200)
        assert request.get_header("Range") == "bytes=0-31", "Must request 32-byte range"
        assert request.full_url in urls, "Unexpected audio URL"
        return FakeResponse(
            b"x" * sample_size, audio_status,
            {"Content-Range": content_range, "Content-Type": audio_mime},
        )
    return open_request


class LiveFeedVerificationTests(unittest.TestCase):
    def test_genuine_byte_ranges_pass(self):
        self.assertEqual(verify_once(EPISODES, opener=fake_opener()), 2)

    def test_server_ignoring_range_is_rejected(self):
        with self.assertRaisesRegex(AssertionError, "ignored byte range"):
            verify_once(EPISODES, opener=fake_opener(audio_status=200))

    def test_invalid_content_range_is_rejected(self):
        with self.assertRaisesRegex(AssertionError, "Invalid Content-Range"):
            verify_once(EPISODES, opener=fake_opener(content_range="bytes 1-32/1234"))

    def test_short_audio_range_is_rejected(self):
        with self.assertRaisesRegex(AssertionError, "Incorrect audio byte-range"):
            verify_once(EPISODES, opener=fake_opener(sample_size=16))

    def test_wrong_audio_type_is_rejected(self):
        with self.assertRaisesRegex(AssertionError, "Unexpected audio MIME"):
            verify_once(EPISODES, opener=fake_opener(audio_mime="text/html"))

    def test_stale_feed_is_rejected(self):
        with self.assertRaisesRegex(AssertionError, "Deployed feed has"):
            verify_once(EPISODES, opener=fake_opener(feed_urls=[ORIGIN + "one.mp3"]))

    def test_changed_original_audio_is_rejected(self):
        with self.assertRaisesRegex(AssertionError, "does not match"):
            verify_once(EPISODES, opener=fake_opener(
                feed_urls=[ORIGIN + "one.mp3", ORIGIN + "wrong.mp3"]))


if __name__ == "__main__":
    unittest.main()
