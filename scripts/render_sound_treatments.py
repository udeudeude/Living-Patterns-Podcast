#!/usr/bin/env python3
"""Three full-length sound-design auditions using an existing published narration.

No new speech is synthesized and no new episode is revealed. Only low-energy
pauses are lengthened/shortened; the voice samples themselves are preserved.
The third mix adds a credited, public-domain field recording of rainfall.
"""
import hashlib
import html
import json
import subprocess
import tempfile
import urllib.request
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "2026-08-18-begin-with-the-place-that-already-works-remastered-title-first.mp3"
OUT = ROOT / "auditions" / "sound-treatments-remastered"
RAIN_URL = "https://upload.wikimedia.org/wikipedia/commons/3/3d/Rain.ogg"
RAIN_PAGE = "https://commons.wikimedia.org/wiki/File:Rain.ogg"
FS = 24000
HOP = FS // 50  # 20 milliseconds
OUT.mkdir(parents=True, exist_ok=True)


def run(*args, capture=False):
    return subprocess.run(
        list(args), check=True,
        stdout=subprocess.PIPE if capture else None,
        stderr=subprocess.PIPE if capture else None,
    )


def decode(path, seconds=None):
    args = ["ffmpeg", "-hide_banner", "-loglevel", "error",
            "-i", str(path)]
    if seconds:
        args += ["-t", str(seconds)]
    args += ["-ac", "1", "-ar", str(FS), "-f", "f32le", "pipe:1"]
    data = run(*args, capture=True).stdout
    return np.frombuffer(data, dtype="<f4").copy()


def save_mp3(path, wave):
    if wave.ndim != 2 or wave.shape[1] != 2:
        raise ValueError("Expected stereo floating-point audio")
    wave = np.clip(wave, -0.97, 0.97).astype("<f4")
    p = subprocess.Popen(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
         "-f", "f32le", "-ar", str(FS), "-ac", "2", "-i", "pipe:0",
         "-af", "loudnorm=I=-16:TP=-1.5:LRA=9",
         "-ar", "44100", "-ac", "2", "-codec:a", "libmp3lame",
         "-b:a", "96k", str(path)],
        stdin=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    _, err = p.communicate(wave.tobytes())
    if p.returncode:
        raise RuntimeError(f"Audio encoding failed: {err.decode(errors='replace')}")
    if path.stat().st_size < 650000:
        raise RuntimeError(f"Output unexpectedly small: {path}")


def energy_and_speech(y):
    usable = len(y) // HOP * HOP
    blocks = y[:usable].reshape(-1, HOP)
    rms = np.sqrt(np.mean(blocks * blocks, axis=1) + 1e-12)
    median = float(np.percentile(rms, 15))
    hi = float(np.percentile(rms, 93))
    threshold = max(0.007, median * 2.8, hi * 0.14)
    active = rms > threshold

    # Smooth over brief consonant and syllable gaps, not long rests.
    indexes = np.flatnonzero(active)
    groups = []
    if len(indexes):
        first = prev = int(indexes[0])
        for ix in indexes[1:]:
            ix = int(ix)
            if ix - prev <= 12:  # at most 0.24 s gap
                prev = ix
            else:
                if prev - first >= 9:  # at least 0.2 s of detected speech
                    groups.append((first * HOP, (prev + 1) * HOP))
                first = prev = ix
        if prev - first >= 9:
            groups.append((first * HOP, (prev + 1) * HOP))

    all_gaps = []
    for (_, end), (start, _) in zip(groups[:-1], groups[1:]):
        gap = (start - end) / FS
        if start < len(y) - 4 * FS:
            all_gaps.append((end, start, gap))
    # The approved remastered take may contain relatively short clause rests rather than
    # the provisional 1.35s / 4.5s editorial pause targets. Choose only
    # its longest unvoiced intervals, never cut spoken material or breaths.
    eligible = [p for p in all_gaps if p[2] >= .38 and p[0] > 3 * FS]
    eligible = sorted(sorted(eligible, key=lambda p:p[2], reverse=True)[:14],
                      key=lambda p:p[0])
    print(f"Detected speech regions={len(groups)}, selected pauses={len(eligible)}, "
          f"rms threshold={threshold:.4f}, largest available gaps="
          f"{[round(p[2], 2) for p in sorted(all_gaps, key=lambda p:p[2], reverse=True)[:16]]}",
          flush=True)
    if len(eligible) < 5:
        raise RuntimeError("Too few measured pauses to compare treatments safely")
    return eligible, threshold


def adjust_pauses(y, gaps, style):
    pieces = []
    cursor = 0
    changes = []
    fade = int(0.018 * FS)

    for index, (gap_start, gap_end, duration) in enumerate(gaps):
        if style == "close":
            adjustment = -min(1.25, max(0.0, duration * 0.60))
        elif style == "spacious":
            adjustment = min(0.95, 0.45 + duration * 0.27)
        elif style == "rain":
            # Rhythm is distinct from both the compressed and expanded variants.
            adjustment = max(-0.12, min(0.28, (duration - 1.3) * 0.14))
        else:
            raise ValueError(style)

        gap_s = gap_end - gap_start
        if adjustment < 0:
            removal = min(int(-adjustment * FS), gap_s - int(.32 * FS))
            if removal < int(.06 * FS):
                continue
            # Only alter the low-energy centre of each pause, away from words.
            cut_start = (gap_start + gap_end - removal) // 2
            cut_end = cut_start + removal
            # Crossfade the ends to eliminate a click in the room noise.
            cut_start = max(cursor + fade, cut_start)
            cut_end = min(len(y) - fade, cut_end)
            pieces.append(np.asarray(y[cursor:cut_start - fade]))
            left = y[cut_start - fade:cut_start + fade]
            right = y[cut_end - fade:cut_end + fade]
            if len(left) != 2 * fade or len(right) != 2 * fade:
                raise RuntimeError("Invalid crossfade around pause")
            weight = np.linspace(0, 1, 2 * fade, dtype=np.float32)
            pieces.append(left * (1 - weight) + right * weight)
            cursor = cut_end + fade
            changes.append(-removal / FS)
        else:
            addition = int(adjustment * FS)
            if addition < int(.06 * FS):
                continue
            midpoint = (gap_start + gap_end) // 2
            pieces.append(y[cursor:midpoint - fade])
            pieces.append(y[midpoint - fade:midpoint] *
                          np.linspace(1, 0, fade, dtype=np.float32))
            pieces.append(np.zeros(addition, dtype=np.float32))
            pieces.append(y[midpoint:midpoint + fade] *
                          np.linspace(0, 1, fade, dtype=np.float32))
            cursor = midpoint + fade
            changes.append(addition / FS)

    pieces.append(y[cursor:])
    result = np.concatenate(pieces).astype(np.float32)
    print(f"{style}: changed {len(changes)} pauses; duration change "
          f"{(len(result) - len(y))/FS:+.2f}s", flush=True)
    return result, changes


def get_rain(temp_dir):
    dest = Path(temp_dir) / "rain.ogg"
    request = urllib.request.Request(
        RAIN_URL, headers={"User-Agent": "LivingPatternsProduction/1.0 (audio attribution test)"}
    )
    with urllib.request.urlopen(request, timeout=45) as response:
        dest.write_bytes(response.read())
    if dest.stat().st_size < 100000:
        raise RuntimeError("Rain recording download was too small")
    raw = decode(dest)
    if len(raw) < FS * 8:
        raise RuntimeError("Rain recording too short")
    print(f"Public-domain rain source: {len(raw)/FS:.2f}s; "
          f"SHA-256={hashlib.sha256(dest.read_bytes()).hexdigest()}", flush=True)
    return raw


def loop_field(raw, size):
    # Overlap-add consecutive copies using 1.6 s crossfades.
    cross = int(1.6 * FS)
    step = len(raw) - cross
    if step <= FS:
        raise RuntimeError("Field recording cannot be looped with these settings")
    num = 2 + size // step
    out = np.zeros(size, dtype=np.float32)
    weights = np.zeros(size, dtype=np.float32)
    taper = np.ones(len(raw), dtype=np.float32)
    taper[:cross] = np.linspace(0.0, 1.0, cross, dtype=np.float32)
    taper[-cross:] = np.linspace(1.0, 0.0, cross, dtype=np.float32)
    for i in range(num):
        start = i * step
        if start >= size:
            break
        stop = min(size, start + len(raw))
        window = taper[:stop-start].copy()
        if i == 0:
            window[:min(cross, len(window))] = 1.0
        out[start:stop] += raw[:stop-start] * window
        weights[start:stop] += window
    valid = weights > .001
    out[valid] /= weights[valid]
    if not np.all(valid[:size - cross]):
        raise RuntimeError("Field recording loop has a silent hole")
    return out


def rain_mix(voice, rain):
    n = len(voice)
    # Envelope follows the *voice*, not the clock. Rain emerges in rests.
    size = int(np.ceil(n / HOP))
    chunks = np.pad(voice, (0, size * HOP - n)).reshape(-1, HOP)
    rms = np.sqrt(np.mean(chunks**2, axis=1) + 1e-12)
    threshold = max(0.009, float(np.percentile(rms, 93)) * .12)
    activity = np.clip((rms - threshold) / (.03 + threshold), 0, 1)
    activity = np.convolve(activity, np.ones(19, dtype=np.float32)/19, mode="same")
    activity = np.clip(activity, 0, 1)
    # Target ambience approximately -38 dBFS in rests, -50 dBFS under speech.
    target = .0095 - .0071 * activity
    target = np.repeat(target, HOP)[:n]
    rain = rain[:n]
    rain_rms = float(np.sqrt(np.mean(rain**2)))
    if rain_rms < .0001:
        raise RuntimeError("Rain recording has no usable signal")
    scaled = rain * (target / rain_rms)
    # Gentle stereo width, centered narration.
    delayed = np.concatenate((np.zeros(int(.023*FS), dtype=np.float32), scaled))[:n]
    left = voice + scaled * .96
    right = voice + delayed * .96
    mix = np.stack((left,right),axis=1)
    print(f"Rain rms={rain_rms:.4f}, mixed atmosphere rms="
          f"{np.sqrt(np.mean(scaled**2)):.4f}; ducking active", flush=True)
    return mix


def main():
    if not SOURCE.exists():
        raise RuntimeError(f"Published source missing: {SOURCE}")
    base = decode(SOURCE)
    if not 120 < len(base)/FS < 132:
        raise RuntimeError(f"Episode source duration changed: {len(base)/FS:.2f}s")
    gaps, threshold = energy_and_speech(base)
    results = []
    choices = [
        ("01-intimate", "close", "Intimate", "Tighter pauses, using the already-approved remastered voice and its original subtle garden atmosphere."),
        ("02-spacious", "spacious", "Spacious", "Longer intentional rests, retaining the same remastered voice and existing garden ambience."),
        ("03-rain-at-the-window", "rain", "Rain at the window",
         "Measured rests and quiet real rainfall over the original gentle garden ambience, dynamically lowered beneath the approved narration."),
    ]
    with tempfile.TemporaryDirectory() as temp:
        field = get_rain(temp)
        for filename, style, label, description in choices:
            speech, changes = adjust_pauses(base, gaps, style)
            if style == "rain":
                # Keep a short post-narration rain tail without changing the words.
                tail = int(2.4*FS)
                padded = np.concatenate([speech, np.zeros(tail, dtype=np.float32)])
                rain = loop_field(field, len(padded))
                audio = rain_mix(padded, rain)
                fade_samples = int(FS * 1.7)
                audio[-fade_samples:] *= np.linspace(1, 0, fade_samples, dtype=np.float32)[:,None]
            else:
                audio = np.stack([speech, speech], axis=1)
                # Very short sound boundary fade to avoid a digital snap.
                fade_samples = int(.06*FS)
                audio[:fade_samples] *= np.linspace(0, 1, fade_samples, dtype=np.float32)[:,None]
            output = OUT / f"{filename}.mp3"
            save_mp3(output, audio)
            results.append({
                "filename":output.name,"label":label,"description":description,
                "seconds":round(len(audio)/FS,2),"edited_pauses":len(changes),
                "total_pause_change_seconds":round(sum(changes),2),
                "size_bytes":output.stat().st_size,
            })

    if not results[0]["seconds"] + 5 < results[1]["seconds"]:
        raise RuntimeError("The close and spacious mixes do not differ enough in audible timing")
    if not all(x["size_bytes"] > 650000 for x in results):
        raise RuntimeError("A listening sample failed file validation")

    cards = "".join(
        f'<article><h2>{html.escape(x["label"])}</h2>'
        f'<p>{html.escape(x["description"])}</p>'
        f'<audio controls preload="none" src="{html.escape(x["filename"])}"></audio>'
        f'<p class="details">{x["seconds"]:.1f} seconds · '
        f'{x["edited_pauses"]} pauses adjusted</p></article>'
        for x in results
    )
    page = """<!doctype html><html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<title>Living Patterns · Three sound treatments</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#eee9dc;color:#22372d;font-family:system-ui,sans-serif}
main{max-width:850px;margin:auto;padding:34px clamp(18px,5vw,56px) 70px}
h1,h2{font-family:Georgia,serif;font-weight:400}
h1{font-size:clamp(2rem,5vw,3.3rem);line-height:1.1}
h2{font-size:1.65rem;margin:0}
p{line-height:1.55}article{background:#fffdf7;padding:24px;margin:18px 0;border:1px solid #22372d36}
audio{width:100%;display:block;margin-top:20px}
.details,.small{font-size:.84rem;color:#526558}.eyebrow{font-size:.8rem;color:#79533e;letter-spacing:.1em;text-transform:uppercase}
a{color:inherit}
</style></head><body><main>
<p class="eyebrow">Unlisted listening room · Sound-design test</p>
<h1>Three ways to hear the same reflection</h1>
<p><strong>Begin with the place that already works</strong>, episode 1. The exact approved remastered narration and
the same complete spoken words in all three recordings. These are full-length
sound treatments, not new episodes.</p>
<p>Compare the space between ideas, the degree of intimacy, and whether the
environment feels meaningful or intrudes on your attention. The original garden ambience is embedded in the remastered episode and remains in every mix. Headphones may
make the differences clearer. The podcast itself is unchanged.</p>
""" + cards + """
<footer>
<p class="small">The rain in treatment 3 is a real field recording by
<a href="https://commons.wikimedia.org/wiki/File:Rain.ogg">ジダネ, “Rain”</a>
(Wikimedia Commons, public domain). It has been looped, mixed and dynamically
lowered under the narration. No music or synthetic voices were added.</p>
<p class="small">A/B listening note: compare the first minute, then the final
thirty seconds of each. The same mastering loudness target was used.</p>
</footer></main></body></html>"""
    (OUT / "index.html").write_text(page, encoding="utf-8")
    (OUT / "manifest.json").write_text(json.dumps({
        "source":SOURCE.name,
        "source_sha256":hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
        "voice_provenance":"Episode 1 published remastered title-first master; no speech resynthesis",
        "field_recording":RAIN_PAGE,
        "license":"public domain","artist":"ジダネ",
        "results":results}, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(results, indent=2), flush=True)


if __name__ == "__main__":
    main()
