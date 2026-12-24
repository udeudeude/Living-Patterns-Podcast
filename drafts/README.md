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
2. **Pronunciation:** episode four contains the verb *record* in the surfaces/weather
   sentence. George reportedly stressed it as the noun. The candidate in
   `scripts/pronunciation.py` changes only the token phonemes for *records*;
   the canonical script remains intact. This is **not yet approved**.
   Render paired baseline and phoneme-corrected sentence-level auditions, then listen before selecting one.
3. **Audio:** build a sentence-level audition utility and a section-level
   provenance manifest; retain untouched approved sections when replacing
   a sentence. Verify joins, timing, and loudness after replacement.
4. **Atmospheres:** audition approved library sources in the actual mixes.
   The critical pilot has no added ambience, to test silence as a real option.
5. **Release:** do not publish pilots or overwrite v4 masters automatically.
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

## 23 December: first real George pronunciation audition

GitHub Actions run [51273440140](https://github.com/udeudeude/Living-Patterns-Podcast/actions/runs/51273440140)
successfully synthesized two WAV files using George at 0.78 speed.
The run archived both files and their exact phoneme sequences.

**Important finding:** Misaki's baseline token for *records* was already
`ɹɪkˈɔːdz`, with stress before the second vowel. Thus the user's
reported noun-like sound cannot be explained simply by a missing
second-syllable stress marker. The experimental token `ɹɪˈkɔːdz`
moves the stress marker to the start of the second syllable. Both
are phonetic candidates for the same original word; neither has been
listener-approved. The two rendered files are distinct, but a difference
in samples is **not** proof of the correct audible emphasis.

The generated artifact is named `george-records-verb-auditions` and
contains `baseline.wav`, `verb-stress-candidate.wav`, and
`manifest.json`. Preserve the published v4 master until the
pronunciation is verified by ear.

**Listener verdict, 24 December:** Episode 1's untouched George audition is perfect. The experimental episode 1 phoneme override was rejected. The problematic verb is in episode 4: 'Its surfaces record weather, use, strain, and care.' Do not alter episode 1.
