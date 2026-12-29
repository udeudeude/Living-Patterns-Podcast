#!/usr/bin/env python3
"""Fail closed if the rejected bulk-reserve production workflow returns.

This audit is intentionally separate from the preserved historical unit tests.
Individual approved episodes use their own staged, due-gated PR workflows.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REMOVED = (
    ".github/workflows/publish-trial.yml",
    ".github/workflows/replenish-trial.yml",
    ".github/workflows/render-trial.yml",
)
SAFE_STAGING = (
    ".github/workflows/prepare-approved-08.yml",
    ".github/workflows/prepare-approved-09.yml",
    ".github/workflows/prepare-original-10.yml",
    ".github/workflows/prepare-original-11.yml",
)

def check():
    assert all(not (ROOT / p).exists() for p in REMOVED), "Rejected pilot batch Action was restored"
    assert all((ROOT / p).is_file() for p in SAFE_STAGING), "Individual safe episode staging missing"
    assert json.loads((ROOT / "data/release-ready.json").read_text(encoding="utf-8")) == [], "Old bulk reserve reactivated"
    control = json.loads((ROOT / "data/release-control.json").read_text(encoding="utf-8"))
    assert control["enabled"] is False, "Obsolete global release switch re-enabled"
    episodes = json.loads((ROOT / "data/episodes.json").read_text(encoding="utf-8"))
    assert [x["number"] for x in episodes] == list(range(1, len(episodes) + 1))
    assert len(episodes) <= 16, "Episode 16 is a hard pilot limit"
    print("PASS: rejected bulk upload and bulk release workflows are absent")
    print("PASS: approved individual staging remains; old release controls stay inert")
    return True

if __name__ == "__main__":
    check()
