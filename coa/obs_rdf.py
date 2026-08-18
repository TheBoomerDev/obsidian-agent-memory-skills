#!/usr/bin/env python3
"""
coa/obs_rdf.py — Ingest Obsidian vault into RDF/Turtle ontology (AWS COA pattern).

Reads .md notes + YAML frontmatter, emits coa.ttl with:
  - coa:Note entities (one per note)
  - coa:hasTag, coa:inLayer, coa:relatedTo edges
  - domain classes (Ruta, Coste, Competidor...) from frontmatter `type:`

This is the "Model" stage of Scan→Model→Serve. Enables SPARQL semantic queries
instead of grep.

Usage:
  python3 coa/obs_rdf.py --vault <path> --out coa.ttl [--domain-classes Ruta,Coste]
"""
import os
import re
import argparse
from pathlib import Path


def parse_frontmatter(text: str) -> tuple[dict, str]:
    fm = {}
    body = text
    m = re.match(r"^---\n(.*?)\n---\n?(.*)$", text, re.DOTALL)
    if m:
        fm_text, body = m.group(1), m.group(2)
        for line in fm_text.splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                fm[k.strip()] = v.strip().strip('"').strip("'")
    return fm, body


def slug(path: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_]", "_", path.replace(".md", ""))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vault", required=True)
    ap.add_argument("--out", default="coa.ttl")
    ap.add_argument("--domain-classes", default="", help="comma-sep custom classes")
    args = ap.parse_args()

    domain = [d.strip() for d in args.domain_classes.split(",") if d.strip()]

    triples = [
        "@prefix coa: <http://example.com/coa#> .",
        "@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .",
        "@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .",
        "",
        "coa:Note rdfs:subClassOf rdfs:Resource .",
    ]
    for d in domain:
        triples.append(f"coa:{d} rdfs:subClassOf coa:Note .")
    triples.append("")

    for root, _, files in os.walk(args.vault):
        if ".git" in root:
            continue
        for fn in files:
            if not fn.endswith(".md") or fn == "MEMORY.md":
                continue
            p = os.path.join(root, fn)
            text = Path(p).read_text(encoding="utf-8", errors="ignore")
            fm, _ = parse_frontmatter(text)
            rel = os.path.relpath(p, args.vault)
            s = f"coa:{slug(rel)}"

            triples.append(f"{s} rdf:type coa:Note ;")
            triples.append(f"  coa:path \"{rel}\" ;")
            if "title" in fm:
                triples.append(f"  coa:title \"{fm['title']}\" ;")
            if "type" in fm and fm["type"] in domain:
                triples.append(f"  rdf:type coa:{fm['type']} ;")
            tags = fm.get("tags", "")
            if tags:
                for t in re.findall(r"\[?([\w-]+)\]?", tags):
                    triples.append(f"  coa:hasTag \"{t}\" ;")
            layer = fm.get("layer", "secondary")
            triples.append(f"  coa:inLayer \"{layer}\" .")
            triples.append("")

    out = os.path.join(args.vault, args.out) if not os.path.isabs(args.out) else args.out
    Path(out).write_text("\n".join(triples), encoding="utf-8")
    print(f"✅ {out}: {len([t for t in triples if 'rdf:type coa:Note' in t])} notes → RDF")


if __name__ == "__main__":
    main()
