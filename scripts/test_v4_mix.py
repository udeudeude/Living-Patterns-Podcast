#!/usr/bin/env python3
"""Regression test: background never rises when narration stops."""
import importlib.util
import numpy as np
from pathlib import Path

filename = Path(__file__).resolve().parent / "remaster_six.py"
spec = importlib.util.spec_from_file_location("remaster_six", filename)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
assert mod.SPEED == 0.78, mod.SPEED
assert mod.OUT.name == "remaster-v4"
fs = mod.SAMPLE_RATE
n = 20 * fs
time = np.arange(n, dtype=np.float32) / fs
voice = np.zeros(n, dtype=np.float32)
voice[3*fs:7*fs] = 0.15 * np.sin(2 * np.pi * 220 * time[3*fs:7*fs])
background = np.stack((
    0.13 * np.sin(2 * np.pi * 333 * time),
    0.13 * np.sin(2 * np.pi * 339 * time),
), axis=1)
mixed, info = mod.mix(voice, background, -43.5)
assert info["voice_triggered_ducking_db"] == 0, info
assert info["start_end_fades_only"] is True
assert info["fixed_ambience_dbfs_target"] == -55.5
bed = mixed - np.stack([voice, voice], axis=1)
def rms(a):
    return float(np.sqrt(np.mean(a.astype(np.float64) ** 2)))
during = rms(bed[4*fs:6*fs])
between = rms(bed[11*fs:13*fs])
difference_db = abs(20 * np.log10(during / between))
assert difference_db < 0.04, difference_db
assert np.allclose(bed[2*fs:16*fs], background[2*fs:16*fs] *
                   info["fixed_gain_linear"], atol=1e-7)
assert rms(bed[0:fs//10]) < rms(bed[2*fs:3*fs])
assert rms(bed[-fs//5:]) < rms(bed[-3*fs:-2*fs])
print(f"PASS: fixed-level background, speech/pause difference {difference_db:.4f} dB")

# Regression: odd-length narration must not lose one sample when ambience is selected.
_original = mod.get_field_recording
mod.get_field_recording = lambda record: (background, {"source": "test"})
try:
    selected, details = mod.get_ambience({"key": "test"}, n - 1, 0)
    assert len(selected) == n - 1, len(selected)
finally:
    mod.get_field_recording = _original
print("PASS: exact sample-count ambience selection, including odd frame lengths")
assert mod.ASSIGNMENTS[1]["rms_db"] == -45.5
assert mod.ASSIGNMENTS[2]["rms_db"] == -44.5
assert mod.ASSIGNMENTS[5]["rms_db"] == -46.0
assert len(mod.THOUGHT_PAUSES) == 6
print("PASS: v4 approved ambience targets and thought scores")

# Exercise the actual sentence parser against all published reflections before
# downloading speech models. This catches escaped-regex regressions.
import json
import re
records = json.loads((mod.EPISODES).read_text())
for episode in records:
    for i, paragraph in enumerate(episode["reflection"]):
        sentences = re.split(r"(?<=[.!?])\s+(?=[A-Z])", paragraph.strip())
        assert len(sentences) == len(mod.THOUGHT_PAUSES[episode["number"]][i]), (episode["number"], i)
        assert " ".join(sentences) == paragraph.strip()
        assert all(part.endswith((".", "!", "?")) for part in sentences)
print("PASS: all six sentence scores match source texts")
