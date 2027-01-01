#!/usr/bin/env python3
"""No-network regression tests: actual deployment, not publication metadata, controls spacing."""
import copy
import unittest
from datetime import datetime, timedelta, timezone

from enforce_actual_pages_gap import validate, timestamp

SHA = "a" * 40
DEPLOYED = timestamp("2026-12-31T13:40:11Z")
NOW = DEPLOYED + timedelta(hours=22, minutes=33)
ORIGINAL = [{"number": n, "published_at": "2026-12-01T00:00:00Z"} for n in range(1, 9)]
ORIGINAL.append({"number": 9, "published_at": "2026-12-31T13:38:29Z"})
CANDIDATE = ORIGINAL + [{"number": 10, "published_at": NOW.isoformat()}]


def api(path, deploy=DEPLOYED, conclusion="success", exists=True):
    if path.startswith("/commits?"):
        return [{"sha": SHA}]
    if path.startswith("/actions/runs?"):
        rows = [{
            "name": "pages build and deployment",
            "event": "dynamic",
            "head_sha": SHA,
            "status": "completed",
            "conclusion": conclusion,
            "updated_at": deploy.isoformat(),
        }] if exists else []
        return {"workflow_runs": rows}
    raise AssertionError("Unexpected API path: " + path)


class ActualPagesClockTests(unittest.TestCase):
    def test_success_after_real_pages_completion(self):
        self.assertEqual(validate(10, CANDIDATE, ORIGINAL, NOW, api), DEPLOYED)

    def test_real_deployment_not_published_metadata_governs(self):
        almost = DEPLOYED + timedelta(hours=19, minutes=59, seconds=59)
        next_candidate = copy.deepcopy(CANDIDATE)
        next_candidate[-1]["published_at"] = almost.isoformat()
        with self.assertRaisesRegex(RuntimeError, "actual Pages deployment only"):
            validate(10, next_candidate, ORIGINAL, almost, api)

    def test_exact_twenty_hours_permitted(self):
        exact = DEPLOYED + timedelta(hours=20)
        next_candidate = copy.deepcopy(CANDIDATE)
        next_candidate[-1]["published_at"] = exact.isoformat()
        self.assertEqual(validate(10, next_candidate, ORIGINAL, exact, api), DEPLOYED)

    def test_failed_or_missing_pages_deployment_rejected(self):
        with self.assertRaisesRegex(RuntimeError, "No successful real Pages deployment"):
            validate(10, CANDIDATE, ORIGINAL, NOW,
                     lambda path: api(path, conclusion="failure"))
        with self.assertRaisesRegex(RuntimeError, "No successful real Pages deployment"):
            validate(10, CANDIDATE, ORIGINAL, NOW,
                     lambda path: api(path, exists=False))

    def test_does_not_recheck_already_published_item(self):
        self.assertIsNone(validate(10, CANDIDATE, CANDIDATE, NOW,
                                    lambda path: self.fail("Unnecessary API request")))

    def test_past_episodes_immutable(self):
        wrong = copy.deepcopy(CANDIDATE)
        wrong[0]["number"] = 17
        with self.assertRaisesRegex(RuntimeError, "Previous episode metadata changed"):
            validate(10, wrong, ORIGINAL, NOW, api)

    def test_candidate_timestamp_must_also_be_eligible(self):
        wrong = copy.deepcopy(CANDIDATE)
        wrong[-1]["published_at"] = (DEPLOYED + timedelta(hours=19)).isoformat()
        with self.assertRaisesRegex(RuntimeError, "Candidate metadata timestamp"):
            validate(10, wrong, ORIGINAL, NOW, api)

    def test_cross_day_calendar_rule(self):
        previous = copy.deepcopy(ORIGINAL)
        previous[-1]["published_at"] = "2027-01-01T11:00:00Z"
        candidate = copy.deepcopy(CANDIDATE)
        candidate[-2]["published_at"] = previous[-1]["published_at"]
        with self.assertRaisesRegex(RuntimeError, "this Eastern calendar day"):
            validate(10, candidate, previous, NOW, api)


if __name__ == "__main__":
    unittest.main()
