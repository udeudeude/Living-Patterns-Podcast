#!/usr/bin/env python3
"""Mirror only ALREADY PUBLISHED, approved episode 7-16 MP3s to Internet Archive.

This is a shadow test of REAL mastered podcast audio. It NEVER edits RSS, original
MP3 files, episode metadata, or Archive items that already exist. Reruns perform lightweight Archive checksum / seeking checks rather than repeated
whole-media downloads, and never overwrite. Runs only on protected main with Actions secrets.
"""
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
import re
import sys
import time
from urllib.parse import quote
from urllib.request import Request, urlopen

import internetarchive

ROOT = Path(__file__).resolve().parents[1]
MASTER = ROOT / "data/episodes.json"
OUTPUT = ROOT / "archive-shadow-results.json"
USER_AGENT = "LivingPatterns-CarefullyReviewedAudioMirror/1.0"
CURRENT_FORMAT = "living-patterns-podcast-ude-2026-episode-{number:04d}"
PILOT_FIRST, PILOT_LAST = 7, 16
EPISODE_7_APPROVED_SHA = "54cae41f76de891808a792ace7fefd07e779c032d6e799fdd8f1a9f19c4f8643"


def request(url, method="GET", byte_range=None, timeout=35):
    headers = {"User-Agent": USER_AGENT, "Accept-Encoding": "identity"}
    if byte_range is not None:
        headers["Range"] = f"bytes={byte_range[0]}-{byte_range[1]}"
    return urlopen(Request(url, method=method, headers=headers), timeout=timeout)


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for piece in iter(lambda: f.read(1024 * 512), b""):
            h.update(piece)
    return h.hexdigest()


def local_master(ep):
    if ep.get("status") != "published" or not PILOT_FIRST <= ep.get("number", 0) <= PILOT_LAST:
        raise ValueError("Not an approved, published pilot episode")
    published_at = datetime.fromisoformat(ep["published_at"].replace("Z", "+00:00"))
    if published_at > datetime.now(timezone.utc):
        raise ValueError("Episode publication timestamp is in future")
    name = ep["audio"]
    if not isinstance(name, str) or not name.endswith("-spacious-v4.mp3") or Path(name).name != name:
        raise ValueError("Unrecognized master audio filename")
    path = ROOT / name
    if not path.is_file() or not 700000 <= path.stat().st_size <= 25000000:
        raise ValueError("No valid approved master MP3 on protected main")
    digest = sha256(path)
    if ep["number"] == 7 and digest != EPISODE_7_APPROVED_SHA:
        raise ValueError("Episode 7 differs from listener-approved, checked master")
    return path, digest


def remote_check(identifier, name, local, digest, full_download=True):
    """Verify every new upload completely; existing mirrors with Archive's
    stored whole-file checksums and three exact seek probes, avoiding repeated
    transfer and hashing of unchanged remote audio."""
    url = f"https://archive.org/download/{quote(identifier)}/{quote(name)}"
    size = local.stat().st_size
    with request(url, method="HEAD") as response:
        assert response.status == 200, "Archive HEAD not HTTP 200"
        assert response.headers.get("Content-Type", "").split(";")[0] == "audio/mpeg", "Archive MIME"
        assert response.headers.get("Content-Length") == str(size), "Archive length"
        assert response.headers.get("Accept-Ranges", "").lower() == "bytes", "Archive seek support"
    offsets = (0, size // 2, size - 1024)
    for pos in offsets:
        end = pos + 1023
        with request(url, byte_range=(pos, end)) as response:
            assert response.status == 206, "Archive not serving partial audio"
            assert response.headers.get("Content-Range") == f"bytes {pos}-{end}/{size}", "Wrong Content-Range"
            assert response.headers.get("Content-Length") == "1024", "Wrong partial length"
            received = response.read(1025)
        with local.open("rb") as original:
            original.seek(pos)
            assert received == original.read(1024), "Archive range differs from master"
    details = {"url": url, "sha256": digest, "bytes": size, "head": 200,
               "range_statuses": [206, 206, 206]}
    if full_download:
        with request(url, timeout=70) as response:
            assert response.status == 200, "Archive whole-file download failed"
            remote = hashlib.sha256()
            while chunk := response.read(512 * 1024):
                remote.update(chunk)
        assert remote.hexdigest() == digest, "Archive full MP3 hash differs from approved master"
        return {**details, "verification_mode": "new_upload_full_remote_sha256",
                "full_hash_matches": True}
    # The item's server-recorded whole-file checksums are enough to monitor
    # an already existing, previously verified master. This is deliberately
    # not reported as a repeat full HTTP download / SHA-256 verification.
    records = [x for x in get_remote_metadata(identifier).get("files", [])
               if x.get("name") == name]
    assert len(records) == 1, "Archive master missing from file inventory"
    record = records[0]
    assert str(record.get("size")) == str(size), "Archive recorded original size differs"
    proofs = []
    for algorithm in ("sha1", "md5"):
        expected = str(record.get(algorithm, "")).lower().strip()
        if not expected:
            continue
        h = hashlib.new(algorithm)
        with local.open("rb") as original:
            for chunk in iter(lambda: original.read(512 * 1024), b""):
                h.update(chunk)
        assert h.hexdigest() == expected, f"Archive recorded {algorithm} differs from original master"
        proofs.append(algorithm)
    assert proofs, "Archive did not provide a whole-file checksum for lightweight verification"
    return {**details, "verification_mode": "existing_item_archive_checksum_and_exact_206",
            "archive_original_checksums_matched": proofs,
            "full_remote_download_this_run": False}

def metadata_for(ep):
    ambience = ep.get("ambience") or {}
    rights = "Original Living Patterns spoken essay © 2026 Living Patterns."
    if ambience:
        rights += f" Ambience: {ambience.get('label', '')} by {ambience.get('creator', '')}, licensed {ambience.get('license', 'unspecified')}."
        if ambience.get("source_url"):
            rights += f" Source: {ambience['source_url']}."
        if ambience.get("license_url"):
            rights += f" License: {ambience['license_url']}."
    return {
        "title": f"Living Patterns | Episode {ep['number']:02d} | {ep['title']}",
        "description": ep["description"] + "\n\n" + rights +
                       "\n\nThis is the same approved master as the unlisted Living Patterns listening feed.",
        "creator": "Living Patterns",
        "mediatype": "audio",
        "collection": "opensource_audio",
        "date": ep["published_at"][:10],
        "language": "eng",
        "subject": "Christopher Alexander;living patterns;architecture;original spoken essay;podcast",
        "noindex": "true",
        "rights": rights,
    }


def get_remote_metadata(identifier):
    with request("https://archive.org/metadata/" + quote(identifier)) as response:
        return json.load(response)


def process(ep):
    start = time.monotonic()
    local, digest = local_master(ep)
    identifier = CURRENT_FORMAT.format(number=ep["number"])
    name = local.name
    item = internetarchive.get_item(identifier)
    remote_was_present = bool(item.exists)
    if remote_was_present:
        expected_title = metadata_for(ep)["title"]
        if item.metadata.get("title") != expected_title:
            raise ValueError("Archive identifier already in use for another title; will NOT overwrite")
        if "noindex" not in item.metadata:
            raise ValueError("Archive unlisted episode missing noindex; refusing silent reuse")
        files = get_remote_metadata(identifier).get("files", [])
        if not any(f.get("name") == name for f in files):
            remote_state = get_remote_metadata(identifier)
            pending = bool(remote_state.get("pending_tasks"))
            task_status = [str(t.get("status", "")) for t in remote_state.get("tasks", [])][:5]
            raise ValueError(
                f"Archive item exists but approved MP3 absent; no reupload. "
                f"Server processing pending={pending}, task_status={task_status}"
            )
    else:
        if any(not os.environ.get(k) for k in ("IA_ACCESS_KEY_ID", "IA_SECRET_ACCESS_KEY")):
            raise ValueError("Missing required GitHub encrypted Archive credentials")
        response = item.upload(
            {name: str(local)},
            metadata=metadata_for(ep),
            access_key=os.environ["IA_ACCESS_KEY_ID"],
            secret_key=os.environ["IA_SECRET_ACCESS_KEY"],
            queue_derive=False,
            verify=True,
            retries=1,
            verbose=False,
        )
        statuses = [r.status_code for r in response]
        if not statuses or not all(x in (200, 201) for x in statuses):
            raise ValueError(f"Archive did not accept episode upload: {statuses}")
    upload_or_lookup_seconds = round(time.monotonic() - start, 2)
    last_error = None
    for retry in range(12):
        try:
            md = get_remote_metadata(identifier).get("metadata", {})
            collections = md.get("collection", [])
            if isinstance(collections, str):
                collections = [collections]
            if md.get("mediatype") != "audio" or "noindex" not in md or "opensource_audio" not in collections:
                raise ValueError("Archive returned unexpected metadata or missing noindex")
            audio = remote_check(identifier, name, local, digest, full_download=not remote_was_present)
            return {"number": ep["number"], "title": ep["title"], "archive_id": identifier,
                    "existing_item": remote_was_present,
                    "upload_or_lookup_seconds": upload_or_lookup_seconds,
                    "ready_seconds": round(time.monotonic() - start, 2),
                    "status": "PASS", "audio": audio}
        except Exception as err:
            last_error = str(err)[:280]
            if retry < 11:
                time.sleep(10)
    raise RuntimeError(f"Archive verification failed for #{ep['number']:02d}: {last_error}")


def main():
    episodes = json.loads(MASTER.read_text(encoding="utf-8"))
    assert [e["number"] for e in episodes] == list(range(1, len(episodes) + 1)), "Bad published episode inventory"
    assert len(episodes) <= PILOT_LAST, "Do not mirror beyond pilot 16"
    approved = [e for e in episodes if PILOT_FIRST <= e["number"] <= PILOT_LAST and e["status"] == "published"]
    # User authorization is for exactly this pilot's published real masters,
    # never unpublished recording candidates or the already published originals 1–6.
    output = {"schema": 1, "scope": "published pilot episodes 7-16 only",
              "podcast_feed_modified": False, "results": []}
    try:
        for ep in approved:
            try:
                info = process(ep)
                print("ARCHIVE_SHADOW_PASS " + json.dumps(info, sort_keys=True), flush=True)
            except Exception as err:
                info = {"number": ep["number"], "title": ep["title"],
                        "status": "NOT_VERIFIED", "error": str(err)[:300]}
                print("ARCHIVE_SHADOW_PENDING_OR_FAILED " + json.dumps(info, sort_keys=True), flush=True)
            output["results"].append(info)
        output["success"] = all(x.get("status") == "PASS" for x in output["results"])
    finally:
        OUTPUT.write_text(json.dumps(output, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if not output["success"]:
        raise RuntimeError("At least one Archive shadow episode is not yet verified; see ledger. Other episodes were still tested.")
    print(f"ARCHIVE_SHADOW_COMPLETE {len(output['results'])} published masters checked", flush=True)

if __name__ == "__main__":
    main()
