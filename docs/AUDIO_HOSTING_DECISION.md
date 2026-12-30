# Audio hosting decision: Internet Archive

**Decision:** Adopt the Internet Archive as the intended long-term, card-free MP3 host for Living Patterns. The existing GitHub Pages site remains the feed and web publisher. The current ten-day unlisted podcast trial is unaffected. Do **not** move existing episode enclosures until individually verified live, or begin a public directory listing before listener authorization after episode 16.

**Decision basis, December 29, 2026:** The owner added Archive S3 keys to GitHub Actions repository secrets and authorized a temporary spoken MP3 upload. End-to-end authenticated upload and machine tests passed. The owner then confirmed all three Apple Podcasts tests passed on iPhone, including playing the recording, seeking to the later speech segment, and downloading/offline playback. This closes the particular compatibility decision for the test asset, not a guarantee of Archive uptime.

## Evidence and provenance

- [Authenticated Archive upload, direct byte-range/identity test and measured processing](INTERNET_ARCHIVE_ACCOUNT_UPLOAD_RESULTS.md).
- [Independent public LibriVox audio range test](INTERNET_ARCHIVE_AUDIO_HTTP_TEST.md).
- [Successful authenticated GitHub Actions upload/verification](https://github.com/udeudeude/Living-Patterns-Podcast/actions/runs/52630659658).
- Authenticated temporary test item: https://archive.org/details/living-patterns-audio-delivery-test-20261229-2230 ; original audio 657,074 bytes, SHA-256 `eb72255e52529f39a286858ae02beb7e0e44420aad51530a8799f9110f157dd3`.
- Test upload accepted in 25.04 seconds; complete remote media verification within 106.84 seconds. HEAD 200, `audio/mpeg` and correct Content-Length; first/middle/tail GET Range all 206 with exact bytes; full download hashed identically. Item metadata included `collection=test_collection` and `noindex`. The Archive normally removes items in `test_collection` after ~30 days.
- Owner separately confirmed iPhone Apple Podcasts play, later-position seek, and offline download. This is a user-performed playback check, not a server-generated result.

## Production architecture

1. **365 written and critically reviewed scripts** completed ahead of the public annual run; no daily AI-dependent writing or mechanical quality approval.
2. Store permanent licensed, final **approved** MP3 masters in Archive `mediatype=audio` items with durable identifiers and exact original SHA-256, not in temporary `test_collection`. Do not upload an unapproved recording or rely on Archive-generated derivative files.
3. Archive uploads are **GitHub Actions using encrypted repository secrets** (`IA_ACCESS_KEY_ID`, `IA_SECRET_ACCESS_KEY`) and the official client; no account cards, passwords or secrets in source code. Never grant secrets to unreviewed pull-request code. Preserve independent backups of MP3s and metadata.
4. Keep the existing *subscribed* `feed.xml` as the **seven-day-ahead, unlisted advance edition**. Create a **separate**, searchable `public-feed.xml` only following the listener's express 'continue' decision. The two feeds refer to the exact same mastered audio; the public feed receives the episode after >=168 elapsed hours from its verified advance release and absent any hold.
5. Date-/season-related content is planned **from the desired public date backward**; archive upload and verification should be completed **before** advance release. Handle the occasional very slow Archive item by staging early and fail closed, never leaving broken feed enclosures.
6. Advance item `noindex` excludes Archive's own item search indexing but **is not password protection**. Do not reveal future scripts; upload only when appropriate to enter the preview window and make it available by the direct URL, not days or months prematurely.
7. Keep the Archive item and the exact audio bytes stable after first release. If an item fails validation, do not publish its feed reference. Allow user hold/veto of public promotion, and monitor real live feed, response headers, byte ranges and file hash.

## Remaining implementation, not grounds to reopen the host decision

- Convert the proven one-off uploader into a production manifest-based upload/verification workflow, with carefully chosen permanent item metadata and licensed ambience attribution.
- Construct and test the second public feed and editorial hold controls after the pilot is accepted. Test feed regeneration, public-directory verification (the owner's existing Apple account is already eligible from their Play By Ear podcast), host-downfall fallback and migrations.
- Monitor Archive upload/serving operationally; free services can change policy or availability. Preserve exportable originals and a recovery route.
- Remove temporary test feed from the public site now that the owner confirmed the iPhone playback checks; test item may remain in Archive's temporary collection until automatic removal.

**No new payment card** is permitted or required. This hosting choice does not authorize a public directory launch, move of existing enclosures, or additional full-year production before the user's post-pilot instruction.
