# Living Patterns production specification

This document is the production lock for the podcast. Change it deliberately, not incidentally.

## Current sonic baseline

The narrator is the approved Kokoro `bm_george` voice and is not open for voice auditions. The title-first opening is approved by listening. Other sonic parameters remain provisional until the pilot episodes are reviewed.

- Narrator: Kokoro `bm_george`
- Kokoro speed: `0.78` (slowed after December 12, 2026 listener feedback)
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

The ambience bed must stay at the SAME very quiet gain during speech and during pauses. Do not sidechain-compress, duck, raise, or restore it in response to narration. Only the atmosphere's natural fluctuations and a gentle whole-episode fade-in/out are permitted.

## Listener correction to pacing and atmosphere (12 December 2026)

The approved `Spacious` pause lengths remain. The **speech itself** was still
too fast in the December 11 six-episode remasters, so the user requested a
slower reading. Re-synthesize the same voice (`bm_george`) at `speed=0.78`,
not 0.88. The atmosphere must NOT increase in volume when narration stops.
Use a low, constant level through speech and pauses; do not introduce
speech-triggered gain or dynamic loudness mastering. User listening feedback
overrides earlier ducking guidance. Archive every prior master and use a new
filename to prevent podcast client cache collisions.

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

## Six-episode master standard: Spacious, voice-correct, complete sentences

The production source for future narration is **Kokoro 0.9.4** with British
English pipeline `lang_code="b"`, the user-selected **`bm_george`** voice,
and `speed=0.78` (previously 0.88). Episodes 3–6 must be **revoiced from the canonical script**;
their older robotic audio must not be reused as a source for future masters.
Episodes 1–2 already have user-approved remastered narration; the new
production renderer uses the same narrator for consistency across six episodes.

To avoid the model's rising pitch on incomplete headings, every spoken block
is an independent grammatical sentence. In the six released reflections,
the isolated **“A small practice”** is replaced by **“Here's a small practice
to try.”** The change is to the text fed to synthesis, not post-synthesis pitch.
The title-first opening remains mandatory, with no spoken show title.

**Timing:** the listener approved the **Spacious** comparison, not a fixed
length for every pause. The new six-episode reference starts with a short
0.6-second margin, approximately 2.15 seconds following the episode title,
roughly 1.85–2.2 seconds between paragraphs, a more substantial approximately
4.35-second transition into the closing invitation, 2.25 seconds after the
complete closing label, and 4.5 seconds of fading environment at the end.
Pauses may be customized where the meaning calls for it. Avoid dropping
silence abruptly, especially when it would imply the episode has ended.

**Mix (revised 12 December 2026):** Keep a genuinely constant atmospheric gain,
regardless of whether there is speech. The previous release used speech-triggered
ducking up to 12 dB, resulting in an audible swelling of birds, rain, café,
or fire whenever the narrator paused. The listener rejected that behavior.
The new masters start 12 dB below each previous episode's unducked source
target (approximately -55.5 to -63 dBFS RMS before final mastering), without
any speech-triggered gain changes. Preserve natural variations within the field
recordings. Fade ambience only at the start and finish of the whole episode.
Do NOT apply a dynamic loudness-normalization filter downstream, which could
reintroduce the swelling. Measure integrated loudness, then apply one fixed
gain to the entire stereo program, limited by a true-peak safety margin.
Target -16 LUFS integrated where peak limits allow, and a ceiling about
-2 dB true peak, encoded as 44.1 kHz stereo 128 kbps MP3.
No music; no artificial pitch correction; no synthetic weather.

**Six distinct source assignments for production:**

1. Original ezwa garden birds.
2. Berlin café, from within 0:10–7:50, with a different source start than later uses.
3. Rain softly striking a windowpane.
4. Small indoor fireplace.
5. New York Central Park near the distant children's playground.
6. Original credited English garden by philipquintonsound.

All six selected records are in `data/atmosphere-library.json`. Their source
files and recording-window boundaries must be checked during generation, and
source attribution must accompany the published metadata. Ambient level
must be re-evaluated by listening with the narration; a source's approval
is not blanket approval of an arbitrary mix.

**Verification gate:** Before replacing a published recording, verify all
six voice assignments, spoken text, full audio decoding, mastering, distinct
environments, licensing, file checksums, and feed consistency. Then listen
to representative episodes on a phone speaker, headphones, and a regular
speaker. Do not equate acoustic checks with attentive listening.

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
