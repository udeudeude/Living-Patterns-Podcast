#!/usr/bin/env python3
"""Offline regression tests for live podcast publication verification."""
import io
import unittest
from datetime import datetime, timezone
from email.utils import format_datetime
from xml.etree import ElementTree as ET

from verify_live_feed import verify_once, ORIGIN, ITUNES_NS


EPISODES = [
    {"number": 1, "status": "published", "audio": "one.mp3", "title": "One",
     "description": "First reflection", "guid": "living-patterns-one",
     "published_at": "2026-09-01T12:00:00.341812Z"},
    {"number": 2, "status": "published", "audio": "two.mp3", "title": "Two",
     "description": "Second reflection", "guid": "living-patterns-two",
     "published_at": "2026-09-02T12:00:00Z"},
]


# Synthetic on-disk master prefixes, independent of the fake HTTP server.
APPROVED_PREFIXES = {"one.mp3": b"x" * 32, "two.mp3": b"x" * 32}


class FakeResponse(io.BytesIO):
    def __init__(self, data, status, headers=None):
        super().__init__(data)
        self.status = status
        self.headers = headers or {}


def fake_opener(audio_status=206, content_range="bytes 0-31/1234", sample_size=32,
                feed_urls=None, audio_mime="audio/mpeg", title_override=None,
                guid_override=None, number_override=None, date_override=None,
                description_override=None, enclosure_length="1234", sample_byte=b"x"):
    urls = feed_urls or [ORIGIN + e["audio"] for e in EPISODES]
    root = ET.Element("rss")
    channel = ET.SubElement(root, "channel")
    for index, url in enumerate(urls):
        episode = EPISODES[min(index, len(EPISODES) - 1)]
        item = ET.SubElement(channel, "item")
        ET.SubElement(item, "title").text = (
            title_override if index == 0 and title_override is not None else episode["title"]
        )
        ET.SubElement(item, "description").text = (
            description_override if index == 0 and description_override is not None
            else episode["description"]
        )
        ET.SubElement(item, "guid").text = (
            guid_override if index == 0 and guid_override is not None else episode["guid"]
        )
        ET.SubElement(item, f"{{{ITUNES_NS}}}episode").text = str(
            number_override if index == 0 and number_override is not None else episode["number"]
        )
        ET.SubElement(item, "pubDate").text = (
            date_override if index == 0 and date_override is not None
            else format_datetime(
                datetime.fromisoformat(episode["published_at"].replace("Z", "+00:00")),
                usegmt=True,
            )
        )
        ET.SubElement(item, "enclosure", {
            "url": url, "type": "audio/mpeg", "length": enclosure_length
        })
    feed = ET.tostring(root)

    def open_request(request, timeout):
        if request.full_url == ORIGIN + "feed.xml":
            return FakeResponse(feed, 200)
        assert request.get_header("Range") == "bytes=0-31", "Must request 32-byte range"
        assert request.full_url in urls, "Unexpected audio URL"
        return FakeResponse(
            sample_byte * sample_size, audio_status,
            {"Content-Range": content_range, "Content-Type": audio_mime},
        )
    return open_request


class LiveFeedVerificationTests(unittest.TestCase):
    def test_genuine_byte_ranges_pass(self):
        self.assertEqual(verify_once(EPISODES, local_prefixes=APPROVED_PREFIXES, opener=fake_opener()), 2)

    def test_server_ignoring_range_is_rejected(self):
        with self.assertRaisesRegex(AssertionError, "ignored byte range"):
            verify_once(EPISODES, local_prefixes=APPROVED_PREFIXES, opener=fake_opener(audio_status=200))

    def test_invalid_content_range_is_rejected(self):
        with self.assertRaisesRegex(AssertionError, "Invalid Content-Range"):
            verify_once(EPISODES, local_prefixes=APPROVED_PREFIXES, opener=fake_opener(content_range="bytes 1-32/1234"))

    def test_short_audio_range_is_rejected(self):
        with self.assertRaisesRegex(AssertionError, "Incorrect audio byte-range"):
            verify_once(EPISODES, local_prefixes=APPROVED_PREFIXES, opener=fake_opener(sample_size=16))

    def test_wrong_audio_type_is_rejected(self):
        with self.assertRaisesRegex(AssertionError, "Unexpected audio MIME"):
            verify_once(EPISODES, local_prefixes=APPROVED_PREFIXES, opener=fake_opener(audio_mime="text/html"))

    def test_stale_feed_is_rejected(self):
        with self.assertRaisesRegex(AssertionError, "Deployed feed has"):
            verify_once(EPISODES, local_prefixes=APPROVED_PREFIXES, opener=fake_opener(feed_urls=[ORIGIN + "one.mp3"]))

    def test_published_title_swap_is_rejected(self):
        with self.assertRaisesRegex(AssertionError, "title changed"):
            verify_once(EPISODES, local_prefixes=APPROVED_PREFIXES, opener=fake_opener(title_override="Replaced"))

    def test_published_guid_swap_is_rejected(self):
        with self.assertRaisesRegex(AssertionError, "GUID changed"):
            verify_once(EPISODES, local_prefixes=APPROVED_PREFIXES, opener=fake_opener(guid_override="recycled-guid"))

    def test_published_number_swap_is_rejected(self):
        with self.assertRaisesRegex(AssertionError, "episode number changed"):
            verify_once(EPISODES, local_prefixes=APPROVED_PREFIXES, opener=fake_opener(number_override=7))

    def test_published_description_swap_is_rejected(self):
        with self.assertRaisesRegex(AssertionError, "description changed"):
            verify_once(EPISODES, local_prefixes=APPROVED_PREFIXES, opener=fake_opener(description_override="Other episode"))

    def test_published_date_swap_is_rejected(self):
        with self.assertRaisesRegex(AssertionError, "date changed"):
            verify_once(EPISODES, local_prefixes=APPROVED_PREFIXES, opener=fake_opener(
                date_override="Thu, 01 Oct 2026 12:00:00 GMT"))

    def test_same_length_but_wrong_audio_bytes_is_rejected(self):
        # Metadata, range handling and file size all agree, but the payload is
        # not the approved master. The old verifier incorrectly accepted this.
        with self.assertRaisesRegex(AssertionError, "differs from approved master"):
            verify_once(EPISODES, local_prefixes=APPROVED_PREFIXES,
                        opener=fake_opener(sample_byte=b"z"))

    def test_mismatched_enclosure_length_is_rejected(self):
        with self.assertRaisesRegex(AssertionError, "Enclosure length differs"):
            verify_once(EPISODES, local_prefixes=APPROVED_PREFIXES, opener=fake_opener(enclosure_length="5000"))

    def test_changed_original_audio_is_rejected(self):
        with self.assertRaisesRegex(AssertionError, "does not match"):
            verify_once(EPISODES, local_prefixes=APPROVED_PREFIXES, opener=fake_opener(
                feed_urls=[ORIGIN + "one.mp3", ORIGIN + "wrong.mp3"]))



class InternetArchiveDistinctServerDiagnostic(unittest.TestCase):
    def test_two_distinct_archive_media_servers(self):
        from probe_internet_archive_second_server import main
        self.assertTrue(main(), "Archive MP3 HEAD/206 test did not pass on two distinct servers")


if __name__ == "__main__":
    unittest.main()
