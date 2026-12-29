#!/usr/bin/env python3
"""Fail-closed provenance checks for all staged Living Patterns trial masters.

A source/script revision must never leave an obsolete recording marked ready.
Runs without speech synthesis, transcription packages, or network access.
"""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def utterances(episode):
    """Reconstruct the exact words passed to Kokoro by render_trial.assemble."""
    lines = [episode["title"].rstrip(".!?") + "."]
    for paragraph in episode["reflection"]:
        lines.extend(re.split(r"(?<=[.!?])\s+(?=[A-Z])", paragraph.strip()))
    lines.append(episode["ending_label"])
    lines.extend(re.split(r"(?<=[.!?])\s+(?=[A-Z])", episode["ending"].strip()))
    return lines


def file_digest(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def check():
    control = json.loads((ROOT / "data/release-control.json").read_text(encoding="utf-8"))
    if control.get("enabled") is False:
        withdrawn = json.loads((ROOT / "data/release-ready.json").read_text(encoding="utf-8"))
        require(withdrawn == [], "Withdrawn manuscript remains marked release-ready")
        require(not (ROOT / "2026-12-28-07-oregon-experiment-spacious-v4.mp3").exists(),
                "Withdrawn episode 7 audio remains publicly accessible")
        print("PASS: all old trial approvals withdrawn, rejected episode 7 audio removed")
        return
    drafts = json.loads((ROOT / "drafts/pilot-ten.json").read_text(encoding="utf-8"))
    staged = json.loads((ROOT / "data/release-ready.json").read_text(encoding="utf-8"))
    drafts_by_number = {item["number"]: item for item in drafts}
    require(len(drafts_by_number) == len(drafts), "Duplicate draft episode number")
    require(set(drafts_by_number) == set(range(7, 17)), "Unexpected trial draft bounds")
    staged_numbers = [item["number"] for item in staged]
    require(len(staged_numbers) == len(set(staged_numbers)), "Duplicate staged episode number")
    require(set(staged_numbers) <= set(drafts_by_number), "Unexpected staged episode number")
    filenames = [item["audio"] for item in staged]
    require(len(filenames) == len(set(filenames)), "Staged episodes reuse audio filename")

    for ready in staged:
        number = ready["number"]
        prefix = f"Episode {number}"
        draft = drafts_by_number[number]
        manifest_file = ROOT / "data/trial-masters" / f"episode-{number:02}.json"
        require(manifest_file.is_file(), f"{prefix}: missing master manifest")
        master = json.loads(manifest_file.read_text(encoding="utf-8"))
        require(master["number"] == number, f"{prefix}: wrong master manifest")
        require(master["audio_file"] == ready["audio"], f"{prefix}: obsolete audio filename")
        require(ready["status"] == "ready", f"{prefix}: unapproved reserve status")
        require(ready.get("editorial_verified") is True
                and ready.get("audio_verified") is True
                and ready.get("pronunciation_verified") is True
                and ready.get("ambience_reviewed") is True,
                f"{prefix}: missing verification flags")
        require(draft.get("source_verification", "").startswith("verified"),
                f"{prefix}: source verification missing")
        require(master["source_ledger"] == ready["source_ledger"] == draft["source_ledger"],
                f"{prefix}: source ledger changed after narration")
        for field in ("title", "description", "reflection", "ending_label",
                      "ending", "tags", "concept_note"):
            require(ready[field] == draft[field],
                    f"{prefix}: {field} changed after audio synthesis")
        lines = utterances(draft)
        require(all(line.strip() and line[-1] in ".!?" for line in lines),
                f"{prefix}: incomplete spoken sentence")
        expected_script = " ".join(lines)
        require(master["narration_sha256"] == sha256(expected_script.encode("utf-8")),
                f"{prefix}: recorded narration predates the approved script")
        sections = master["sections"]
        require(len(sections) == len(lines), f"{prefix}: recorded sections do not match script")
        require(all(section["text_sha256"] == sha256(line.encode("utf-8"))
                    for section, line in zip(sections, lines)),
                f"{prefix}: section-level narration differs from script")
        require(master["voice"] == "bm_george" and master["speed"] == 0.78,
                f"{prefix}: unapproved narrator or tempo")
        require(master["mix"].get("voice_triggered_ducking_db") == 0,
                f"{prefix}: ambience ducking is forbidden")
        ambience_key = draft["ambience_key"]
        if ambience_key == "no ambience":
            require(master["atmosphere"].get("key") == "no ambience"
                    and master["mix"].get("no_added_ambience") is True,
                    f"{prefix}: intended silence was not preserved")
        else:
            library = json.loads((ROOT / "data/atmosphere-library.json").read_text(encoding="utf-8"))
            approved = {source["key"]: source for source in library["kept_sources"]}
            require(ambience_key in approved, f"{prefix}: unapproved atmosphere source")
            source_id = re.search(r"/sounds/(\d+)/", approved[ambience_key]["source_url"])
            provenance_url = master["atmosphere"].get("download_url", "")
            require(source_id is not None
                    and f"/{source_id.group(1)}_" in provenance_url,
                    f"{prefix}: rendered ambience provenance differs from approved source")
            require(master["atmosphere"].get("source_start_seconds")
                    == draft["ambience_start"],
                    f"{prefix}: ambience source window differs from approved edit")
        asr = master["transcription_check"]
        require(asr["token_similarity"] >= 0.76
                and asr["recognized_word_count"] >= 0.70 * asr["script_word_count"],
                f"{prefix}: independent narration transcription below threshold")
        audio = ROOT / ready["audio"]
        require(audio.parent == ROOT and audio.suffix == ".mp3" and audio.is_file(),
                f"{prefix}: expected encoded audio missing")
        require(audio.stat().st_size >= 700000, f"{prefix}: encoded audio is too short")
        require(ready["audio_sha256"] == master["audio_sha256"] == file_digest(audio),
                f"{prefix}: staged audio differs from verified master")
        minutes, seconds = map(int, ready["duration"].split(":"))
        require(abs(minutes * 60 + seconds - master["duration_seconds"]) < 1.5,
                f"{prefix}: staged duration differs from verified master")
        print(f"PASS: {prefix} source, spoken script, George master, mixing and MP3 digest")

    print(f"PASS: all {len(staged)} staged trial masters match their current approved scripts")


if __name__ == "__main__":
    check()
