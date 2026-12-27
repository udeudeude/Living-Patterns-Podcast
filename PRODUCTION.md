# Living Patterns production specification

This document is the production lock for the podcast. Change it deliberately, not incidentally.

## Current sonic baseline

The narrator is the approved Kokoro `bm_george` voice, with title-first opening and the v4 spacious sonic treatment. Retain the six published masters as-is, including episode four. New episodes are internally reviewed without advance listener audition.

- Narrator: Kokoro `bm_george`
- Kokoro speed: `0.78`
- Opening ambience: a brief margin before the spoken episode title; the 3.0-second original preroll is not a requirement for a title-first opening
- After episode title: 1.8 seconds
- Ordinary paragraph pause: 1.35 seconds
- Major structural pause: 4.5 seconds
- After ending label: 1.6 seconds
- Tail ambience: 4.0 seconds
- Narration normalization: approximately -18 LUFS before mixing
- Final program loudness: -16 LUFS
- True-peak ceiling: -1.5 dBTP
- Target loudness range: 8 LU
- MP3: 44.1 kHz, stereo, 128 kbps
- Music: none by default

The ambience bed should be quiet enough to disappear beneath attentive speech and become perceptible mainly in the breathing spaces. Maintain exactly the same very quiet ambience gain during narration and pauses; no speech-triggered ducking.

## Approved atmosphere direction (11 December 2026)

The listener selected the **Spacious** treatment for pacing. Keep the established
Kokoro `bm_george` narration; pace each paragraph and major transition according
to its meaning rather than repeating a fixed measured interval.

**Quiet ambience should continue through pauses** so that a rest in the speech
sounds deliberate rather than as if the episode has ended. The recording should
be a living environment, almost imperceptible beneath the narrator and gently
perceptible in silence, not a loud loop, a burst of noise, or music. Avoid harsh
rain resembling static, unnaturally repetitive bird calls, obtrusive fireplace
pops, and intelligible competing voices. The sound-design audition's rain mix
was rejected as too loud and too noise-like; this does not disqualify the two
newly selected natural rain source recordings.

Preserve **both original bird recordings**: ezwa's public-domain garden recording
and philipquintonsound's English dawn garden recording under Creative Commons
Attribution 4.0, with its required credit. Do not replace a good recording
merely to make the library Creative Commons Zero. The listener also selected a
third bird setting, Berlin dawn, and wants additional varied birdsong plus calm,
inhabited urban or human spaces, including children playing in the distance.

The listener kept seven sources from the first audition and six more from the
second, in addition to both original bird recordings: **15 retained sources**.
The Polish forest loop was rejected. The round-two pedestrian street remains
**MAYBE**, not approved: wind hitting the microphone becomes distracting after
approximately **2:10**. Never use material after 130 seconds from that recording;
even the earlier passage needs further listener approval. See
`data/atmosphere-library.json` for the exact decisions, recording URLs, license
terms, source windows, and provenance.
**The Berlin café source must exclude 0:00–0:10 and 7:50–end**; choose different
subsections of 0:10–7:50 for different reflections, rather than using one fixed
clip. Source approval is not final mix approval; audition any edited atmosphere
with narration before production.

## Six-episode master standard: Spacious v3

**Listener correction, 12 December 2026:** The listener heard the ambient
recording get noticeably louder in pauses and the synthetic speech sound too
fast. Examination confirmed the previous renderer applied up to 12 decibels
of speech-triggered ducking, making the background swell when the narration
stopped. That behavior is **prohibited**. A quiet environmental atmosphere
continues through every pause at precisely the *same fixed gain* as it has
during speech, with only opening and closing fades. It must not rise when
someone stops talking. To preserve the previous under-speech loudness, the
new fixed levels are **12 decibels below the prior pause targets**.

The canonical narrator remains **Kokoro 0.9.4 `bm_george`**, British English
`lang_code="b"`, now at **speed 0.78**, down from 0.88. Re-synthesize the
entire episode at that slower setting, never slow an encoded master or modify
vocal pitch. All six episodes keep their title-first openings and the
complete-sentence transition **“Here's a small practice to try.”** Isolated
heading fragments such as “A small practice” must never be fed to the model.

**Spacious pacing** continues: a short start margin, about 2.15 seconds
after the episode title, approximately 1.85–2.2 seconds between paragraphs,
roughly 4.35 seconds before the closing invitation, about 2.25 seconds
after the closing transition, and a final 4.5-second environment tail.
Adjust pauses when the text's meaning demands it. These are reference
values, not a demand for machine-uniform timing.

The six approved source assignments remain distinct:
1. Original ezwa garden birds.
2. Berlin café, exclusively inside the listener-approved 0:10–7:50 window.
3. Rain softly striking a windowpane.
4. Small indoor fireplace.
5. New York Central Park near distant children.
6. Original credited English garden by philipquintonsound.

The renderer's existing sources and license information are in
`data/atmosphere-library.json`. In v3, background targets are approximately
**-55.5 to -63 dBFS RMS**, with no speech-dependent volume changes.
Measure integrated loudness and true peak, then apply one **fixed mastering
gain** to narration and atmosphere together. Do not employ any time-varying
loudness normalization or voice-triggered background attenuation. Aim for
approximately -16 LUFS without exceeding -1.5 dB true peak, avoiding
compression or limiting that changes the environmental bed.

**Verification:** Regression-test the exact background gain during speech
and silence, compare a passage containing narration against a pause,
validate all six slower voice masters, exact checksums, audio decode,
approved source windows and license credits, new un-cached filenames,
and the podcast feed. Archive the existing v2 recordings; do not overwrite
them. Run `scripts/test_v3_mix.py` and `scripts/build.py --check`.
Never equate automated audio verification with an attentive listening test.

## Ambience families

Do not use garden birds as a universal wallpaper. Build a small, licensed library and choose from it sparingly:

1. quiet garden / birds
2. light rain
3. wind through leaves or grass
4. distant urban street
5. sheltered interior room tone
6. workshop / hand tools at a distance
7. water
8. night insects
9. winter exterior
10. near-silence / no added ambience

Silence is a first-class option. Conventional theme music is not part of the baseline.

Every ambience asset must have a source URL, creator, license, and license URL when applicable in the canonical episode data.

## Editorial audio structure

The default spoken structure is:

1. episode title
2. reflection
3. ending label
4. ending

**Approved opening decision:** Do not announce “Living Patterns” at the start of each episode. The show name remains visible in podcast apps and artwork; the spoken programme begins directly with the individual episode title. Keep the established narrator, and review awkward inflections in individual sentences rather than changing voice or adding an introductory formula.

The ending label is not permanently fixed to “A small practice.” See `EDITORIAL_PLAN.md`.

## Acceptance checklist

Before changing the production lock:

- listen in the actual podcast app, not only in a browser;
- compare at least five episodes with different sentence rhythms;
- test phone speaker, headphones, and a normal room speaker;
- confirm that pauses feel intentional rather than stalled;
- confirm that ambience is audible but not attention-seeking;
- confirm that sibilants, plosives, and sentence endings remain natural;
- confirm that loudness is consistent from episode to episode.

Once approved, future episodes should be rendered from this specification rather than hand-tuned individually.
