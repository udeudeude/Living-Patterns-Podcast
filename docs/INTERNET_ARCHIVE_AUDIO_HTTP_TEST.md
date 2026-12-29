# Internet Archive podcast audio HTTP compatibility test

**Date:** 2026-12-29, approximately 11:21 Eastern.  
**Test run:** https://github.com/udeudeude/Living-Patterns-Podcast/actions/runs/52562521797 (completed SUCCESS).  
**Job:** https://github.com/udeudeude/Living-Patterns-Podcast/actions/runs/52562521797/job/162633192369  
**Code:** `scripts/probe_internet_archive_http.py` (read-only public, no credentials and no uploads).  
**Result:** **PASS for one real public Internet Archive MP3 hosted on one specific media server**, not proof of all Archive assets or podcast-app ingestion.

## Test subject

- Item: `virginbirthofchrist_2612_librivox`
- Original sample: `virginbirthchrist_01_machen_128kb.mp3` (2,421,327 bytes)
- Stable public address: https://archive.org/download/virginbirthofchrist_2612_librivox/virginbirthchrist_01_machen_128kb.mp3
- Resolved content host: `ia601403.us.archive.org`

## Recorded HTTP observations

| Request | Response | Verifications |
|---|---|---|
| HEAD, original download URL | **200 OK** | Content-Type: `audio/mpeg`; Content-Length: `2421327`; Accept-Ranges: `bytes`; response body empty |
| GET with Range: `bytes=0-1023` | **206 Partial Content** | Content-Type: `audio/mpeg`; Content-Range: `bytes 0-1023/2421327`; Content-Length: `1024`; exactly 1024 bytes received |
| GET with Range: `bytes=32768-33791` | **206 Partial Content** | Content-Type: `audio/mpeg`; Content-Range: `bytes 32768-33791/2421327`; Content-Length: `1024`; exactly 1024 bytes received |

GitHub Actions checked all of these against observed real network responses. This **refutes the blanket assertion that Internet Archive audio downloads cannot satisfy byte-range podcast streaming**. The earlier Blubrry caution may reflect historical, intermittent, endpoint-specific or other problems; the tested present endpoint works.

## Still required before selecting Archive for permanent hosting

1. Test more samples on additional `iaNNNNNN.us.archive.org` CDN hosts; test `HEAD`/`Range` after redirect, repeat requests and full file download hash.
2. Test a disposable MP3 from a **card-free user-created Archive account**, programmatic upload, derivative-processing latency, metadata and `noindex` handling.
3. Subscribe with a temporary RSS feed in Apple Podcasts on a real supported Apple device, test first play, resume, seeking, download, offline playback and eventual feed update.
4. Verify archive account/format rights, expected permanence and takedown semantics. Unlisted `noindex` assets are not password-protected.
5. Keep the current functioning six-plus advance podcast feed intact until the replacement media delivery and backup scheme are verified.

The diagnostic was run through a temporary extra unit test in a PR; that integration was removed again after the live evidence was collected. The standalone read-only probe remains reusable without making every future pull request depend on an external website.


## Independent second-server check (2026-12-29)

A second run from GitHub Actions **passed on TWO DIFFERENT redirected Archive content hosts**, not merely two paths served by one host.

- Job: https://github.com/udeudeude/Living-Patterns-Podcast/actions/runs/52565412807/job/162643231570
- Executable: `scripts/probe_internet_archive_second_server.py` (read-only, no account, no uploaded audio).
- **United States media server:** `ia601403.us.archive.org`, item `virginbirthofchrist_2612_librivox`, MP3 `virginbirthchrist_01_machen_128kb.mp3`, 2,421,327 bytes.
- **Canadian media server:** `dn710908.ca.archive.org`, item `householdwords21_2612_librivox`, MP3 `householdwords21_06_dickens_128kb.mp3`, 3,317,431 bytes.

On **each** server, `HEAD` returned **200** with correct advertised MP3 length, and two disjoint `Range` requests (`0-1023`, `32768-33791`) returned **206**, exactly 1,024 bytes and matching `Content-Range` and `Content-Length`. Both stable `https://archive.org/download/...` URLs redirected correctly. No fetch errors occurred during sample selection.

**Revised assessment:** Basic HTTP streaming compatibility is no longer a speculative objection on these tested servers. This is still not a measurement of every Archive node, slow/large downloads, reliability over time, publication/derivative latency, or first-hand Apple Podcasts seek/download behaviour for a podcast uploaded to a user-owned Archive item. Those require a disposable user-account upload and real-device subscription before migrating the podcast media.
