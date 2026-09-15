#!/usr/bin/env python3
"""
coa/dream_reorganize.py — Dream process: reorganize memory layers by usage.

Reads access log, demotes stale primary→secondary→longrecall, promotes
frequently-used longrecall→secondary→primary. Writes updated _layers.json
and can rebuild MEMORY.md via index_builder.

This is the "dream" consolidation step — runs on a schedule (cron) to keep
MEMORY.md a bounded index.

Usage:
  python3 coa/dream_reorganize.py --vault <path> --access-log <json> [--apply]
"""
import os
import json
import argparse
from datetime import datetime, timezone


def now_ts() -> float:
    return datetime.now(timezone.utc).timestamp()


def load_json(path: str, default):
    if not os.path.exists(path):
        return default
    try:
        return json.load(open(path))
    except (json.JSONDecodeError, OSError):
        return default


def reorganize(layers: dict, access_log: dict) -> dict:
    """Move notes between layers based on frequency + recency."""
    # Flatten to (note, layer)
    flat = []
    for layer, notes in layers.items():
        for n in notes:
            flat.append((n, layer))

    new_layers = {"primary": [], "secondary": [], "longrecall": []}
    for note, old_layer in flat:
        info = access_log.get(note, {})
        count = info.get("count", 0)
        last = info.get("last_access", 0)
        age_days = (now_ts() - last) / 86400 if last else 999

        # Promotion
        if count >= 10 and age_days < 30:
            new_layers["primary"].append(note)
        elif count >= 3 or age_days < 14:
            new_layers["secondary"].append(note)
        else:
            new_layers["longrecall"].append(note)

    return new_layers


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vault", required=True)
    ap.add_argument("--access-log", required=True)
    ap.add_argument("--apply", action="store_true", help="write _layers.json + rebuild index")
    args = ap.parse_args()

    layers_path = os.path.join(args.vault, "_layers.json")
    layers = load_json(layers_path, {"primary": [], "secondary": [], "longrecall": []})
    log = load_json(args.access_log, {})

    new = reorganize(layers, log)

    moved = 0
    for layer in new:
        for n in new[layer]:
            if n not in layers.get(layer, []):
                moved += 1

    print(f"Dream reorganization: {moved} notes changed layer")
    for layer in new:
        print(f"  [{layer}]: {len(new[layer])}")

    if args.apply:
        with open(layers_path, "w") as f:
            json.dump(new, f, indent=2)
        # Rebuild index
        os.system(f"python3 {os.path.dirname(__file__)}/index_builder.py --vault {args.vault}")
        print("✅ Applied + MEMORY.md rebuilt")
    else:
        print("(dry-run) pass --apply to write")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
