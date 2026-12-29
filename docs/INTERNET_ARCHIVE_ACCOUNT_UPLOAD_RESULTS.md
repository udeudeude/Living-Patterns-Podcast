# Living Patterns: Internet Archive first authenticated upload test

**Completed:** December 29, 2026, at approximately 17:50 America/New_York.  
**Status: PASS** for one newly uploaded temporary spoken MP3 using the actual connected Archive account and GitHub Actions repository secrets.  
**GitHub Actions:** https://github.com/udeudeude/Living-Patterns-Podcast/actions/runs/52630659658  
**Job:** https://github.com/udeudeude/Living-Patterns-Podcast/actions/runs/52630659658/job/162867903484

## Exact test item

- Details: https://archive.org/details/living-patterns-audio-delivery-test-20261229-2230
- Stable MP3: https://archive.org/download/living-patterns-audio-delivery-test-20261229-2230/living-patterns-temporary-streaming-test.mp3
- Item metadata: `mediatype=audio`, `collection=test_collection`, `noindex=true`.
- File: `living-patterns-temporary-streaming-test.mp3`; original spoken technical statements created using espeak-ng and MP3 encoded with ffmpeg at 128 kilobits/sec. No confidential or unpublished podcast scripts/audio were used.
- File size: **657,074 bytes**.
- Master SHA-256 and fully re-downloaded SHA-256 **identical**: `eb72255e52529f39a286858ae02beb7e0e44420aad51530a8799f9110f157dd3`.
- API accepted upload after **25.04 seconds** from start (including local synthesis and encoding).
- Entire verification complete after **106.84 seconds** from start.
- GitHub workflow conclusion: **success**.

## Measured remote HTTP behavior

| Probe | Expected | Actual result |
|---|---|---|
| HEAD | audio/mpeg and correct Content-Length | **200**; MIME `audio/mpeg`; Content-Length `657074`; Accept-Ranges `bytes` |
| GET bytes=0-1023 | 206 and 1024 exact original bytes | **206**, Content-Range `bytes 0-1023/657074`, 1024 matching bytes |
| GET bytes=328537-329560 | 206 and 1024 exact original bytes | **206**, Content-Range `bytes 328537-329560/657074`, 1024 matching bytes |
| GET bytes=656050-657073 | 206 and 1024 exact original bytes | **206**, Content-Range `bytes 656050-657073/657074`, 1024 matching bytes |
| Full GET and SHA-256 | exact identical MP3 | **PASS**, matching `eb72255e...` |
| Metadata status | test item and unindexed | `noindex` field present, collection `test_collection`, source MP3 present |

The official Archive test collection auto-deletes items after approximately 30 days. This should **not** be used as a permanent feed media URL. The item is retrievable by its direct address even though the Archive search index excludes it. It was intentionally made only to test a secure uploader and podcast-appropriate stream delivery.

## Security, side effects, remaining steps

- Workflow had read-only GitHub repository permissions, with keys passed only as encrypted Actions secrets. No credentials were logged or checked into the repository.
- The temporary GitHub push trigger was **removed and verified** through merged PR #90. The test remains manual-only.
- **Neither feed.xml nor public-feed.xml nor any existing published episode was changed.**
- This is convincing evidence that the authentic uploader and Archive CDN can deliver a byte-seekable MP3; it does **not** prove all future item transfers, platform-wide uptime, availability of a stable and indexed permanent audio item, or actual Apple Podcasts ingestion.
- Next acceptance test before moving permanent podcast hosting: create a separate safe direct-subscription test feed referencing this test MP3 and have the owner verify play, seek, download and offline play in Apple Podcasts on iPhone. Do not submit a test feed to the searchable podcast directories; protect the existing *Living Patterns* subscribed feed throughout.
- Once that succeeds, test one real, approved production MP3 on a permanent Archive audio item with careful metadata, license compliance, dual-feed compatibility and offsite backup. The current working pilot remains on GitHub Pages until the migration is fully tested.
