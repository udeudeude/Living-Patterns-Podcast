#!/usr/bin/env python3
"""Independent FFmpeg full-decoding and actual waveform QA of private E15 master."""
import json
import re
import subprocess
from check_original_16_asset import MP3, verify

verify()


def execute(args):
    return subprocess.run(args, text=True, capture_output=True, check=True)


result = json.loads(execute([
    "ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(MP3)
]).stdout)
streams = [x for x in result["streams"] if x.get("codec_type") == "audio"]
assert len(result["streams"]) == len(streams) == 1
stream = streams[0]
assert stream["codec_name"] == "mp3"
assert int(stream["sample_rate"]) == 44100
assert int(stream["channels"]) == 2
duration = float(result["format"]["duration"])
print(f'E15 diagnostic FFprobe duration={duration:.6f}s, size={result["format"]["size"]}, bitrate={result["format"]["bit_rate"]}', flush=True)
assert 245 < duration < 249
assert int(result["format"]["size"]) == 3948503
assert int(result["format"]["bit_rate"]) >= 120000
# Decode the ENTIRE file, not a short header sample.
execute(["ffmpeg", "-hide_banner", "-loglevel", "error", "-xerror", "-i", str(MP3),
         "-map", "0:a:0", "-f", "null", "-"])


def volume(args):
    output = execute(["ffmpeg", "-hide_banner", "-nostats", *args, "-i", str(MP3),
                      "-af", "volumedetect", "-f", "null", "-"])
    match = re.search(r"mean_volume:\s*(-?[0-9.]+) dB", output.stderr)
    assert match, "No measured waveform level"
    return float(match.group(1))


program = volume([])
head = volume(["-t", "0.4"])
tail = volume(["-sseof", "-2"])
assert -55 < program < -8, f"Unexpected E15 speech level: {program}"
assert head < -42, f"Unexpected pre-roll audio: {head}"
assert tail < -42, f"Unexpected trailing audio: {tail}"
print(f"PASS: E15 full stereo MP3 decoded 44.1kHz, {duration:.3f}s, {program:.1f} dBFS speech")
print(f"PASS: intentional near-silence, opening {head:.1f}, end {tail:.1f} dBFS")
print("PASS: no feed edits, legacy publication gate disabled")
