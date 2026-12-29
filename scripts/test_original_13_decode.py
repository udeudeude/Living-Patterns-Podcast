#!/usr/bin/env python3
"""Independently decode and measure the actual E13 private MP3 with FFmpeg.

This is a mechanical check, not a human listening review. It cannot authorize
or schedule any release.
"""
import json
import re
import subprocess
from check_original_13_asset import MP3, verify

verify()


def execute(args):
    return subprocess.run(args, text=True, capture_output=True, check=True)


result = json.loads(execute([
    "ffprobe", "-v", "error", "-show_streams", "-show_format",
    "-of", "json", str(MP3)
]).stdout)
streams = [stream for stream in result["streams"] if stream.get("codec_type") == "audio"]
assert len(streams) == 1 and len(result["streams"]) == 1, "Unexpected streams"
stream = streams[0]
assert stream["codec_name"] == "mp3"
assert int(stream["sample_rate"]) == 44100, "MP3 mastering resamples 24 kHz Kokoro output to 44.1 kHz"
assert int(stream["channels"]) == 2
duration = float(result["format"]["duration"])
assert 251.0 < duration < 252.0, f"Unexpected decoded duration: {duration}"
assert int(result["format"]["size"]) == 4024572
assert int(result["format"]["bit_rate"]) >= 120000

# Full-file MP3 decoder must report no bitstream errors.
execute(["ffmpeg", "-hide_banner", "-loglevel", "error", "-xerror",
         "-i", str(MP3), "-map", "0:a:0", "-f", "null", "-"])


def volume(args):
    output = execute(["ffmpeg", "-hide_banner", "-nostats", *args, "-i", str(MP3),
                      "-af", "volumedetect", "-f", "null", "-"])
    match = re.search(r"mean_volume:\s*(-?[0-9.]+) dB", output.stderr)
    assert match, "No measured waveform volume"
    return float(match.group(1))


# Program has actual speech; its planned pre-roll and post-roll are near-silent.
program_mean = volume([])
front_mean = volume(["-t", "0.4"])
end_mean = volume(["-sseof", "-2"])
assert -55 < program_mean < -8, f"Abnormal overall E13 speech level {program_mean}"
assert front_mean < -42, f"Unexpected opening atmosphere or speech {front_mean}"
assert end_mean < -42, f"Unexpected ending atmosphere or speech {end_mean}"
print(f"PASS: FFmpeg decoded full stereo MP3, 44.1 kHz MP3 from 24 kHz speech, {duration:.3f}s")
print(f"PASS: original E13 waveform dBFS program {program_mean}, opening {front_mean}, ending {end_mean}")
print("PASS: correct pinned audio only; no feed or publication operations")
