#!/usr/bin/env python3
"""Release selection safety tests; no network or audio synthesis."""
import json
from datetime import datetime, timezone
from pathlib import Path
from release_next import select_next, ROOT

published = json.loads((ROOT / "data/episodes.json").read_text())
control = json.loads((ROOT / "data/release-control.json").read_text())
reserve = json.loads((ROOT / "data/release-ready.json").read_text())
assert control["enabled"] is False, "Editorial hold must prevent scheduled publication"
assert reserve == [], "Withdrawn trial episodes must not remain marked ready"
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

# Regression: individual, source-pinned stages cannot push protected main.
# The rejected batch-run Action definitions are intentionally deleted.
obsolete = [
    '.github/workflows/publish-trial.yml',
    '.github/workflows/replenish-trial.yml',
    '.github/workflows/render-trial.yml',
]
assert all(not (ROOT / p).exists() for p in obsolete)
individual = {
    8: ('.github/workflows/prepare-approved-08.yml', 'trial-approved-08-next'),
    9: ('.github/workflows/prepare-approved-09.yml', 'trial-approved-09-next'),
    10: ('.github/workflows/prepare-original-10.yml', 'trial-original-10-next'),
    11: ('.github/workflows/prepare-original-11.yml', 'trial-original-11-next'),
}
for episode, (path, branch_name) in individual.items():
    workflow = (ROOT / path).read_text()
    assert f'git push origin HEAD:refs/heads/{branch_name}' in workflow, (
        f'Individual E{episode:02} release must stage on its own branch')
    assert 'git push origin HEAD:main' not in workflow
    assert 'refs/heads/main' not in workflow
    assert "cron: '13 12 * * *'" in workflow and "cron: '13 13 * * *'" in workflow
assert 'not_before' in control and control['not_before'] == '2026-12-28T12:13:00Z'
print('PASS: four individual, date-gated release candidates; old batch workflows retired')

# Regression: the 08:13 fallback must never force-overwrite an unmerged
# candidate staged by the 07:13 run; stale merged branches remain reusable.
from publish_trial import has_pending_release_candidate

fresh = {"number": 7, "status": "published", "guid": "withdrawn-trial-synthetic-07"}
fresh["status"] = "published"
assert fresh["number"] == 7
assert has_pending_release_candidate(baseline, baseline + [fresh])
assert not has_pending_release_candidate(baseline + [fresh], baseline + [fresh])
assert not has_pending_release_candidate(baseline + [fresh], baseline)
try:
    has_pending_release_candidate(baseline, baseline + [fresh, dict(fresh, number=8, guid="withdrawn-trial-synthetic-08")])
except RuntimeError as exc:
    assert "numbers" in str(exc)
else:
    raise AssertionError("Multiple new staged releases accepted")
altered = [dict(e) for e in baseline]
altered[3] = dict(altered[3], title="Episode four mistakenly replaced")
try:
    has_pending_release_candidate(baseline, altered + [fresh])
except RuntimeError as exc:
    assert "alters" in str(exc)
else:
    raise AssertionError("Pending candidate changed a published episode")
print("PASS: staged candidate safety across fallback runs and protected episode four")
