"""Validate the D1 candidate against production."""
import csv
from datetime import datetime
from pathlib import Path
import shutil
import sys

SNAPSHOT = Path(__file__).resolve().parents[1] / "data/current/division-i-2027.csv"


def read_snapshot(path):
    with path.open(encoding="utf-8-sig", newline="") as source:
        rows = list(csv.DictReader(source))
    stamps = {row.pop("snapshot_retrieved_at") for row in rows}
    if len(stamps) != 1 or not rows:
        raise ValueError("Expected a single retrieval time for the entire D1 snapshot")
    indexed = {row["pid"]: row for row in rows}
    if len(indexed) != len(rows) or any(not pid.isdigit() for pid in indexed):
        raise ValueError("Invalid or duplicate player IDs")
    return datetime.fromisoformat(stamps.pop()), indexed


def same_stats(old, new):
    # The supplier alternates compact and four-decimal numeric formatting.
    if old.keys() != new.keys():
        return False
    for pid, row in old.items():
        other = new[pid]
        if row.keys() != other.keys():
            return False
        for key, value in row.items():
            if value == other[key]:
                continue
            if key in {"year", "pid", "player_name", "team"}:
                return False
            try:
                if not abs(float(value) - float(other[key])) <= 0.000050001:
                    return False
            except (TypeError, ValueError):
                return False
    return True


def refresh(candidate, current=SNAPSHOT):
    old_time, old = read_snapshot(current)
    new_time, new = read_snapshot(candidate)
    if new_time <= old_time or same_stats(old, new):
        print("No newer D1 statistics to publish")
        return
    if (next(iter(old.values())).keys() != next(iter(new.values())).keys()
            or {row["year"] for row in new.values()} != {"2027"}):
        raise ValueError("Unexpected D1 schema or season")
    if not {row["team"] for row in old.values()} <= {row["team"] for row in new.values()}:
        raise ValueError("D1 feed lost teams")
    if sum(int(row["GP"]) for row in new.values()) < sum(int(row["GP"]) for row in old.values()):
        raise ValueError("D1 player appearances regressed")
    if len({row["team"] for row in new.values()}) < 300:
        raise ValueError("Incomplete D1 team coverage")
    shutil.copyfile(candidate, current)
    print(f"Prepared {len(new)} players")


if __name__ == "__main__":
    refresh(Path(sys.argv[1]))
