# Internet Archive live-master shadow test during ten-day pilot

**Operational experiment authorized by listener, December 29, 2026:** alongside the ten real unlisted listening episodes (7–16), test how Internet Archive handles the actual final approved MP3s rather than only a disposable synthetic test file.

## Permanent, unlisted real-master mirror

- Code: `scripts/archive_shadow_pilot.py`
- Workflow: `.github/workflows/archive-shadow-pilot.yml`
- Upload only an episode **already published** in the subscribed unlisted `feed.xml` and recorded as published in `data/episodes.json`, strictly episode numbers **7–16**. Never transmit episodes 1–6, withdrawn masters, unpublished future scripts or unreviewed drafts.
- Archive item `living-patterns-podcast-ude-2026-episode-NNNN`, community audio collection `opensource_audio`, `mediatype=audio`, `noindex`, creator and licensed ambience attribution. Unindexed is not password protected. One item per episode, original master file name and bytes; no overwriting of existing items.
- Exact checks: HTTP HEAD 200, MIME `audio/mpeg`, exact content length, HTTP 206 at start/middle/end with matching original master bytes, SHA-256 of full remote MP3 equals canonical GitHub master.
- Automated on every newly published episode/main push and daily catch-up, with a result ledger uploaded as a workflow artifact. Never changes the actual RSS feed, master audio or published episode metadata.
- All test results must be verified independently, with a pending/unverified status treated as a real defect, **not** a successful host migration.

## First full-length actual episode test: #7

- Initial run: https://github.com/udeudeude/Living-Patterns-Podcast/actions/runs/52656452965
- Time: evening December 29, 2026 Eastern.
- Result: **INCOMPLETE / FAIL-CLOSED**. A permanent, `noindex` Archive item was created at https://archive.org/details/living-patterns-podcast-ude-2026-episode-0007, but the original approved MP3 was not yet present or streamable after the first ~165-second verification window.
- The direct `HEAD` and `GET Range` media URL returned HTTP **404**. The full release audio remained safe and available on its existing GitHub Pages URL; **no RSS changes**.
- Read-only GitHub diagnostic: https://github.com/udeudeude/Living-Patterns-Podcast/actions/runs/52657175049
- At **2026-12-30 01:45:45 UTC**, metadata showed `mediatype=audio`, expected title and `noindex`, but only three item metadata files (no MP3). The Archive metadata field `pending_tasks=true` and a queued `archive.php` processing task identify **uncompleted ingestion**, not a verified upload or a demonstrated playable episode.
- **Do not mistake the accepted API response for a verified uploaded media file.** Don't blindly retry/reupload or overwrite while Archive task is queued.
- Updated mirror workflow isolates failures by episode and continues attempting other already published episodes, preserving failure evidence, while maintaining daily checks of item availability. If queued ingestion remains stalled, diagnose or seek provider help before making any feed depend on Archive files.

## Boundaries of the current decision

The earlier 41-second disposable MP3 fully passed authenticated upload, all byte-seek tests and actual Apple Podcasts iPhone playback including offline; this remains strong compatibility evidence, **but a real production-length recording revealed a material ingestion delay**. Keep the chosen host under probation until genuine full-length recordings pass consistently during the entire pilot. Existing subscribed podcast feed stays on GitHub Pages until a separate fully verified migration decision. Do not launch the public directory until the user approves after episode 16, and preserve original published recordings.
