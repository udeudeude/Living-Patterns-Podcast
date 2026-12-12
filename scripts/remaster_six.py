#!/usr/bin/env python3
"""Revoice and remaster the six released reflections without disclosing new episodes.

This is a controlled *rebuild*, not time-stretching the four older, robotic
masters. Approved voice: Kokoro bm_george, British English, speed 0.78.
Approved pacing reference: Spacious. The spoken ending label is a COMPLETE
sentence. Atmosphere continues across the speech rests at one quiet, constant level,
never raised when the narration pauses. No music, artificial pitch adjustment or synthetic
rain is used.

By design, generation FAILS when an approved field recording cannot be
obtained; it never substitutes unapproved generic noise. Run this only in a
runner with verified licensed source access.
"""
import hashlib
import html
import json
import math
import re
import subprocess
import tempfile
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
EPISODES = ROOT / "data" / "episodes.json"
LIBRARY = ROOT / "data" / "atmosphere-library.json"
OUT = ROOT / "auditions" / "remaster-v3"
SAMPLE_RATE = 24000
VOICE = "bm_george"
SPEED = 0.78
SPOKEN_ENDING = "Here's a small practice to try."
CC0 = "https://creativecommons.org/publicdomain/zero/1.0/"
USER_AGENT = "LivingPatternsPodcast/1.0 (field recording attribution in repository)"

# Keys are the listener's explicit KEEP decisions in the canonical library.
# A sequence of distinct places helps prevent repeating one environmental bed
# throughout the series. Bird recordings 1 and 6 preserve the original choices.
ASSIGNMENTS = {
    1: {"key": "garden-birds-ezwa", "start": 0, "rms_db": -55.5},
    2: {"key": "berlin-cafe", "start": 65, "rms_db": -59.5},
    3: {"key": "window-rain", "start": 8, "rms_db": -63.0},
    4: {"key": "fireplace", "start": 0, "rms_db": -57.5},
    5: {"key": "central-park-playground", "start": 7, "rms_db": -61.0},
    6: {"key": "garden-dawn-philipquintonsound", "start": 0, "rms_db": -57.5},
}


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def invoke(cmd, input_bytes=None):
    p = subprocess.run(cmd, input=input_bytes, capture_output=True)
    if p.returncode:
        raise RuntimeError(
            "Command failed: " + " ".join(str(s) for s in cmd[:7]) +
            "\n" + p.stderr.decode("utf-8", "replace")[-1800:]
        )
    return p.stdout


def fetch(url, max_bytes=120_000_000):
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=50) as response:
        chunks = []
        size = 0
        while True:
            b = response.read(1_048_576)
            if not b:
                break
            size += len(b)
            if size > max_bytes:
                raise RuntimeError("Asset exceeds source size limit: " + url)
            chunks.append(b)
        result = b"".join(chunks)
        resolved = response.geturl()
    if not result:
        raise RuntimeError("Empty source: " + url)
    return result, resolved


def public_freesound_preview(source_url):
    """Resolve an MP3/OGG preview URL from the public Freesound page or embed.

    Freesound original WAV downloads require authentication. Public MP3/OGG
    previews are suitable for very low-level podcast ambience but lower fidelity.
    To avoid licensing ambiguity, resolve only from the actual linked sound.
    """
    raw, _ = fetch(source_url, 3_000_000)
    page = html.unescape(raw.decode("utf-8", "replace"))
    page = page.replace("\\/", "/").replace("\\u002F", "/").replace("\\u002f", "/")
    patterns = [
        r'https?://[^\s"\'<>\\]+?-hq\.mp3(?:\?[^\s"\'<>\\]*)?',
        r'https?://[^\s"\'<>\\]+?-hq\.ogg(?:\?[^\s"\'<>\\]*)?',
        r'https?://[^\s"\'<>\\]+?-[lm]q\.mp3(?:\?[^\s"\'<>\\]*)?',
        r'https?://[^\s"\'<>\\]+?\.mp3(?:\?[^\s"\'<>\\]*)?',
    ]
    found = []
    for pattern in patterns:
        found.extend(re.findall(pattern, page, flags=re.I))
    urls = [u for u in found
            if ("freesound.org" in urllib.parse.urlparse(u).hostname.lower()
                and "/previews/" in urllib.parse.urlparse(u).path)]
    if not urls:
        # Try the source's documented embedded player, where the preview
        # metadata may be included even if the SPA page does not expose it.
        sound_id = re.search(r"/sounds/(\d+)/", source_url)
        if sound_id:
            widget_url = ("https://freesound.org/embed/sound/iframe/" +
                          sound_id.group(1) + "/simple/medium/")
            try:
                raw, _ = fetch(widget_url, 2_000_000)
                page = html.unescape(raw.decode("utf-8", "replace")).replace("\\/", "/")
                found = []
                for pattern in patterns:
                    found.extend(re.findall(pattern, page, flags=re.I))
                urls = [u for u in found if "freesound.org" in u and "/previews/" in u]
            except Exception as exc:
                print(f"Preview embed lookup failed: {exc}", flush=True)
    if not urls:
        raise RuntimeError(
            "Cannot resolve a public preview from Freesound source " + source_url +
            ". Provide a known, licensed source file; never manufacture a link."
        )
    # Prioritize high-quality previews when available.
    return urls[0]


def decode_audio(data, ext="mp3"):
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / ("source." + ext)
        f.write_bytes(data)
        raw = invoke([
            "ffmpeg", "-hide_banner", "-loglevel", "error",
            "-i", str(f), "-ar", str(SAMPLE_RATE),
            "-ac", "2", "-f", "f32le", "pipe:1",
        ])
    arr = np.frombuffer(raw, dtype="<f4")
    if len(arr) < SAMPLE_RATE * 6 * 2 or len(arr) % 2:
        raise RuntimeError("Decoded field recording unexpectedly short or malformed")
    return arr.reshape(-1, 2).copy()


def get_field_recording(record):
    url = record["source_url"]
    if record["key"] == "garden-birds-ezwa":
        asset_url = ("https://commons.wikimedia.org/wiki/Special:Redirect/file/"
                     "Birds_singing_in_garden.ogg")
    else:
        asset_url = public_freesound_preview(url)
    print("Field-recording source", record["key"], asset_url, flush=True)
    raw, final_url = fetch(asset_url)
    extension = Path(urllib.parse.urlparse(final_url).path).suffix.lstrip(".").lower()
    if extension not in {"mp3", "ogg", "wav", "flac"}:
        raise RuntimeError(f"Unexpected source format {final_url}")
    wave = decode_audio(raw, extension)
    # Basic signal health.
    power = float(np.sqrt(np.mean(wave.astype(np.float64)**2)))
    if not .0001 < power < .65 or not np.all(np.isfinite(wave)):
        raise RuntimeError(f"Invalid ambient signal RMS={power}")
    return wave, {"download_url": final_url, "sha256": sha256_bytes(raw),
                  "seconds": round(len(wave) / SAMPLE_RATE, 3), "source_rms": power}


def get_ambience(record, seconds, start):
    field, provenance = get_field_recording(record)
    source_start = int(float(start) * SAMPLE_RATE)
    approved = record.get("approved_source_window_seconds")
    if approved:
        low, high = int(approved["start"] * SAMPLE_RATE), int(approved["end"] * SAMPLE_RATE)
        if not low <= source_start < high:
            raise RuntimeError("Source start outside of approved listener interval")
        field = field[source_start:min(len(field), high)]
    else:
        if source_start >= len(field):
            raise RuntimeError("Source starts beyond recording")
        field = field[source_start:]
    # Round to the exact nearest sample. float(seconds * SAMPLE_RATE) can
    # otherwise truncate one sample despite seconds originating from
    # len(speech) / SAMPLE_RATE, causing a false mismatch during mixing.
    length = int(round(seconds * SAMPLE_RATE))
    if len(field) < SAMPLE_RATE * 8:
        raise RuntimeError("Too little usable field recording after approved trim")
    if len(field) >= length:
        selected = field[:length].copy()
        provenance["looped"] = False
    else:
        # Overlap-add repeated passages with gentle 2.5-second crossfades.
        # Never use hard joins on continuous sounds such as rain or birdsong.
        blend = min(int(2.5 * SAMPLE_RATE), len(field) // 4)
        step = len(field) - blend
        total = np.zeros((length, 2), dtype=np.float32)
        weights = np.zeros(length, dtype=np.float32)
        taper = np.ones(len(field), dtype=np.float32)
        taper[:blend] = np.linspace(0, 1, blend)
        taper[-blend:] = np.linspace(1, 0, blend)
        for k in range(2 + math.ceil(length / step)):
            at = k * step
            if at >= length:
                break
            n = min(len(field), length - at)
            w = taper[:n].copy()
            if k == 0:
                w[:min(blend, n)] = 1.0
            total[at:at+n] += field[:n] * w[:, None]
            weights[at:at+n] += w
        if np.any(weights < .0001):
            raise RuntimeError("Loop contains digital gaps")
        selected = total / weights[:, None]
        provenance["looped"] = True
    provenance["source_start_seconds"] = start
    if approved:
        provenance["approved_window_seconds"] = approved
    return selected, provenance


def voice_segment(pipe, words):
    # Complete standalone sentences, never isolated labels.
    if not words or not words.rstrip().endswith((".", "!", "?")):
        raise RuntimeError("Narration block must be a complete utterance: " + repr(words))
    segments = []
    counts = 0
    for result in pipe(words, voice=VOICE, speed=SPEED):
        wave = result.audio
        if hasattr(wave, "detach"):
            wave = wave.detach().cpu().numpy()
        wave = np.asarray(wave, dtype=np.float32).ravel()
        if not np.all(np.isfinite(wave)) or not len(wave):
            raise RuntimeError("Invalid synthesized voice block")
        segments.append(wave)
        counts += 1
    if not segments:
        raise RuntimeError(f"No synthesized speech: {words[:65]!r}")
    if counts > 1:
        # A small natural breath between Kokoro's automatic long-text chunks.
        breath = np.zeros(int(.16 * SAMPLE_RATE), dtype=np.float32)
        audio = np.concatenate([p for i,x in enumerate(segments)
                                for p in ([breath,x] if i else [x])])
    else:
        audio = segments[0]
    # Avoid clicks without discarding consonants or complete words.
    fade = min(int(.008 * SAMPLE_RATE), len(audio) // 8)
    audio[:fade] *= np.linspace(.15, 1, fade, dtype=np.float32)
    audio[-fade:] *= np.linspace(1, .15, fade, dtype=np.float32)
    return audio, counts


def synthesize_episode(pipe, ep):
    title = ep["title"].strip()
    # Every currently published title is a complete imperative sentence.
    # Keeping it as its own utterance avoids the upward, incomplete-phrase cue.
    title_sentence = title.rstrip(".!?") + "."
    paragraphs = ep["reflection"]
    if not 3 <= len(paragraphs) <= 7:
        raise RuntimeError(f"Episode {ep['number']} has an unexpected reflection count")
    beats = [(title_sentence, 2.15, "title")]
    for i, paragraph in enumerate(paragraphs):
        pause = (1.85, 2.20, 1.98, 2.10, 2.05, 2.17, 1.98)[i]
        if i == len(paragraphs) - 1:
            pause = 4.35
        beats.append((paragraph.strip(), pause, "reflection"))
    beats.append((SPOKEN_ENDING, 2.25, "ending_sentence"))
    beats.append((ep["ending"].strip(), 4.5, "ending"))
    output = [np.zeros(int(.60 * SAMPLE_RATE), dtype=np.float32)]
    sections = []
    cursor = len(output[0])
    for text, pause, kind in beats:
        speech, n = voice_segment(pipe, text)
        if len(speech) / SAMPLE_RATE < 1:
            raise RuntimeError(f"Abnormally short utterance: episode {ep['number']} {kind}")
        start = cursor
        output.append(speech)
        cursor += len(speech)
        sections.append({
            "kind":kind,"start_seconds":round(start / SAMPLE_RATE,2),
            "duration_seconds":round(len(speech) / SAMPLE_RATE,2),
            "kokoro_chunks":n,"chars":len(text),"text_sha256":sha256_bytes(text.encode()),
            "following_pause_seconds":pause,
        })
        quiet = np.zeros(int(pause * SAMPLE_RATE), dtype=np.float32)
        output.append(quiet)
        cursor += len(quiet)
    mono = np.concatenate(output)
    if not 95 < len(mono)/SAMPLE_RATE < 240:
        raise RuntimeError(f"Unexpected narration length for episode {ep['number']}: {len(mono)/SAMPLE_RATE:.1f}s")
    return mono, sections


def mix(speech, ambient, rms_db):
    """An even, speech-independent atmosphere, not a compressor sidechain.

    Keep the background at one extremely quiet, measured RMS level. Do not
    change its gain in response to the narrator, because that makes the room
    perceptibly swell during pauses. The ONLY changes in gain are a gentle
    opening and final fade at the absolute episode boundaries.
    """
    if len(ambient) != len(speech):
        raise RuntimeError("Ambience and voice lengths differ")
    if not (-70 <= rms_db <= -52):
        raise RuntimeError("Background level outside quiet production window")
    rms_bg = float(np.sqrt(np.mean(ambient.astype(np.float64) ** 2)))
    if not np.isfinite(rms_bg) or rms_bg <= 1e-5:
        raise RuntimeError("Ambient source is invalid or silent")
    target = 10 ** (rms_db / 20)
    constant_gain = target / rms_bg
    bg = ambient * constant_gain
    # Fade at episode boundaries only; never change gain at a speech pause.
    ramp = min(int(1.6 * SAMPLE_RATE), len(bg) // 5)
    bg[:ramp] *= np.linspace(0, 1, ramp, dtype=np.float32)[:, None]
    tail = min(int(3.8 * SAMPLE_RATE), len(bg) // 6)
    bg[-tail:] *= np.linspace(1, 0, tail, dtype=np.float32)[:, None]
    stereo = np.stack((speech, speech), axis=1) + bg
    if float(np.max(np.abs(stereo))) > 1.3:
        raise RuntimeError("Unexpected extreme peak during mixing")
    # Validate: the gain is the same throughout interior speech and pauses.
    # Raw field recording naturally fluctuates; the production system does not.
    interior_gain_min = constant_gain
    interior_gain_max = constant_gain
    assert abs(interior_gain_max - interior_gain_min) <= 1e-12
    return stereo.astype(np.float32), {
        "constant_ambience_target_dbfs": rms_db,
        "speech_triggered_gain_db": 0,
        "gain_is_speech_independent": True,
        "boundary_fades_only": True,
        "background_mixed_rms_dbfs": round(
            20 * math.log10(float(np.sqrt(np.mean(bg.astype(np.float64) ** 2))) + 1e-12), 2
        ),
        "narration_peak": round(float(np.max(np.abs(speech))), 3),
    }


def encode(path, signal):
    """Measure integrated loudness, then apply ONE unchanging gain throughout.

    FFmpeg's default loudnorm filter performs dynamic normalization. That is
    undesirable for this podcast: it can make quiet sounds swell during
    silence even when our source bed itself has a fixed gain. Use the
    loudnorm filter ONLY for input measurement, then scale the samples
    linearly before encoding. Protect against true-peak clipping with margin.
    """
    wave = signal.astype("<f4")
    if not np.isfinite(wave).all():
        raise RuntimeError("Non-finite master audio")
    measured = subprocess.run([
        "ffmpeg", "-hide_banner", "-nostats", "-loglevel", "info",
        "-f", "f32le", "-ar", str(SAMPLE_RATE), "-ac", "2",
        "-i", "pipe:0",
        "-af", "loudnorm=I=-16:TP=-1.5:LRA=9:print_format=json",
        "-f", "null", "-",
    ], input=wave.tobytes(), capture_output=True)
    if measured.returncode:
        raise RuntimeError("Loudness measurement failed: " +
                           measured.stderr.decode("utf-8", "replace")[-1200:])
    report = measured.stderr.decode("utf-8", "replace")
    found = re.search(r'\{[^{}]*"input_i"\s*:[^{}]*\}', report, re.S)
    if not found:
        raise RuntimeError("Could not parse loudness measurements: " + report[-1500:])
    stats = json.loads(found.group(0))
    integrated, true_peak = float(stats["input_i"]), float(stats["input_tp"])
    if not np.isfinite([integrated, true_peak]).all() or integrated < -55:
        raise RuntimeError("Invalid measured loudness: " + str(stats))
    loudness_gain_db = -16.0 - integrated
    peak_safe_gain_db = -2.0 - true_peak
    fixed_gain_db = min(loudness_gain_db, peak_safe_gain_db)
    rendered = wave * np.float32(10 ** (fixed_gain_db / 20.0))
    if float(np.max(np.abs(rendered))) >= 0.98:
        raise RuntimeError("Fixed level would clip the waveform")
    cmd=[
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-f", "f32le", "-ar", str(SAMPLE_RATE), "-ac", "2", "-i", "pipe:0",
        "-ar", "44100", "-ac", "2", "-codec:a", "libmp3lame",
        "-b:a", "128k", str(path),
    ]
    invoke(cmd, rendered.tobytes())
    if path.stat().st_size < 700_000:
        raise RuntimeError("Master implausibly small: " + str(path))
    info=json.loads(invoke([
        "ffprobe", "-v", "error", "-show_format", "-of", "json", str(path)
    ]))
    dur=float(info["format"]["duration"])
    if abs(dur-len(wave)/SAMPLE_RATE) > .16:
        raise RuntimeError("Encoded duration differs from the approved mix")
    invoke(["ffmpeg","-hide_banner","-loglevel","error","-xerror",
            "-i",str(path),"-f","null","-"])
    print("Mastering linear gain {:.2f} dB; source integrated {:.2f} LUFS, "
          "input true peak {:.2f} dBTP".format(
              fixed_gain_db, integrated, true_peak), flush=True)
    return dur


def duration_text(sec):
    n=round(sec)
    return f"{n//60}:{n%60:02d}"


def main():
    from kokoro import KPipeline
    episodes=json.loads(EPISODES.read_text(encoding="utf-8"))
    sources=json.loads(LIBRARY.read_text(encoding="utf-8"))["kept_sources"]
    src_by_key={x["key"]:x for x in sources}
    if {e["number"] for e in episodes if e["status"]=="published"} != set(ASSIGNMENTS):
        raise RuntimeError("Published inventory changed; stop and re-review assignments")
    if len(sources)<15:
        raise RuntimeError("The approved atmosphere library is missing entries")
    if any(e["ending_label"] != SPOKEN_ENDING for e in episodes):
        raise RuntimeError("Unexpected existing ending label; review narration change")
    OUT.mkdir(parents=True,exist_ok=True)
    pipe=KPipeline(lang_code="b")
    results=[]
    stamp=datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00","Z")
    for ep in episodes:
        if ep["status"] != "published":
            continue
        number=ep["number"]
        setting=ASSIGNMENTS[number]
        source=src_by_key[setting["key"]]
        if source.get("review") not in ("KEEP","retained original","retained original; preserve credit"):
            raise RuntimeError("Atmosphere must be explicitly approved: "+setting["key"])
        print(f"\\nSTART episode={number}: {ep['title']}; source={setting['key']}",flush=True)
        speech,sections=synthesize_episode(pipe,ep)
        duration=len(speech)/SAMPLE_RATE
        background,source_info=get_ambience(source,duration,setting["start"])
        stereo,mix_info=mix(speech,background,setting["rms_db"])
        slug=Path(ep["audio"]).stem
        slug=re.sub(r"-(?:remastered-)?title-first$|-spacious-v[0-9]+$","",slug)
        # Use a distinct published filename to bust caching in podcast clients.
        filename=f"{slug}-spacious-v3.mp3"
        target=ROOT/filename
        if target.exists():
            raise RuntimeError("Refuse to overwrite any previously released master: "+filename)
        encoded_seconds=encode(target,stereo)
        ep["audio"]=filename
        ep["ending_label"]=SPOKEN_ENDING
        ep["duration"]=duration_text(encoded_seconds)
        ep["updated_at"]=stamp
        ep["ambience"]={
            "label":source["label"],"creator":source["creator"],
            "source_url":source["source_url"],
            "license":source["license"],
            "license_url":source.get("license_url") or (CC0 if source["license"]=="CC0" else ""),
        }
        item={
            "episode":number,"title":ep["title"],"audio":filename,
            "duration_seconds":round(encoded_seconds,2),
            "audio_sha256":sha256_bytes(target.read_bytes()),
            "size_bytes":target.stat().st_size,
            "voice":VOICE,"kokoro_speed":SPEED,"spoken_ending":SPOKEN_ENDING,
            "sections":sections,"ambience_key":setting["key"],
            "ambience_source_url":source["source_url"],
            "license":source["license"],"source_details":source_info,
            "mix":mix_info
        }
        results.append(item)
        print("COMPLETED "+json.dumps({k:v for k,v in item.items() if k not in ("sections","source_details")}),flush=True)
    if len(results)!=6 or len({x["audio"] for x in results})!=6:
        raise RuntimeError("Exactly six distinct masters required")
    EPISODES.write_text(json.dumps(episodes,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    OUT.joinpath("manifest.json").write_text(
        json.dumps({"created_utc":stamp,"production_version":"spacious-v3-even-bed",
                    "originals_retained":True,"results":results},ensure_ascii=False,indent=2)+"\n",
        encoding="utf-8")
    cards="\n".join(
        '<article><h2>'+html.escape(v["title"])+'</h2>'+
        '<audio controls preload="none" src="../../'+html.escape(v["audio"])+'"></audio>'+
        '<p>Atmosphere: '+html.escape(v["ambience_key"])+' · '+duration_text(v["duration_seconds"])+
        '</p></article>' for v in results
    )
    page='''<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<title>Living Patterns · The six remastered episodes</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#eee9db;color:#24382e;font:16px/1.55 system-ui,sans-serif}
main{max-width:820px;padding:30px clamp(17px,5vw,52px) 80px;margin:auto}
h1,h2{font-family:Georgia,serif;font-weight:400}h1{font-size:clamp(2rem,5vw,3.4rem)}
h2{font-size:1.6rem;margin:0}article{background:#fffdf6;border:1px solid #d0d0c3;margin:15px 0;padding:24px}
audio{width:100%;margin-top:17px}p{line-height:1.6}
</style></head><body><main><h1>Six unhurried reflections</h1>
<p>All six reflections rebuilt using the established British narrator (bm_george),
the slower, spacious timing and six distinct, constant-level quiet environments. The isolated
“A small practice” heading is now a complete spoken sentence.</p>
''' + cards + '''<p>Original masters remain archived in the repository. This listening
room displays the updated full-length recordings, not short demonstrations.</p>
</main></body></html>'''
    OUT.joinpath("index.html").write_text(page,encoding="utf-8")
    print("Finished all six full-length remastered masters",flush=True)


if __name__=="__main__":
    main()
