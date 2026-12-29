#!/usr/bin/env python3
"""Failure-injection tests: isolated test feed, correct byte seeking and full hash."""
import hashlib
import io
import unittest

import verify_archive_delivery_test_feed as audit


class FakeResponse(io.BytesIO):
    def __init__(self, body=b"", status=200, headers=None):
        super().__init__(body)
        self.status = status
        self.headers = headers or {}


class FakeNetwork:
    def __init__(self, audio, xml):
        self.audio = audio
        self.xml = xml
        self.ignore_range = False
        self.corrupt_range = False
        self.bad_head = False

    def __call__(self, request, timeout=None):
        url = request.full_url
        if url == audit.FEED:
            return FakeResponse(self.xml.encode(), headers={
                "Content-Type": "application/rss+xml; charset=UTF-8"
            })
        if url != audit.MEDIA:
            raise AssertionError(f"Unexpected external URL: {url}")
        headers = {"Content-Type": "audio/mpeg", "Content-Length": str(len(self.audio)),
                   "Accept-Ranges": "bytes"}
        if request.get_method() == "HEAD":
            if self.bad_head:
                headers["Content-Length"] = "1"
            return FakeResponse(status=200, headers=headers)
        wanted_range = request.headers.get("Range")
        if wanted_range is not None:
            first, last = map(int, wanted_range[6:].split("-"))
            data = self.audio[first:last + 1]
            if self.corrupt_range:
                data = bytes([data[0] ^ 1]) + data[1:]
            headers["Content-Range"] = f"bytes {first}-{last}/{len(self.audio)}"
            headers["Content-Length"] = str(len(data))
            return FakeResponse(data, status=200 if self.ignore_range else 206,
                                headers=headers)
        return FakeResponse(self.audio, headers=headers)


class ArchiveFeedTests(unittest.TestCase):
    def setUp(self):
        self.audio = b"ID3" + bytes((i * 43) % 256 for i in range(1533))
        self.saved = {name: getattr(audit, name) for name in
                      ("EXPECTED_SIZE", "EXPECTED_SHA256", "RANGES")}
        audit.EXPECTED_SIZE = len(self.audio)
        audit.EXPECTED_SHA256 = hashlib.sha256(self.audio).hexdigest()
        audit.RANGES = ((0, 31), (700, 731), (1500, 1535))
        self.xml = f"""<?xml version="1.0"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"
 xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd">
<channel>
<title>Living Patterns Archive Audio Test (Temporary)</title>
<itunes:block>Yes</itunes:block>
<atom:link href="{audit.FEED}" rel="self" type="application/rss+xml"/>
<item><guid isPermaLink="false">{audit.EXPECTED_GUID}</guid>
<enclosure url="{audit.MEDIA}" length="{len(self.audio)}" type="audio/mpeg"/>
</item></channel></rss>"""
        self.network = FakeNetwork(self.audio, self.xml)

    def tearDown(self):
        for key, value in self.saved.items():
            setattr(audit, key, value)

    def test_valid_realistic_feed_and_every_byte(self):
        self.assertTrue(audit.verify_once(self.network))

    def test_directory_block_must_be_present(self):
        self.network.xml = self.xml.replace("<itunes:block>Yes</itunes:block>", "")
        with self.assertRaisesRegex(AssertionError, "barred from directories"):
            audit.verify_once(self.network)

    def test_feed_cannot_point_to_different_media(self):
        self.network.xml = self.xml.replace(audit.MEDIA, "https://example.org/other.mp3")
        with self.assertRaisesRegex(AssertionError, "unexpected audio"):
            audit.verify_once(self.network)

    def test_head_length_cannot_differ(self):
        self.network.bad_head = True
        with self.assertRaisesRegex(AssertionError, "HEAD byte length"):
            audit.verify_once(self.network)

    def test_complete_download_cannot_change(self):
        self.network.audio = b"ID3" + bytes((i * 47) % 256 for i in range(1533))
        with self.assertRaisesRegex(AssertionError, "differs from original test"):
            audit.verify_once(self.network)

    def test_range_must_return_206(self):
        self.network.ignore_range = True
        with self.assertRaisesRegex(AssertionError, "Seeking ignored"):
            audit.verify_once(self.network)

    def test_range_bytes_must_match_full_download(self):
        self.network.corrupt_range = True
        with self.assertRaisesRegex(AssertionError, "Range bytes differ"):
            audit.verify_once(self.network)

    def test_only_one_item_allowed(self):
        self.network.xml = self.xml.replace("</channel>", "<item><title>Unwanted</title></item></channel>")
        with self.assertRaisesRegex(AssertionError, "exactly one disposable item"):
            audit.verify_once(self.network)


if __name__ == "__main__":
    unittest.main()
