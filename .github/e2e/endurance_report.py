"""What the endurance test shows: `python endurance_report.py < events.jsonl`."""

import json
import sys
from datetime import datetime
from typing import Any

lines: list[dict[str, Any]] = [json.loads(line) for line in sys.stdin if line.strip()]
beats = [e for e in lines if e["kind"] == "beat"]
if len(beats) < 2:
    raise SystemExit(f"{len(beats)} beats: too early")


def when(event: dict[str, Any]) -> str:
    """A readable date."""
    return f"{datetime.fromtimestamp(event['at']):%d/%m %H:%M}"


gaps = sorted(
    ((b["at"] - a["at"], a, b) for a, b in zip(beats, beats[1:], strict=False)),
    key=lambda g: g[0],
    reverse=True,
)
hours = (beats[-1]["at"] - beats[0]["at"]) / 3600
boots = {round((e["at"] - e["up"]) / 60) for e in lines}
print(
    f"{len(beats)} beats in {hours:.1f} h, from {when(beats[0])} to {when(beats[-1])}"
)
print(f"one each {hours * 60 / (len(beats) - 1):.0f} min on average (wanted: 15)")
print(f"starts of the phone: {len({b // 5 for b in boots})}")
print(f"processes: {len({e['pid'] for e in beats})}")
memory = [e["kb"] // 1024 for e in beats]
print(f"memory: first {memory[0]} MB, last {memory[-1]} MB, max {max(memory)} MB")
print(f"database: {beats[-1]['rows']} rows for {len(beats)} beats")
print("longest silences:")
for gap, a, b in gaps[:8]:
    asleep = (b["up"] - a["up"]) - (b["awake"] - a["awake"])
    print(
        f"  {gap / 60:5.0f} min from {when(a)}, phone asleep {asleep / 60:.0f} min, {a['battery']}"
    )
