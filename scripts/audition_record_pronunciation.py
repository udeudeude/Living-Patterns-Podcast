#!/usr/bin/env python3
"""Produce paired, unpublished George auditions of the original wording.

Requires: pip install kokoro soundfile misaki[en]
No public masters or podcast feed are modified.
"""
from pathlib import Path
import json
import numpy as np
import soundfile as sf
from kokoro import KPipeline
from pronunciation import RULES, prepare_phonemes

TEXT = "Perhaps a worn path across the grass records a better route than the paving does."
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "auditions" / "pronunciation-records"
VOICE = "bm_george"
SPEED = 0.78


def render(generator):
    chunks = []
    phonemes = []
    for result in generator:
        if result.audio is None:
            raise RuntimeError("Kokoro returned no audio")
        audio = result.audio
        if hasattr(audio, "detach"):
            audio = audio.detach().cpu().numpy()
        chunks.append(np.asarray(audio, dtype=np.float32).ravel())
        phonemes.append(result.phonemes)
    if not chunks:
        raise RuntimeError("No synthesized chunks")
    return np.concatenate(chunks), phonemes


def main():
    pipe = KPipeline(lang_code="b")
    baseline, baseline_phonemes = render(pipe(TEXT, voice=VOICE, speed=SPEED))
    # Candidate is deliberately not approved for production. Only this
    # isolated audition may select its phonemes before listener approval.
    _, tokens = pipe.g2p(TEXT)
    candidates = [t for t in tokens if t.text.lower() == "records"]
    if len(candidates) != 1 or TEXT.count(RULES[0]["context"]) != 1:
        raise RuntimeError("Cannot uniquely identify verb in source sentence")
    original = candidates[0].phonemes
    candidate = RULES[0]["phonemes"]
    if original == candidate:
        raise RuntimeError("Proposed phonemes identical to baseline; investigate")
    vocab = pipe.model.vocab
    if any(ch not in vocab for ch in candidate):
        raise RuntimeError("Candidate contains unsupported Kokoro phonemes")
    candidates[0].phonemes = candidate
    corrected, corrected_phonemes = render(
        pipe.generate_from_tokens(tokens, voice=VOICE, speed=SPEED))
    OUT.mkdir(parents=True, exist_ok=True)
    sf.write(OUT / "baseline.wav", baseline, 24000)
    sf.write(OUT / "verb-stress-candidate.wav", corrected, 24000)
    manifest = {"source_text": TEXT, "voice": VOICE, "speed": SPEED,
                "word": "records", "baseline_token": original,
                "candidate_token": candidate, "baseline_phonemes": baseline_phonemes,
                "candidate_phonemes": corrected_phonemes,
                "approval": "pending listening; not for publication"}
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print("Auditions saved to", OUT)


if __name__ == "__main__":
    main()
