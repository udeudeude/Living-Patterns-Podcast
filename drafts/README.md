# Pilot tranche: editorial and audio acceptance

## Inventory

- Six released episodes remain in `data/episodes.json`, with v4 audio.
- Ten new **unpublished editorial drafts**, episodes 7–16, are in `drafts/pilot-ten.json`.
- The drafts span early design methodology, pattern language, campus participation,
  urban design, housing production, the four-volume Nature of Order, and institutional practice.
- Source anchors are research leads, **not verified quotations or page citations**.
  Before recording, compare each draft to the named primary text and correct
  any misleading claims. Avoid making the series a recitation of the 253 patterns.
- These drafts are intentionally **not** in `data/preview.json` or the public feed.

## Production status and next gates

1. **Editorial:** primary-source verification, critical revision, full-duration
   pacing, and a second independent review. The current drafts are shorter than
   the released three-minute episodes; expand only where substance warrants it.
2. **Pronunciation:** Keep episode 4's released recording unchanged, per listener decision. The previous pronunciation experiment is archived as a candidate, not a release requirement. Do not apply a token override to episodes 1 or 4.
3. **Audio:** build a sentence-level audition utility and a section-level
   provenance manifest; retain untouched approved sections when replacing
   a sentence. Verify joins, timing, and loudness after replacement.
4. **Atmospheres:** audition approved library sources in the actual mixes.
   One pilot has no added ambience, to test silence as a real option.
5. **Release:** publish only verified trial episodes through the explicit release gate and never overwrite existing v4 masters.
   The podcast feed remains at six episodes until editorial and listening checks pass.

## Current production baseline

The active released audio is **Spacious v4**, not v3. George is Kokoro
`bm_george` at synthesis speed 0.78, with fixed background gain during speech
and pauses and opening/closing fades only. `PRODUCTION.md` retains historical
earlier settings for traceability; its 'Current sonic baseline' heading and
legacy ducking paragraph describe superseded values, **not** instructions for
new production. Use the v4 remaster implementation as the current technical
reference, while retaining the six-episode fixed-bed standard.

## Mechanical checks

```sh
python3 scripts/build.py --check
python3 scripts/test_pilots.py
# When numpy is installed:
python3 scripts/test_v3_mix.py
```

The v3-named regression file tests the fixed background algorithm used by v4.
Passing mechanical checks does not verify the spoken pronunciation or the
accuracy of interpretations of Alexander's books.


## Ten-day publication trial

The listener has authorized ten daily surprises, with feedback around day eight.
The first two fully checked masters must form a reserve before the initial
release; remaining masters are produced in parallel, with a hard stop whenever
the reserve is empty. `data/release-control.json` is enabled for private preparation beginning
December 28. Two verified unpublished audio masters, episodes 7 and 8, are
staged; additional episodes are replenished as verified. `scripts/release_next.py` is a **selector**,
not a publisher. It will refuse missing or unapproved audio and stop after
number 16. The protected default branch requires pull requests. Scheduled GitHub Actions
prepare verified release and reserve branches; the scheduled ChatGPT GitHub
connector creates and merges those pull requests into main. After merging,
GitHub Pages must deploy the new RSS and accessible audio. The first public
release is targeted for December 28, 2026, not guaranteed until verified. Do not
claim daily releases are running until the full chain is verified.
