# Living Patterns: card-free audio-hosting decision research

**Status:** Research-backed shortlist, **not an activated/verified external hosting service**. Dated December 29, 2026. The ten-day pilot remains on the current existing feed and does not require changing hosting mid-run.

## Nonnegotiable requirements

1. No credit or debit card supplied to **any new or existing service**, even for a free tier, account validation, or a billing backup.
2. Host 365 *new* episode masters per year indefinitely without losing the published archive. Approximate current 3.5 MB/episode implies ~1.3 GB/year, growing every year.
3. Preserve existing advance subscription `feed.xml`, always seven full days ahead of separate `public-feed.xml` (unlisted is **not** confidential).
4. Writer/editor finishes and critically reviews all 365 scripts in advance; future scripts/audio are protected. Released audio is the exact approved master with individually considered narration pauses.
5. Fully automatable upload, scheduling, metadata and hold/veto; independent GitHub-owned RSS feeds, exportable media, stable permanent audio URLs and byte-range streaming; free public search/discovery when launched.
6. Seasonal and occasion-specific themes are assigned by **public** release date; preview arrives 168 hours earlier, enough lead for public listener discovery.
7. No public catalog listing until the listener explicitly says `continue` after pilot episode 16.

## Strongest candidate: Internet Archive + GitHub Pages RSS

The nonprofit Internet Archive documents (a) free account and free audio uploads; (b) no charge for storage or serving media; (c) bulk uploads by its `internetarchive` command-line/Python library and S3-like keys; (d) canonical per-item direct-download addresses; (e) a `noindex` metadata field whose presence suppresses indexing in Archive's own search engine.

Sources:
- https://archivesupport.zendesk.com/hc/en-us/articles/360014755952-Archive-org-Information
- https://archivesupport.zendesk.com/hc/en-us/articles/360002360111-Uploading-A-Basic-Guide
- https://github.com/internetarchive/internet-archive-skills
- https://internetarchive.readthedocs.io/en/stable/metadata.html
- https://archivesupport.zendesk.com/hc/en-us/articles/360016475032-Uploading-Tips
- https://archive.org/developers/items.html

**Proposed workflow** (subject to hands-on acceptance):
- Create one Archive item per episode, with `mediatype=audio`, `noindex`, stable unique identifier, exactly mastered MP3 and provenance. Upload at least 24-48 hours before the episode appears in the advance feed, because processing can take seconds, hours, or days.
- From a verified HTTPS media URL `https://archive.org/download/<identifier>/<filename>.mp3`, generate the advance feed item on the scheduled date. Do not upload 365 future episodes publicly in advance; only release the one entering the preview window, preserving the surprise.
- After 168 elapsed hours of verified advance availability and no veto, remove `noindex` metadata and add the **same audio URL and checksum** to the public RSS feed. Maintain separate podcast episode identities per feed; never overwrite an old mastered MP3.
- Publish RSS/website via existing GitHub Pages; use Archive only for media. Keep card-free GitHub Actions as deterministic scheduler, and store Archive upload credentials as secrets, not in commits.
- Keep backup of scripts, masters, metadata and migration manifest outside the Archive, and retain a documented other-host fallback.

**Hard caveats:** noindex means only Archive's internal search exclusion, **not** password authentication, so directly shared addresses are still publicly accessible. Uploading to a permanent archive implies weaker editorial deletion/withdrawal expectations. The Archive may be slower to process or serve audio than dedicated podcast hosting, and the streaming behavior must be tested with Apple Podcasts/other agents rather than assumed from a working web player. The item's copyright and any ambience licenses must be compatible with archival storage and public access, and future monetization may warrant reconsidering the host.

## Alternatives considered

| Provider | Card requirement | Hosting/automation strengths | Key reason not yet chosen |
|---|---|---|---|
| **Internet Archive** | Basic free account by email; no billing card documented | Free archival audio, programmatic upload, unindexed metadata state; independent RSS | Must verify 206 Range, HEAD, cache and app playback, upload latency, noindex removal |
| **GitHub Releases assets** | Free GitHub accounts need no payment details | Assets up to 2 GiB each, no stated total release-size or bandwidth limit; GitHub API upload | Release mechanism is intended for *software packaging*, not audio distribution; platform acceptable-use and media/byte-range support unverified |
| **RedCircle Core** | Registration docs use name/email/password; verify end-to-end no-card signup | One free unlimited podcast, directories | Free programmatic upload and maintaining two independent controlled feeds not established |
| **Substack** | Free podcast hosting, no card documented | Unlimited free podcast episodes and RSS directory distribution | Editorial/public-email coupling, bulk scheduling and independent API unclear |
| **Spotify for Creators** | Free account typically no card | Free unlimited podcast host | No documented open publishing API for independent GitHub automation; generally host controls RSS |
| **Zencastr free** | Official site explicitly says no credit card | Up to five hosted shows, unlimited hosting | Need verify automation/interface, full-year staging, no unwanted rerender/processing |
| **GitHub Pages audio** | No new card; already live | Current small pilot works; full control of feeds | Single published-site size capped at 1 GiB; ~100 GiB/month soft bandwidth; splitting media sites is brittle and not guaranteed acceptable as distribution infrastructure |
| **Cloudflare R2, RSS.com Free** | Card required for free use/enrollment | Excellent storage, respectively dedicated host | **Disqualified by listener's no-card rule** |

Sources:
- https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases
- https://docs.github.com/en/site-policy/acceptable-use-policies/github-acceptable-use-policies
- https://docs.github.com/en/site-policy/github-terms/github-terms-of-service
- https://support.redcircle.com/articles/5161009224-getting-started
- https://support.redcircle.com/articles/7581935770-redcircle-account-plans
- https://substack.com/podcasts
- https://zencastr.com/feature/hosting
- https://support.spotify.com/us/creators/article/adding-a-new-show-to-your-spotify-for-creators-account/
- https://rss.com/pricing/

## Critical separate issue: Apple Podcasts directory registration

Apple's *current* first-party Podcasts Connect enrollment instructions explicitly say to activate the Apple Account with a **valid payment method** even when submitting a **free** RSS podcast:
https://podcasters.apple.com/support/5443-create-an-account

This is a **real unresolved collision** with the listener's no-billing-card rule. An Apple Account with an already-attached, acceptable payment method might satisfy enrollment without asking for a new card, but do **not** presume that the user has or is willing to use one. Investigate a legitimate card-free way of using the existing Apple Account or submission by a partner on behalf of creators, and confirm current requirements before promising Apple directory listing. Spotify's external-RSS submission is documented with free Spotify account and email verification:
https://support.spotify.com/us/creators/article/claiming-your-podcast-on-spotify-for-creators/
Other independent podcast indexes and card-free directory catalogs remain possible regardless of Apple's policy.

## Provider acceptance test: before selection

Using a non-sensitive original test MP3 under a free account (never publish the actual unreleased scripts as a test):
1. Create item with `noindex`, verify login uses no billing card and its metadata does **not** appear in Archive search.
2. Upload via official API from GitHub Actions using a dedicated secret; validate remote SHA-256 (or download and rehash), full file length, type, and stable endpoint.
3. Signed-out `HEAD` returns a correct content length/type or an accepted redirect; `GET` with `Range: bytes=0-1023` returns **206 Partial Content**, correct `Content-Range`, and exactly 1024 bytes across redirects. Test with Apple Podcasts validators and iPhone Podcasts direct-URL subscription.
4. Make a preview RSS item with the same MP3; see it on iPhone while the public feed does not show it; verify `noindex` remains excluded from Archive search.
5. Flip/remove `noindex`, confirm item appears in Archive indexing, and only after seven full elapsed days publish to public RSS and validate via directory tools. Test a hold and verify it fails closed.
6. Simulate archive.org 5xx, slow transcoding, expired secrets, duplicate IDs and an audio mismatch. A failure must postpone the release rather than break the feed.
7. Confirm no unexpected changes in audio, licences, user control, original six masters, stable GUIDs or public feed.

**No provider is selected until this test passes.** In particular there is no evidence yet of a 206 response from the Internet Archive endpoint; the assistant's container network cannot resolve external hosts and no credentialed upload has been performed.

## Editorial / deployment launch choices still open

- Exact start date of public Year One, identity/branding and whether originals 1-16 are accessible in the public archive immediately or staged as an introductory season.
- Archive policy and user opt-in: user owns the podcast and must accept permanent public archiving as a hosting model.
- Whether Apple Podcasts can be listed without submitting payment details; otherwise begin with directories that allow it.
- Podcast analytics: Internet Archive views are not podcast-app-standard listener measurements; add privacy-respecting counts only if genuinely needed.
- Migration/recovery: preserve existing preview subscription and publish a stable standalone public feed; test a card-free secondary host and a documented migration procedure.

Operationally, the **current ten-day pilot continues** on the existing setup. None of these candidates is being signed up for or silently activated.
