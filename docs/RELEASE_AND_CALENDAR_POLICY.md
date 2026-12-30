# Living Patterns: daily pilot, private lead, public launch

Approved editorial direction and production constraints as of 29 December 2026.

## Ten-day pilot

- The pilot release count is exactly ten **new** episodes, numbered 7 through 16 inclusive, atop the unchanged originals 1 through 6.
- Deliver one *finished* episode on every calendar day in America/New_York. Do not substitute an unapproved recording, an old 7–16 master, a placeholder, or a mechanically passed but defective recording to satisfy a date.
- Before a release: check the actual approved script hash, an individually reasoned semantic pause score, intended narrator and pace, source and ambience rights, voice completeness, clipping/loudness, listening quality, publication metadata, RSS validity, and audio accessibility. Every completed release must be verified in the real subscribed feed and support media range requests.
- Keep the old batch release gate **disabled** while the old `drafts/pilot-ten.json` and withdrawn 7–16 masters still exist. That gate must never be used to reintroduce them.
- The 7–16 scripts are distinct quality decisions. Episodes 7, 8, and 9 have direct listener approval. Subsequent episodes require independent editorial judgment, not routine user preapproval.
- Never edit or replace originals 1–6, especially the published master of 4; do not touch unrelated PR #10. Never publish more than one replacement per Eastern calendar day or within 20 hours of the previous replacement.

## The two-feed arrangement

The currently subscribed **feed.xml** is the ADVANCE edition and must continue to work without any subscription change. It may be accessed by direct address but is not to be submitted to public podcast directories. Existing `preview-feed.xml` is a separate earlier pilot artifact, currently empty, and must not silently be used in place of the user's subscription.

When the public edition launches, create and validate **public-feed.xml** as a separate feed with its own stable feed address and public-facing show metadata. Submit only `public-feed.xml` to Apple Podcasts, Spotify and other directories. Public episodes use the **same checked audio masters and text** as the advance edition. The **PUBLIC RELEASE DATE IS ASSIGNED FIRST** based on the listener's actual seasonal or calendar occasion; the advance date is then derived as at least 168 hours earlier. Never assign an advance date and accept an accidentally late public date. On transitions into or out of daylight saving time, check elapsed hours using timezone-aware timestamps rather than assuming seven matching wall-clock times always equals 168 hours. Preserve stable per-edition episode identities; don't mutate published enclosures or replace an episode silently.

### Daily promotion invariant

An episode may enter the public feed only when:
1. the same episode was visible and verified in the advance feed for **at least seven full days**;
2. no listener veto/hold is active for it;
3. its audio SHA-256 matches the advance master;
4. its metadata, RSS and media endpoint pass checks.

If vetoed, fix or withdraw the candidate from both forthcoming schedules, preserve the public feed's chronology and communicate an actual calendar gap instead of publishing something defective. Public-release automation must fail closed. Do not automatically import all ten pilot episodes into the public directory on launch. Protect the seven-day lead as ongoing, not just a launch delay.

**Unlisted is not confidential.** A public GitHub Pages URL can be shared, guessed and crawled. Use `itunes:block` for the advance channel and do not submit it to directories; if genuine access control is later desired, move advance distribution to authenticated hosting. Public edition indexing requires account-level listing/verification steps, which the owner must complete when ready. No paid hosting is assumed; identify costs/limits before proposing an alternative.

## Full-year manuscript plan (restored from the October 7 and December 11 editorial decision)

When the listener confirms the ten-episode test is successful, **finish and curate all 365 manuscripts ahead of the public year's launch**, rather than dynamically improvising a day's script with a small model or relying on fresh daily AI access. Write them in critical, separately revised batches, then cross-review the entire year's conceptual recurrence, arcs, seasonal placement, endings and prose. A full year of scripts is an editorial quality and reliability requirement, not permission to mass-generate and assume that all are fit for release. The ten-day trial remains a hard stop requiring the user's 'continue' decision before the 365-manuscript effort.

Keep future scripts unavailable to the public and surprising to the listener; the original October decision specified encrypting future episode text in GitHub, with decryption limited to the day's release. A private content repository with appropriate secrets and tightly scoped publishing credentials is an alternative, subject to setup. Produce audio in advance in a fully checked independent pipeline if beneficial, but protect unreleased assets and use only the approved final scripts. The public feed should operate deterministically without dependence on an available daily language model, daily API credits or routine user approvals.

### Hosting selection research and outstanding directory barrier

The card-free full-year hosting comparison is now recorded in [docs/HOSTING_DECISION_2026-12-29.md](HOSTING_DECISION_2026-12-29.md). **Internet Archive is the leading unverified candidate**, thanks to free, programmatic audio storage, stable canonical download URLs, and a documented `noindex` metadata flag that could preserve the seven-day advance period without indexing the item in Archive search. Don't treat `noindex` as authentication. Require real signed-out HEAD and 206-byte-range audio tests, and end-to-end podcast app validation, before selecting it. GitHub Releases remains a fallback only if its media-serving behavior and acceptable software-distribution scope are cleared. Do not fill the full preview year by keeping MP3s on a single 1-GiB GitHub Pages site.

**Public directory account issue:** Apple Podcasts Connect enrollment documentation asks for a valid Apple Account payment method even for a free RSS show. Apple's general Apple Account signup permits the choice `None` and allows Apple Account balances as payment methods, but that does not prove a card-free Podcasts Connect submission is possible. Do not request card information. Confirm the existing account's free show submission capabilities, or legitimate partner distribution, before claiming public Apple listing is guaranteed. Spotify's external RSS show claim can be performed with a free account and email verification. The ten-day pilot and full-year editorial decisions remain unchanged.

**Hosting decision finalized (December 29, 2026):** Adopt Internet Archive for future *Living Patterns* audio after authenticated upload, SHA-256 integrity, complete HTTPS/HEAD/206 seeking tests, and the owner's successful iPhone Apple Podcasts streaming, later-position seeking and downloaded offline playback. Keep GitHub Pages as feed/website publisher; retain independent master backups. [Canonical hosting decision](https://github.com/udeudeude/Living-Patterns-Podcast/blob/main/docs/AUDIO_HOSTING_DECISION.md). The prior alternatives below document historical evaluation, not an active undecided provider competition. Do not move the current ten-day trial or activate public publication prematurely.\n\n### Card-free hosting is mandatory

The listener will **not provide a credit or debit card number to any service**, including for free-plan validation, billing setup, trials or overage protection. Treat this as a hard launch constraint. Do not recommend, create or connect card-required services, and do not ask for billing credentials.

- **Cloudflare R2** requires billing setup, so it is **not eligible** unless Cloudflare establishes a verifiable zero-card enrollment route (not currently assumed). **RSS.com Free** also requires a card before the second episode, even though it does not charge the plan; thus **not eligible**.
- **Spotify for Creators** offers a free hosting account with email-based verification and future episode scheduling, and an independent third-party upload API is not publicly documented. Good card-free fallback if dashboard staging of all year's episodes is acceptable, but do not promise hands-off GitHub-to-Spotify uploads.
- **Substack** explicitly offers free podcast hosting with **no credit card required** and RSS directory distribution. Evaluate its scheduling and automation restrictions, and unwanted email/publication behavior, before committing.
- **RedCircle Core** offers a free one-podcast unlimited audio hosting plan; its June 2026 signup instructions describe name, email and password. Still verify the card requirement at actual registration, and assess the restrictions of publishing via its own dashboard.
- **Cloudflare Pages** is free with **no card**, up to 20,000 files and 25 MiB per file. But its official serving documentation says Pages returns **HTTP 200** for HTTP byte-range requests, rather than standard **206 Partial Content**, so **do not use Cloudflare Pages static assets directly for final podcast MP3 enclosures** unless we prove compatible behavior with real podcast players. A zero-card storage allowance alone does not establish podcast compatibility.
- **GitHub Pages**, already in use with the validated existing subscribed feed, has a **1 GiB maximum published-site size** and **100 GiB/month soft bandwidth** limit. A year's existing approximately 128 kbit/s masters total around 1.3 GiB, so the original single site is not a sustainable full-year audio store at unchanged quality. Investigate separating audio across multiple modest-sized GitHub Pages **project** repositories, each below the limit, with the original podcast RSS feed remaining the stable single source. Test audio range requests, directory ingestion, deployment limits and applicable acceptable-use rules. Preserve original mastered audio; don't degrade it merely to fit quota. This could remain free and cardless for modest listenership, but it is not a guaranteed unlimited large-audience host.

Choose a provider only after actual streaming, range, content-length, HTTPS, stable URLs, no-card signup, annual capacity and automated daily release have been verified. Provider discussions and connection/setup require listener agreement; never silently create a card-backed or paid service.

For a specialized host supporting future scheduling but not automation, evaluate whether uploading/scheduling all 365 already-completed masters in advance solves the problem without requiring daily manual intervention. Any host change must preserve advance/private versus public editions, a hold/veto before public release, stable subscription/feed identities, and full exportability.

## Calendar scheduling: plan backward from the public experience

Each episode in the full-year editorial calendar gets an explicit `public_release_at` timestamp, `advance_release_at` (at least **168 hours earlier**), `master_lock_by` (prior to advance release), and optional `occasion_start_at`, `occasion_end_at`, `season_and_region`, `timing_rationale`, `hold` flag. Schedule the YEAR by the **public** date BEFORE drafting and recording; preview timing is a computed dependency, not a primary creative date.

- **Public-first rule:** On a specific occasion, make the insight available when it can still enrich the lived event. A pre-Christmas essay about how gatherings change a house should run publicly **ahead of the relevant gatherings**, not after the Christmas holiday. There may be many different Christmas gathering dates; choose a sufficiently early public date, allowing for podcast-app polling and listener listening time.
- **Worked example:** Choose public **December 20 at 07:30 America/New_York** for an episode intended to enrich Christmas gatherings on December 24–25. Then the advance feed should carry it **December 13 at 07:30 Eastern**, with its script, sound, ambience and transcript fully locked and quality checked **by December 11**. If directory ingestion is slow, move the public target earlier rather than make the essay late. The calendar must mark whether the episode is anticipatory or reflective: a post-holiday essay may intentionally publish after the holiday, but must actually be written from that perspective.
- **Season-first rule:** Put episodes about emerging shoots, cool shade, shortened daylight or falling leaves into their **public** seasonal windows. Include regional context, especially because meteorological conditions differ by hemisphere, altitude and latitude. Avoid false claims that a season's phenomenon occurs everywhere on one date.
- **Recurring social calendars:** Markets, school terms, daylight changes, weekly routines and civic gatherings have a before/during/after character. Align to the specific perceptual opportunity. A lesson about preparing a common space belongs *before* the event; one about traces left by collective use may belong afterward.
- **Promotion invariant:** Public automation must reject any episode whose actual verified advance publication occurred less than 168 elapsed hours earlier, whose `hold` is active, or whose audio/transcript differs from the approved advance master. Even if promotion is delayed, never publish an occasion-specific episode after its editorial relevance expires without explicit re-editing/replanning.
- **Listening-app behavior:** Publishing a feed item doesn't guarantee the app immediately surfaces it, so use an additional occasion buffer where appropriate, and confirm the real public listing/feed and media availability instead of relying on a timestamp alone.
- **Editorial spread:** Include occasional timely episodes and many timeless episodes; do not make 365 loosely topical entries pretending that seasonality alone creates substance.

## Seasonal editorial rhythm

Seasonal detail should be **intrinsic to the insight**, not ceremonial or generic. Approximately one essay in each six-to-eight should be materially grounded in what is happening to daylight, temperature, rain, vegetation, heating/cooling, or the use of public space. Don't force seasonality into every episode or recycle the same windows, paths and leaves.

- **Winter**: low-angle light, heated interiors versus cold thresholds, condensation, rooms used differently after dark, bare trees revealing formerly concealed buildings.
- **Spring**: rain tracing invisible slopes, muddy paths expressing actual travel, new plant growth testing previous arrangements, the return of outdoor social life.
- **Summer**: shade as constructed common space, night ventilation, sheltered public places in heat, rhythms of open windows and twilight.
- **Autumn**: loss of leaf cover changing lines of sight, rainwater and maintenance, changing hours of outdoor gathering, occupied thresholds.
- **Other calendar rhythms**: school opening/closing, weekly markets, festivals, commuting, migration, civic maintenance, and the way a place changes with recurring collective use. Use a date or holiday only when it is causally essential to a compelling observation.

The governing episode test remains: **Does it give listeners an earned new way to perceive something familiar?** Christopher Alexander is the unspoken intellectual substrate, not a book-report subject. Compare new scripts with the full approved sequence to prevent motif and ending repetition. Practices must spring from the episode's specific discovery, not default to telling a listener to look at something on a particular weather day.

## Implementation dependencies (not represented as completed)

- Produce, actually assess and stage approved audio 7–9 on an isolated branch.
- Promote episode 7 safely into the subscribed advance feed, preserve 1–6, inspect live delivery, then advance one a day through episode 16.
- Implement a separate deterministic public-feed builder, a seven-day promotion manifest with listener hold controls, RSS validation and feed-specific identity, and a public launch checklist.
- Obtain user authorization before submitting the public edition to directories. Keep all public-directory submissions off until then.
