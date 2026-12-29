#!/usr/bin/env python3
"""Offline failure-injection tests for HEAD, 206 end seeking, and full MP3 SHA."""
import io
import tempfile
import unittest
from pathlib import Path

from audit_live_media import audit_media
from verify_live_feed import ORIGIN

EPISODES = [{"number": 7, "status": "published", "audio": "sample.mp3"}]
APPROVED = (b"I" * 512) + (b"M" * 1024) + (b"T" * 512)


class FakeResponse(io.BytesIO):
    def __init__(self, body, status, headers):
        super().__init__(body)
        self.status = status
        self.headers = headers


def fake_opener(master=APPROVED, *, head_status=200, head_length=None, head_mime="audio/mpeg",
                head_ranges="bytes", range_status=206, range_header=None, range_bytes=None,
                full_bytes=None, full_status=200, full_length=None):
    def open_request(request, timeout):
        if request.get_method() == "HEAD":
            return FakeResponse(b"", head_status, {
                "Content-Length": str(len(master) if head_length is None else head_length),
                "Content-Type": head_mime,
                "Accept-Ranges": head_ranges,
            })
        seek = request.get_header("Range")
        if seek:
            start = len(master) - 64
            assert seek == f"bytes={start}-{len(master)-1}", "End-seek request missing"
            return FakeResponse(
                master[-64:] if range_bytes is None else range_bytes, range_status, {
                    "Content-Type": "audio/mpeg",
                    "Content-Range": (f"bytes {start}-{len(master)-1}/{len(master)}"
                                      if range_header is None else range_header),
                    "Content-Length": "64",
                })
        body = master if full_bytes is None else full_bytes
        return FakeResponse(body, full_status, {
            "Content-Type": "audio/mpeg",
            "Content-Length": str(len(master) if full_length is None else full_length),
        })
    return open_request


class AuditLiveMediaTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "sample.mp3").write_bytes(APPROVED)

    def tearDown(self):
        self.temp.cleanup()

    def audit(self, opener=None, episodes=EPISODES):
        return audit_media(episodes, origin=ORIGIN, opener=opener or fake_opener(),
                           root=self.root)

    def test_entire_mp3_matches_and_is_seekable(self):
        self.assertEqual(self.audit(), 1)

    def test_head_status_failure(self):
        with self.assertRaisesRegex(AssertionError, "HEAD failed"):
            self.audit(fake_opener(head_status=404))

    def test_head_length_failure(self):
        with self.assertRaisesRegex(AssertionError, "HEAD size differs"):
            self.audit(fake_opener(head_length=1000))

    def test_bad_mime(self):
        with self.assertRaisesRegex(AssertionError, "MIME"):
            self.audit(fake_opener(head_mime="text/html"))

    def test_head_disallows_ranges(self):
        with self.assertRaisesRegex(AssertionError, "HEAD disallows seeking"):
            self.audit(fake_opener(head_ranges="none"))

    def test_server_ignores_seek(self):
        with self.assertRaisesRegex(AssertionError, "ignored end-seek"):
            self.audit(fake_opener(range_status=200))

    def test_wrong_content_range(self):
        with self.assertRaisesRegex(AssertionError, "Invalid end-seek Content-Range"):
            self.audit(fake_opener(range_header="bytes 0-63/2048"))

    def test_wrong_tail_bytes(self):
        with self.assertRaisesRegex(AssertionError, "Deployed end differs"):
            self.audit(fake_opener(range_bytes=b"Z" * 64))

    def test_changed_interior_with_matching_head_tail(self):
        corrupted = APPROVED[:800] + b"Z" + APPROVED[801:]
        self.assertEqual(corrupted[:64], APPROVED[:64])
        self.assertEqual(corrupted[-64:], APPROVED[-64:])
        with self.assertRaisesRegex(AssertionError, "full MP3 SHA differs"):
            self.audit(fake_opener(full_bytes=corrupted))

    def test_truncated_complete_download(self):
        with self.assertRaisesRegex(AssertionError, "Truncated full audio"):
            self.audit(fake_opener(full_bytes=APPROVED[:-1]))

    def test_full_download_wrong_status(self):
        with self.assertRaisesRegex(AssertionError, "Full MP3 download failed"):
            self.audit(fake_opener(full_status=206))

    def test_missing_approved_master(self):
        (self.root / "sample.mp3").unlink()
        with self.assertRaisesRegex(AssertionError, "Approved local master missing"):
            self.audit()

    def test_path_traversal_rejected(self):
        with self.assertRaisesRegex(AssertionError, "directly under"):
            self.audit(episodes=[{"number": 7, "status": "published",
                                  "audio": "../sample.mp3"}])


if __name__ == "__main__":
    unittest.main()
