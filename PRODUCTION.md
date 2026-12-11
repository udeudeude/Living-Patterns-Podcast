# Living Patterns production specification

This document is the production lock for the podcast. Change it deliberately, not incidentally.

## Current sonic baseline

The narrator is the approved Kokoro `bm_george` voice and is not open for voice auditions. The title-first opening is approved by listening. Other sonic parameters remain provisional until the pilot episodes are reviewed.

- Narrator: Kokoro `bm_george`
- Kokoro speed: `0.88`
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
- MP3: 44.1 kHz, stereo, 96 kbps
- Music: none by default

The ambience bed should be quiet enough to disappear beneath attentive speech and become perceptible mainly in the breathing spaces. Duck ambience beneath narration rather than competing with it.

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
