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

When the public edition launches, create and validate **public-feed.xml** as a separate feed with its own stable feed address and public-facing show metadata. Submit only `public-feed.xml` to Apple Podcasts, Spotify and other directories. Public episodes use the **same checked audio masters and text** as the advance edition, but their public `pubDate` is seven calendar days after their advance publication date. Preserve stable per-edition episode identities; don't mutate published enclosures or replace an episode silently.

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

For audio storage evaluate (a) Cloudflare R2 Standard: 10 GB-month free, egress free, 10 million read operations/month free, requires R2 account subscription and a custom domain for production public buckets, domain may cost money; (b) free podcast hosts Spotify for Creators, RedCircle Core, Substack, Spreaker, RSS.com which remove storage burden but can make independent automated uploads difficult. In particular, RSS.com API publishing requires paid Max; Spotify for Creators does not have a public third-party upload API. If using a dedicated podcast host with built-in scheduled episodes, assess one-off scheduling of a full year's masters rather than daily API uploads. Hosting must preserve seven-day preview/public separation and listener hold controls; same master can be referenced by both feeds. Do not commit to a provider until verified rate limits, no surprise ongoing charge, media streaming/range functionality and directory metadata.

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
