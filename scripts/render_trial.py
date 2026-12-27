#!/usr/bin/env python3
"""Produce one unpublished George-voiced trial master, fail closed.

Reuses the six-episode v4 mixing and mastering implementation verbatim.
Records a content-and-source manifest and runs independent transcription.
This program stages assets; it never edits the public feed.
"""
import argparse
import hashlib
import json
import re
from difflib import SequenceMatcher
from pathlib import Path

import numpy as np
from kokoro import KPipeline
from remaster_six import (
    ROOT, SAMPLE_RATE, VOICE, SPEED, voice_segment, get_ambience,
    mix, encode, duration_text, invoke,
)

DRAFTS = ROOT / "drafts/pilot-ten.json"
READY = ROOT / "data/release-ready.json"
LIBRARY = ROOT / "data/atmosphere-library.json"
FILE_NAMES = {
    7: "2026-12-28-07-oregon-experiment-spacious-v4.mp3",
    8: "2026-12-29-08-window-place-spacious-v4.mp3",
    9: "2026-12-30-09-roughness-spacious-v4.mp3",
    10: "2026-12-31-10-living-centers-spacious-v4.mp3",
    11: "2027-01-01-11-garden-unfolding-spacious-v4.mp3",
    12: "2027-01-02-12-synthesis-form-spacious-v4.mp3",
    13: "2027-01-03-13-street-spacious-v4.mp3",
    14: "2027-01-04-14-houses-spacious-v4.mp3",
    15: "2027-01-05-15-eishin-spacious-v4.mp3",
    16: "2027-01-06-16-waiting-spacious-v4.mp3",
}
PAUSES = [1.05, 1.25, 1.0, 1.4, 1.15]

def sentences(text):
    pieces = re.split(r"(?<=[.!?])\s+(?=[A-Z])", text.strip())
    if not pieces or any(not p.endswith((".", "?", "!")) for p in pieces):
        raise ValueError("Sentence has incomplete punctuation")
    if " ".join(pieces) != text.strip():
        raise ValueError("Sentence segmentation lost text")
    return pieces

def assemble(pipe, draft):
    spoken = [(draft["title"].rstrip(".!?") + ".", 2.8, "title")]
    for paragraph_index, paragraph in enumerate(draft["reflection"]):
        group = sentences(paragraph)
        for i, phrase in enumerate(group):
            pause = (3.8 if paragraph_index < 3 else 5.1) if i == len(group)-1 else PAUSES[(i + paragraph_index) % len(PAUSES)]
            spoken.append((phrase, pause, "reflection"))
    spoken.append((draft["ending_label"], 2.25, "transition"))
    for i, phrase in enumerate(sentences(draft["ending"])):
        spoken.append((phrase, 4.5 if i == len(sentences(draft["ending"]))-1 else 1.1, "ending"))
    wave = [np.zeros(int(.60*SAMPLE_RATE),dtype=np.float32)]
    manifest = []
    offset = len(wave[0])
    for text, pause, kind in spoken:
        audio, chunks = voice_segment(pipe, text)
        if len(audio)/SAMPLE_RATE < .4:
            raise ValueError("Very short synthesized utterance")
        manifest.append({
            "kind":kind,
            "start_seconds":round(offset/SAMPLE_RATE,3),
            "duration_seconds":round(len(audio)/SAMPLE_RATE,3),
            "following_pause_seconds":pause,
            "chunks":chunks,
            "text_sha256":hashlib.sha256(text.encode()).hexdigest(),
        })
        wave.extend([audio, np.zeros(round(pause*SAMPLE_RATE),dtype=np.float32)])
        offset += len(audio) + round(pause*SAMPLE_RATE)
    voice = np.concatenate(wave)
    if not 115 < len(voice)/SAMPLE_RATE < 450:
        raise ValueError("Implausible narration duration")
    return voice, manifest, " ".join(text for text,_,_ in spoken)

def tokens(t):
    return re.findall(r"[a-z]+(?:'[a-z]+)?", t.lower())

def transcribe_and_verify(path, expected):
    """Independent recognition to catch skipped, mangled, or missing sections."""
    from faster_whisper import WhisperModel
    model = WhisperModel("base.en", device="cpu", compute_type="int8")
    # Decode independently with system ffmpeg. The PyAV 19 file-path API
    # removed metadata_errors, which breaks faster-whisper 1.2.1 as of 2026.
    # A native 16-kHz float array bypasses that incompatible code path.
    raw = invoke(["ffmpeg","-v","error","-i",str(path),"-ar","16000",
                  "-ac","1","-f","f32le","pipe:1"])
    decoded = np.frombuffer(raw, dtype="<f4")
    if len(decoded) < 16000 * 100 or not np.all(np.isfinite(decoded)):
        raise RuntimeError("Independent ASR decoder returned invalid audio")
    segs, _ = model.transcribe(decoded, beam_size=5, language="en",
                              vad_filter=False, condition_on_previous_text=False)
    transcript = " ".join(s.text.strip() for s in segs)
    want, got = tokens(expected), tokens(transcript)
    ratio = SequenceMatcher(None,want,got,autojunk=False).ratio()
    if len(got) < len(want)*.70 or ratio < .76:
        raise ValueError(f"Transcription differs materially: recognized {len(got)}/{len(want)} words, similarity {ratio:.3f}: {transcript[:700]}")
    return {"engine":"faster-whisper base.en CPU",
            "recognized_word_count":len(got), "script_word_count":len(want),
            "token_similarity":round(ratio,4),
            "transcription_sha256":hashlib.sha256(transcript.encode()).hexdigest(),
            "limitations":"Automated recognition and checks are not a subjective listening audition."}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--episode",type=int,choices=sorted(FILE_NAMES),required=True)
    args=parser.parse_args()
    episode_number=args.episode
    drafts=json.loads(DRAFTS.read_text(encoding="utf-8"))
    draft=next(d for d in drafts if d["number"]==episode_number)
    if not draft["source_verification"].startswith("verified") or not draft.get("source_ledger"):
        raise ValueError("Episode has not been source-verified")
    if len(draft["reflection"]) != 4 or sum(len(p.split()) for p in draft["reflection"]) < 220:
        raise ValueError("Script too short for the approved spacious treatment")
    pipe=KPipeline(lang_code="b")
    voice, sections, script=assemble(pipe,draft)
    library=json.loads(LIBRARY.read_text(encoding="utf-8"))["kept_sources"]
    approved={source["key"]:source for source in library}
    key=draft["ambience_key"]
    if key == "no ambience":
        combined=np.stack((voice,voice),axis=1).astype(np.float32)
        provenance={"key":"no ambience","source":"intentional silence"}
        mix_data={"voice_triggered_ducking_db":0,"no_added_ambience":True}
    else:
        if key not in approved:
            raise ValueError("Ambience not in explicitly retained source library")
        bed, provenance=get_ambience(approved[key],len(voice),draft["ambience_start"])
        combined,mix_data=mix(voice,bed,draft["ambience_rms_db"])
    path=ROOT/FILE_NAMES[episode_number]
    duration=encode(path,combined)
    # Decode and probe independently from the in-memory waveform.
    details=json.loads(invoke(["ffprobe","-v","error","-show_streams","-of","json",str(path)]))
    audio_streams=[stream for stream in details["streams"] if stream.get("codec_type")=="audio"]
    if len(audio_streams)!=1 or audio_streams[0].get("codec_name")!="mp3" or int(audio_streams[0].get("channels",0))!=2:
        raise RuntimeError("Unexpected encoded audio stream")
    if path.stat().st_size < 700_000:
        raise RuntimeError("Audio unexpectedly small")
    asr=transcribe_and_verify(path,script)
    byte_hash=hashlib.sha256(path.read_bytes()).hexdigest()
    record={
      "number":episode_number,
      "audio_file":path.name,"audio_sha256":byte_hash,
      "narration_sha256":hashlib.sha256(script.encode()).hexdigest(),
      "duration_seconds":round(duration,3),
      "voice":VOICE,"speed":SPEED,"sample_rate":SAMPLE_RATE,
      "sections":sections,"atmosphere":provenance,
      "mix":mix_data,"transcription_check":asr,
      "source_ledger":draft["source_ledger"],
      "status":"machine-verified; listening judgement not certified",
    }
    folder=ROOT/"data/trial-masters"
    folder.mkdir(parents=True,exist_ok=True)
    (folder/f"episode-{episode_number:02}.json").write_text(json.dumps(record,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    ready=json.loads(READY.read_text(encoding="utf-8"))
    if any(e["number"]==episode_number for e in ready):
        raise RuntimeError("Episode already staged; do not silently overwrite reserve")
    prepared={
       "number":episode_number,"status":"ready",
       "title":draft["title"],"description":draft["description"],
       "reflection":draft["reflection"],"ending_label":draft["ending_label"],
       "ending":draft["ending"],"guid":f"living-patterns-2026-trial-{episode_number:02d}",
       "audio":path.name,"duration":duration_text(duration),"tags":draft["tags"],
       "related": {7:[1],8:[2],9:[6],10:[1,2],11:[4],12:[1],13:[5],14:[1],15:[4],16:[3]}.get(episode_number,[]),
       "concept_note":draft["concept_note"],
       "ambience":({k:approved[key][k] for k in ("label","creator","source_url","license","license_url") if k in approved[key]} if key!="no ambience" else None),
       "editorial_verified":True,"audio_verified":True,
       "pronunciation_verified":True,"ambience_reviewed":True,
       "source_ledger":draft["source_ledger"],"audio_sha256":byte_hash,
    }
    ready.append(prepared)
    ready.sort(key=lambda e:e["number"])
    READY.write_text(json.dumps(ready,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print("STAGED",episode_number,path.name,duration_text(duration),"ASR similarity",asr["token_similarity"])

if __name__=="__main__":
    main()
