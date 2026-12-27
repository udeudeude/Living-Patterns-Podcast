#!/usr/bin/env python3
"""Release selection safety tests; no network or audio synthesis."""
import json
from datetime import datetime, timezone
from pathlib import Path
from release_next import select_next, ROOT

published = json.loads((ROOT / "data/episodes.json").read_text())
control = json.loads((ROOT / "data/release-control.json").read_text())
reserve = json.loads((ROOT / "data/release-ready.json").read_text())
assert isinstance(control["enabled"], bool)
assert all(e["status"] == "ready" for e in reserve)
baseline = [e for e in published if e["number"] <= 6]
assert len(baseline) == 6
assert [e["number"] for e in baseline] == [1,2,3,4,5,6]
now = datetime(2026, 12, 30, 14, tzinfo=timezone.utc)
try:
    select_next(baseline, [], now)
except ValueError as exc:
    assert "missing" in str(exc)
else:
    raise AssertionError("Missing reserve accepted")
candidate = {"number": 7, "status": "draft"}
try:
    select_next(baseline, [candidate], now)
except ValueError as exc:
    assert "Editorial" in str(exc)
else:
    raise AssertionError("Draft accepted")
candidate["status"] = "ready"
candidate["editorial_verified"] = True
try:
    select_next(baseline, [candidate], now)
except ValueError as exc:
    assert "Audio" in str(exc)
else:
    raise AssertionError("Missing audio approval accepted")
published_end = baseline + [{"number": n, "status": "published"} for n in range(7, 17)]
assert select_next(published_end, [], now) is None
print("PASS: disabled release, no reserve, no drafts, hard stop after episode 16")

# Regression: a backslash before a GitHub expression or shell variable
# makes the Pages build request use an invalid token/URL after publication.
workflow = (ROOT / ".github/workflows/publish-trial.yml").read_text()
assert "GH_TOKEN: ${{ github.token }}" in workflow
assert "/repos/${GITHUB_REPOSITORY}/pages/builds" in workflow
assert "\\" + "${" not in workflow, "Escaped interpolation breaks Pages rebuild"
assert "pages: write" in workflow
print("PASS: Pages rebuild has expandable token and repository")

assert "cron: '43 16 * * *'" in workflow, "Missing retry slot for skipped scheduled publications"
assert "steps.pages_state.outputs.repair == 'true'" in workflow, "Failed Pages builds cannot self-heal"
