#!/usr/bin/env python3
"""
coa/sparql_query.py — Semantic query over coa.ttl (AWS COA "Serve" stage).

If rdflib is available: runs SPARQL (inferencing, joins).
Fallback: grep-based scan of the .ttl (still useful, no deps).

Usage:
  python3 coa/sparql_query.py --ttl coa.ttl --query "SELECT ?n WHERE { ?n coa:inLayer 'primary' }"
  python3 coa/sparql_query.py --ttl coa.ttl --ask "tag:zbe"
"""
import os
import argparse
import subprocess


def query_sparql(ttl: str, query: str) -> "str | None":
    try:
        from rdflib import Graph
    except ImportError:
        return None  # signal fallback
    g = Graph()
    g.parse(ttl, format="turtle")
    res = g.query(query)
    lines = []
    for row in res:
        lines.append(" ".join(str(x) for x in row))
    return "\n".join(lines) if lines else "(no results)"


def query_grep(ttl: str, ask: str) -> str:
    """Fallback: grep the .ttl for a tag/path/keyword."""
    if not os.path.exists(ttl):
        return f"ERROR: {ttl} not found (run obs_rdf.py first)"
    with open(ttl) as f:
        text = f.read()
    out = []
    for line in text.splitlines():
        if ask.lower() in line.lower():
            out.append(line.strip())
    return "\n".join(out[:20]) if out else "(no matches)"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ttl", default="coa.ttl")
    ap.add_argument("--query", default="")
    ap.add_argument("--ask", default="")
    args = ap.parse_args()

    if args.query:
        r = query_sparql(args.ttl, args.query)
        if r is None:
            print("(rdflib not installed — falling back to grep)")
            print(query_grep(args.ttl, args.ask or "coa:Note"))
        else:
            print(r)
    elif args.ask:
        print(query_grep(args.ttl, args.ask))
    else:
        print("Use --query (SPARQL) or --ask (grep tag/path)")


if __name__ == "__main__":
    main()
