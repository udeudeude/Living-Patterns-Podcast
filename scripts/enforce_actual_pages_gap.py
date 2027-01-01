#!/usr/bin/env python3
"""Fail closed when an individual release is too close to the preceding ACTUAL Pages deploy.

The published_at field is NOT proof of deployment. Inspect GitHub's successful
"pages build and deployment" run for the last commit to data/episodes.json.
Do not download or rehash previously verified audio.
"""
import json
import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
REPO = "udeudeude/Living-Patterns-Podcast"
API = "https://api.github.com/repos/" + REPO
EASTERN = ZoneInfo("America/New_York")
MIN_GAP = timedelta(hours=20)


def timestamp(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00")).astimezone(timezone.utc)


def github_json(path):
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise RuntimeError("Cannot establish actual deployment time without GitHub Actions token")
    req = Request(
        API + path,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": "Bearer " + token,
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "Living-Patterns-Real-Deployment-Spacing-Gate",
        },
    )
    with urlopen(req, timeout=20) as response:
        return json.load(response)


def validate(episode_number, candidate, baseline, now, lookup):
    """Return actual successful Pages completion, or None for an unchanged published episode."""
    if candidate == baseline and len(baseline) >= episode_number:
        return None
    if len(baseline) != episode_number - 1 or len(candidate) != episode_number:
        raise RuntimeError("Not an individual next-episode stage candidate")
    if candidate[:-1] != baseline:
        raise RuntimeError("Previous episode metadata changed in candidate")
    if [x["number"] for x in baseline] != list(range(1, episode_number)):
        raise RuntimeError("Previous episode ordering changed")
    if candidate[-1]["number"] != episode_number:
        raise RuntimeError("Wrong next episode number")

    previous = baseline[-1]
    previous_date = timestamp(previous["published_at"])
    staged_date = timestamp(candidate[-1]["published_at"])
    if previous_date.astimezone(EASTERN).date() >= now.astimezone(EASTERN).date():
        raise RuntimeError("Previous episode was published on this Eastern calendar day")
    if staged_date > now or staged_date < previous_date:
        raise RuntimeError("Candidate timestamp cannot be trusted")

    commits = lookup("/commits?path=" + quote("data/episodes.json", safe="") + "&per_page=1")
    if not isinstance(commits, list) or len(commits) != 1:
        raise RuntimeError("Cannot identify preceding episode's release commit")
    release_sha = commits[0].get("sha")
    if not isinstance(release_sha, str) or len(release_sha) != 40:
        raise RuntimeError("Invalid preceding release commit")

    response = lookup("/actions/runs?head_sha=" + quote(release_sha) + "&per_page=100")
    runs = response.get("workflow_runs", [])
    completions = [
        timestamp(run["updated_at"])
        for run in runs
        if run.get("name") == "pages build and deployment"
        and run.get("event") == "dynamic"
        and run.get("head_sha") == release_sha
        and run.get("status") == "completed"
        and run.get("conclusion") == "success"
    ]
    if not completions:
        raise RuntimeError("No successful real Pages deployment for preceding release")
    completed_at = min(completions)
    if completed_at < previous_date:
        raise RuntimeError("Pages deployment predates preceding episode")
    elapsed = now - completed_at
    if elapsed < MIN_GAP:
        raise RuntimeError(
            f"Previous actual Pages deployment only {elapsed}; require full {MIN_GAP}"
        )
    if staged_date - completed_at < MIN_GAP:
        raise RuntimeError("Candidate metadata timestamp predates the required actual deployment gap")
    return completed_at


def main():
    if len(sys.argv) != 2 or not sys.argv[1].isdigit():
        raise SystemExit("Usage: python3 scripts/enforce_actual_pages_gap.py EPISODE_NUMBER")
    episode_number = int(sys.argv[1])
    if not 10 <= episode_number <= 16:
        raise RuntimeError("Only the individually approved original pilot episodes 10-16")
    candidate = json.loads((ROOT / "data/episodes.json").read_text(encoding="utf-8"))
    baseline_raw = subprocess.check_output(
        ["git", "show", "HEAD:data/episodes.json"], cwd=ROOT, text=True
    )
    baseline = json.loads(baseline_raw)
    completed_at = validate(
        episode_number, candidate, baseline, datetime.now(timezone.utc), github_json
    )
    if completed_at is None:
        print("SKIP: no new candidate; no deployment lookup needed")
    else:
        print("PASS: preceding episode's actual Pages deploy completed at",
              completed_at.isoformat(), "and >=20 hours elapsed")


if __name__ == "__main__":
    main()
