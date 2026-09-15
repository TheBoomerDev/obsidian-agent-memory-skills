#!/usr/bin/env python3
"""
coa/memory_layers.py — Multi-layer memory classification (AWS COA pattern).

Classifies vault .md notes into three layers based on access frequency:
  - primary    (hot): pinned/frequently-used notes, always in MEMORY.md index
  - secondary  (warm): recently accessed, promoted on use
  - longrecall (cold): archive, inferenced by frequency, demoted when stale

Mirrors AWS Context Ontology Accelerator's Scan→Model→Serve but for agent memory:
MEMORY.md becomes an INDEX (not a dump), pointing to .md files in the private
vault. Dream reorganizes layers based on actual usage.

Usage:
  python3 coa/memory_layers.py --vault <path> --access-log <json> [--dry-run]
"""
import os
import json
import argparse
from datetime import datetime, timezone
from pathlib import Path


PRIMARY_MARKERS = ["primary", "hot", "pinned", "core"]
LAYER_ORDER = ["primary", "secondary", "longrecall"]


def now_ts() -> float:
    return datetime.now(timezone.utc).timestamp()


def load_access_log(path: str) -> dict:
    if not path or not os.path.exists(path):
        return {}
    try:
        with open(path) as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return {}


def classify_note(
    note_path: str,
    access_log: dict,
    primary_dirs: list[str] | None = None,
) -> str:
    """Return layer for a single note."""
    primary_dirs = primary_dirs or []
    rel = os.path.relpath(note_path)

    # Explicit primary markers in path or frontmatter
    low = rel.lower()
    if any(m in low for m in PRIMARY_MARKERS):
        return "primary"
    if any(p in low for p in [d.lower() for d in primary_dirs]):
        return "primary"

    # Frequency-based: access count + recency
    info = access_log.get(rel, {})
    count = info.get("count", 0)
    last = info.get("last_access", 0)
    age_days = (now_ts() - last) / 86400 if last else 999

    if count >= 10 and age_days < 30:
        return "primary"
    if count >= 3 or age_days < 14:
        return "secondary"
    return "longrecall"


def scan_vault(vault: str) -> list[str]:
    out = []
    for root, _, files in os.walk(vault):
        if ".git" in root or "node_modules" in root:
            continue
        for fn in files:
            if fn.endswith(".md"):
                out.append(os.path.join(root, fn))
    return sorted(out)


def build_layers(vault: str, access_log: dict, primary_dirs=None) -> dict:
    layers = {k: [] for k in LAYER_ORDER}
    for note in scan_vault(vault):
        layer = classify_note(note, access_log, primary_dirs)
        layers[layer].append(os.path.relpath(note, vault))
    return layers


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vault", required=True)
    ap.add_argument("--access-log", default="")
    ap.add_argument("--primary-dirs", default="", help="comma-sep dirs forced primary")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    primary_dirs = [d.strip() for d in args.primary_dirs.split(",") if d.strip()]
    log = load_access_log(args.access_log)
    layers = build_layers(args.vault, log, primary_dirs)

    print(f"=== Memory layers for {args.vault} ===")
    for layer in LAYER_ORDER:
        print(f"\n[{layer}] ({len(layers[layer])} notes)")
        for n in layers[layer][:10]:
            print(f"  • {n}")
        if len(layers[layer]) > 10:
            print(f"  … +{len(layers[layer]) - 10} more")

    if not args.dry_run:
        out = os.path.join(args.vault, "_layers.json")
        with open(out, "w") as f:
            json.dump(layers, f, indent=2)
        print(f"\n✅ Written {out}")


if __name__ == "__main__":
    main()
