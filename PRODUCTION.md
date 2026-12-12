# Living Patterns production specification

This document is the production lock for the podcast. Change it deliberately, not incidentally.

## Current sonic baseline

The narrator is the approved Kokoro `bm_george` voice and is not open for voice auditions. The title-first opening is approved by listening. Other sonic parameters remain provisional until the pilot episodes are reviewed.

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
- MP3: 44.1 kHz, stereo, 96 kbps
- Music: none by default

The ambience bed must remain at the same fixed low gain during speech and during pauses. **Do not duck or otherwise key ambience to speech**: the listener heard the 12 dB release of the previous version as an objectionable surge between sentences. A natural field recording can vary organically, but its playback gain must not rise at the end of an utterance.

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
and `speed=0.78` (slowed in response to the December 12 listener report). Episodes 3–6 must be **revoiced from the canonical script**;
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

**Mix (corrected December 12):** the field-recording bed is genuinely present
through every speech pause, **at exactly the same gain as beneath the
narration**. No speech-triggered ducking, gain rise, or automatic room-tone
swell. The fixed source-bed target is approximately **-60 dBFS RMS** across
all six environments, significantly quieter than the first Spacious release;
only opening and final fades are permitted. The listener explicitly
identified the previous 12 dB ducking as a problem. Aim for -16 LUFS
integrated and a -1.5 dB true-peak ceiling, encoded as 44.1 kHz stereo
128 kbps MP3.
No music; no artificial pitch correction; no broadband synthetic weather.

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

## December 12 listener corrections to the released Spacious masters

The listener heard the atmosphere grow louder when the narrator stopped
speaking. Inspection of `scripts/remaster_six.py` confirmed that the previous
mix **did** apply speech-dependent 12 dB ducking. This was not a mistaken
impression. Never key environmental gain to voice activity again.

The listener also found the speech itself too fast, despite approval of the
Spacious *pause treatment*. Revoice the narration at Kokoro speed **0.78**
instead of 0.88, preserving the approved `bm_george` voice and thoughtful
structural pauses. Slowing the voice and adjusting silences are distinct
decisions; do not simply insert more gaps while retaining hurried speech.

Publish revised files under new `-spacious-v3.mp3` names to bypass cached
podcast downloads, retain original masters, verify six new enclosures and
original licenses, and confirm the existing cover does not change.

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
