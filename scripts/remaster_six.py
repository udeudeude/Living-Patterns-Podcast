#!/usr/bin/env python3
"""Revoice and remaster the six released reflections without disclosing new episodes.

This is a controlled *rebuild*, not time-stretching the four older, robotic
masters. Approved voice: Kokoro bm_george, British English, speed 0.78.
Approved pacing reference: Spacious. The spoken ending label is a COMPLETE
sentence. Atmosphere stays at exactly the same very quiet level during
speech and pauses. No music, artificial pitch adjustment or synthetic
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
from pronunciation import prepare_phonemes

ROOT = Path(__file__).resolve().parents[1]
EPISODES = ROOT / "data" / "episodes.json"
LIBRARY = ROOT / "data" / "atmosphere-library.json"
OUT = ROOT / "auditions" / "remaster-v4"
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
    1: {"key": "garden-birds-ezwa", "start": 0, "rms_db": -45.5},
    2: {"key": "berlin-cafe", "start": 65, "rms_db": -44.5},
    3: {"key": "window-rain", "start": 8, "rms_db": -51.0},
    4: {"key": "fireplace", "start": 0, "rms_db": -45.5},
    5: {"key": "central-park-playground", "start": 7, "rms_db": -46.0},
    6: {"key": "garden-dawn-philipquintonsound", "start": 0, "rms_db": -45.5},
}

# Pause score per sentence, with a distinct longer final rest after each
# paragraph. These are editorial choices, not punctuation-derived durations.
# Final paragraph rests leave time to absorb the essay before its invitation.
THOUGHT_PAUSES = {
    1: [
        [1.15, 1.30, 0.90, 1.20, 1.00, 3.70],
        [1.30, 0.90, 1.20, 1.00, 3.90],
        [0.90, 1.20, 1.00, 1.15, 3.70],
        [1.20, 1.00, 1.15, 5.50],
    ],
    2: [
        [1.30, 0.90, 1.20, 3.70],
        [0.90, 1.20, 1.00, 1.15, 3.90],
        [1.20, 1.00, 1.15, 1.30, 3.70],
        [1.00, 1.15, 1.30, 5.50],
    ],
    3: [
        [0.90, 1.20, 1.00, 1.15, 3.70],
        [1.20, 1.00, 1.15, 3.90],
        [1.00, 1.15, 1.30, 0.90, 1.20, 3.70],
        [1.15, 1.30, 0.90, 5.50],
    ],
    4: [
        [1.20, 1.00, 1.15, 3.70],
        [1.00, 1.15, 1.30, 3.90],
        [1.15, 1.30, 0.90, 1.20, 3.70],
        [1.30, 0.90, 1.20, 5.50],
    ],
    5: [
        [1.00, 1.15, 1.30, 0.90, 3.70],
        [1.15, 1.30, 0.90, 1.20, 1.00, 3.90],
        [1.30, 0.90, 1.20, 1.00, 3.70],
        [0.90, 5.50],
    ],
    6: [
        [1.15, 1.30, 0.90, 1.20, 1.00, 1.15, 1.30, 3.70],
        [1.30, 0.90, 1.20, 1.00, 3.90],
        [0.90, 1.20, 1.00, 3.70],
        [1.20, 1.00, 5.50],
    ],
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


def get_ambience(record, sample_count, start):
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
    length = int(sample_count)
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


def voice_segment(pipe, words, phoneme_tokens=None):
    # Complete standalone sentences, never isolated labels.
    if not words or not words.rstrip().endswith((".", "!", "?")):
        raise RuntimeError("Narration block must be a complete utterance: " + repr(words))
    segments = []
    counts = 0
    generator = (pipe.generate_from_tokens(phoneme_tokens, voice=VOICE, speed=SPEED)
                 if phoneme_tokens is not None else pipe(words, voice=VOICE, speed=SPEED))
    for result in generator:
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


def synthesize_episode(pipe, ep, approved_pronunciation_ids=()):
    title = ep["title"].strip()
    # Every currently published title is a complete imperative sentence.
    # Keeping it as its own utterance avoids the upward, incomplete-phrase cue.
    title_sentence = title.rstrip(".!?") + "."
    paragraphs = ep["reflection"]
    if not 3 <= len(paragraphs) <= 7:
        raise RuntimeError(f"Episode {ep['number']} has an unexpected reflection count")
    beats = [(title_sentence, 2.8, "title")]
    # Explicitly scored contemplative delivery. Longer paragraph rests mark
    # conceptual transitions; sentence rests distinguish related statements
    # from changes in perspective. Avoid a uniform timer across the essay.
    # The entries are seconds AFTER each sentence, by episode and paragraph.
    for i, paragraph in enumerate(paragraphs):
        sentences = re.split(r"(?<=[.!?])\s+(?=[A-Z])", paragraph.strip())
        if not sentences or " ".join(sentences) != paragraph.strip():
            raise RuntimeError("Sentence segmentation changed the approved script")
        if not all(x.endswith((".", "!", "?")) for x in sentences):
            raise RuntimeError(f"Unfinished sentence in episode {ep['number']} paragraph {i+1}")
        scores = THOUGHT_PAUSES[ep["number"]][i]
        if len(scores) != len(sentences):
            raise RuntimeError(f"Pause score does not match episode {ep['number']} paragraph {i+1}")
        for sentence, pause in zip(sentences, scores):
            beats.append((sentence, pause, "reflection"))
    beats.append((SPOKEN_ENDING, 2.25, "ending_sentence"))
    beats.append((ep["ending"].strip(), 4.5, "ending"))
    output = [np.zeros(int(.60 * SAMPLE_RATE), dtype=np.float32)]
    sections = []
    cursor = len(output[0])
    for text, pause, kind in beats:
        phoneme_tokens, applied_ids = (prepare_phonemes(pipe, ep['number'], text, approved_pronunciation_ids)
                                       if approved_pronunciation_ids else (None, []))
        speech, n = voice_segment(pipe, text, phoneme_tokens if applied_ids else None)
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
            "pronunciation_overrides":applied_ids,
        })
        quiet = np.zeros(int(pause * SAMPLE_RATE), dtype=np.float32)
        output.append(quiet)
        cursor += len(quiet)
    mono = np.concatenate(output)
    if not 95 < len(mono)/SAMPLE_RATE < 420:
        raise RuntimeError(f"Unexpected narration length for episode {ep['number']}: {len(mono)/SAMPLE_RATE:.1f}s")
    return mono, sections


def mix(speech, ambient, source_rest_db):
    """Fix the atmosphere at its former under-speech level, including pauses.

    The prior version applied 12 dB of speech-triggered ducking and therefore
    made the ambience rise audibly in every silence. No voice detection or
    level automation occurs here. Only opening and closing fades remain.
    """
    if len(ambient) != len(speech):
        raise RuntimeError(f"Ambience and voice lengths differ: ambience={len(ambient)}, voice={len(speech)}")
    fixed_db = float(source_rest_db) - 12.0
    rms_bg = float(np.sqrt(np.mean(ambient.astype(np.float64) ** 2)))
    if rms_bg < .00001:
        raise RuntimeError("Source ambience RMS is too small")
    target = 10 ** (fixed_db / 20.0)
    fixed_gain = target / rms_bg
    bg = ambient * fixed_gain
    ramp = min(int(1.6 * SAMPLE_RATE), len(bg) // 5)
    bg[:ramp] *= np.linspace(0, 1, ramp, dtype=np.float32)[:, None]
    tail = min(int(3.8 * SAMPLE_RATE), len(bg) // 6)
    bg[-tail:] *= np.linspace(1, 0, tail, dtype=np.float32)[:, None]
    stereo = np.stack((speech, speech), axis=1) + bg
    if float(np.max(np.abs(stereo))) > 1.3:
        raise RuntimeError("Unexpected extreme peak during mixing")
    actual_bg = float(np.sqrt(np.mean(bg.astype(np.float64) ** 2)))
    return stereo.astype(np.float32), {
        "fixed_ambience_dbfs_target": fixed_db,
        "voice_triggered_ducking_db": 0,
        "fixed_gain_linear": round(float(fixed_gain), 8),
        "background_mixed_rms_dbfs": round(20 * math.log10(actual_bg + 1e-12), 2),
        "narration_peak": round(float(np.max(np.abs(speech))), 3),
        "start_end_fades_only": True,
    }

def encode(path, signal):
    """Use one measured, fixed mastering gain for the whole episode.

    Single-pass loudnorm can use changing gain. Instead, read its integrated
    loudness and true-peak measurements, then apply ONE linear gain to both
    the narration and the environmental track.
    """
    wave = np.clip(signal, -.99, .99).astype("<f4")
    raw = wave.tobytes()
    input_args = ["ffmpeg", "-hide_banner", "-nostdin", "-loglevel", "info",
                  "-f", "f32le", "-ar", str(SAMPLE_RATE), "-ac", "2",
                  "-i", "pipe:0"]
    scan = subprocess.run(
        input_args + ["-af", "highpass=f=55,loudnorm=I=-16:TP=-1.5:LRA=9:print_format=json",
                      "-f", "null", "-"],
        input=raw, capture_output=True
    )
    if scan.returncode:
        raise RuntimeError("Mastering scan failed: " + scan.stderr.decode("utf-8", "replace")[-1200:])
    log = scan.stderr.decode("utf-8", "replace")
    matches = re.findall(r'\{\s*"input_i"\s*:.+?\}', log, flags=re.DOTALL)
    if not matches:
        raise RuntimeError("No loudness measurements from ffmpeg: " + log[-1200:])
    measurement = json.loads(matches[-1])
    integrated = float(measurement["input_i"])
    true_peak = float(measurement["input_tp"])
    if not (-60 < integrated < -4 and -70 < true_peak < 20):
        raise RuntimeError(f"Implausible loudness scan: {integrated}, {true_peak}")
    gain_db = min(-16.0 - integrated, -1.5 - true_peak)
    filters = f"highpass=f=55,volume={gain_db:.4f}dB"
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
           "-f", "f32le", "-ar", str(SAMPLE_RATE), "-ac", "2", "-i", "pipe:0",
           "-af", filters, "-ar", "44100", "-ac", "2",
           "-codec:a", "libmp3lame", "-b:a", "128k", str(path)]
    invoke(cmd, raw)
    if path.stat().st_size < 700_000:
        raise RuntimeError("Master implausibly small: " + str(path))
    info = json.loads(invoke(["ffprobe", "-v", "error", "-show_format", "-of", "json", str(path)]))
    dur = float(info["format"]["duration"])
    if abs(dur - len(wave) / SAMPLE_RATE) > .16:
        raise RuntimeError("Encoded duration differs from mix")
    invoke(["ffmpeg", "-hide_banner", "-loglevel", "error", "-xerror",
            "-i", str(path), "-f", "null", "-"])
    print(f"Constant mastering gain {gain_db:+.2f} dB; input {integrated:.2f} LUFS, peak {true_peak:.2f} dBTP", flush=True)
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
        background,source_info=get_ambience(source,len(speech),setting["start"])
        stereo,mix_info=mix(speech,background,setting["rms_db"])
        slug=Path(ep["audio"]).stem
        slug=re.sub(r"-(?:remastered-)?title-first$|-spacious-v[234]$","",slug)
        # Use a distinct published filename to bust caching in podcast clients.
        filename=f"{slug}-spacious-v4.mp3"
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
        json.dumps({"created_utc":stamp,"production_version":"spacious-v4-contemplative",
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
</style></head><body><main><h1>The six contemplative Spacious remasters</h1>
<p>All six reflections rebuilt using the established British narrator (bm_george),
the approved spacious timing and a fixed, quiet background throughout speech and pauses. The isolated
“A small practice” heading is now a complete spoken sentence.</p>
''' + cards + '''<p>Original masters remain archived in the repository. This listening
room displays the updated full-length recordings, not short demonstrations.</p>
</main></body></html>'''
    OUT.joinpath("index.html").write_text(page,encoding="utf-8")
    print("Finished all six full-length remastered masters",flush=True)


if __name__=="__main__":
    main()
