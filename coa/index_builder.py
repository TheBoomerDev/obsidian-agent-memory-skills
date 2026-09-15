#!/usr/bin/env python3
"""
coa/index_builder.py — Rebuild MEMORY.md as a pointer INDEX (not a dump).

Reads _layers.json (from memory_layers.py) and writes MEMORY.md with:
  - primary notes fully listed (hot index)
  - secondary/longrecall as counts + pointer to vault
This prevents MEMORY.md from growing unbounded — it stays an index.

Usage:
  python3 coa/index_builder.py --vault <path> [--max-primary 30] [--dry-run]
"""
import os
import json
import argparse


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vault", required=True)
    ap.add_argument("--mem-out", default="", help="explicit MEMORY.md path (else $VAULT/MEMORY.md)")
    ap.add_argument("--max-primary", type=int, default=30)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    layers_path = os.path.join(args.vault, "_layers.json")
    if not os.path.exists(layers_path):
        print("ERROR: run memory_layers.py first (needs _layers.json)")
        return 1

    layers = json.load(open(layers_path))
    lines = ["# Memory Index (COA layering)", ""]
    lines.append("> MEMORY.md is an INDEX, not a dump. Full notes live in vault .md files.")
    lines.append("> Layers: primary (hot) · secondary (warm) · longrecall (cold).")
    lines.append("")

    # Primary: list up to max
    prim = layers.get("primary", [])
    lines.append(f"## 🔴 Primary (hot) — {len(prim)} notes")
    for n in prim[: args.max_primary]:
        lines.append(f"- [[{n}]]")
    if len(prim) > args.max_primary:
        lines.append(f"- … +{len(prim) - args.max_primary} more in vault")
    lines.append("")

    # Secondary: count + sample
    sec = layers.get("secondary", [])
    lines.append(f"## 🟡 Secondary (warm) — {len(sec)} notes")
    for n in sec[:10]:
        lines.append(f"- [[{n}]]")
    if len(sec) > 10:
        lines.append(f"- … +{len(sec) - 10} more")
    lines.append("")

    # Longrecall: count only
    lr = layers.get("longrecall", [])
    lines.append(f"## ⚪ Long recall (cold) — {len(lr)} notes")
    lines.append(f"- Archive in vault; query via `coa/sparql_query.py` or grep.")
    lines.append("")

    content = "\n".join(lines)
    if args.dry_run:
        print(content)
    else:
        mem = os.path.join(args.vault, "MEMORY.md")
        if args.mem_out:
            mem = args.mem_out
        # If MEMORY.md is a symlink, write to target
        if os.path.islink(mem):
            mem = os.path.realpath(mem)
        with open(mem, "w") as f:
            f.write(content)
        print(f"✅ MEMORY.md rebuilt: {len(prim)} primary, {len(sec)} secondary, {len(lr)} longrecall")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
