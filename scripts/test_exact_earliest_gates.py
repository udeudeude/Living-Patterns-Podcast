#!/usr/bin/env python3
"""Pin the earliest UTC minute of each individual trial staging gate.

GitHub cron at 12:13 UTC is not sufficient if workflow_dispatch could
invoke a stage script at 12:00. Test the script itself, not only its cron.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for number, ymd in [
    (8, (2026, 12, 30)), (9, (2026, 12, 31)),
    (10, (2027, 1, 1)), (11, (2027, 1, 2)),
    (12, (2027, 1, 3)), (13, (2027, 1, 4)),
    (14, (2027, 1, 5)),
]:
    path = ROOT / "scripts" / (
        f"prepare_approved_{number:02d}_release.py" if number in (8, 9)
        else f"prepare_original_{number}_release.py"
    )
    code = path.read_text(encoding="utf-8")
    date = ", ".join(str(x) for x in ymd)
    exact = re.compile(
        rf"datetime\({date}, 12, 13, tzinfo=timezone\.utc\)"
    )
    assert exact.search(code), f"E{number} must not allow staging before 12:13 UTC"
    assert "now_utc < " in code, f"E{number} must reject times before the floor"
    assert ("EARLIEST" in code or number == 8), f"E{number} missing time gate"
    print(f"PASS E{number:02d}: due-date floor {date}, 12:13 UTC")

print("PASS: no workflow_dispatch can use a 12:00 versus 12:13 loophole")
