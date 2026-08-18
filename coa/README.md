# COA — Context Ontology Accelerator (memory layering for Hermes)

This folder ports the **AWS Context Ontology Accelerator** memory pattern into
Hermes Agent's `obs-memory-hermes` skill. The goal: **MEMORY.md stays a bounded
index, not a growing dump**, and memory is organized into layers that consolidate
by usage (the "dream").

## Pattern: Scan → Model → Serve
| Stage | Script | What it does |
|-------|--------|--------------|
| Scan | (vault files) | Obsidian `.md` + frontmatter |
| Model | `obs_rdf.py` | Emit `coa.ttl` RDF/Turtle ontology (domain classes) |
| Serve | `sparql_query.py` | Semantic query (SPARQL or grep fallback) |

## Layering (memory_layers.py + index_builder.py + dream_reorganize.py)
- **primary** (hot): pinned or `count≥10 & age<30d` → fully in MEMORY.md
- **secondary** (warm): `count≥3 or age<14d` → sample
- **longrecall** (cold): everything else → count only

`dream_reorganize.py` promotes/demotes by usage frequency + recency (run on cron).

## Usage
```bash
# 1. Classify → _layers.json
python3 coa/memory_layers.py --vault $VAULT --access-log $VAULT/_access.json

# 2. Rebuild MEMORY.md as index
python3 coa/index_builder.py --vault $VAULT

# 3. Ingest to RDF
python3 coa/obs_rdf.py --vault $VAULT --out coa.ttl --domain-classes Ruta,Coste,Competidor,SocialLayer

# 4. Query
python3 coa/sparql_query.py --ttl $VAULT/coa.ttl --ask "tag:zbe"

# 5. Dream (cron, weekly)
python3 coa/dream_reorganize.py --vault $VAULT --access-log $VAULT/_access.json --apply
```

## Domain classes (transcend.ttl example)
`Ruta`, `Coste`, `Competidor`, `SocialLayer`, `MarketingSkill` — extend per project.

## License
MIT (same as parent repo). AWS COA is Apache-2.0; this is an independent reimplementation
of the pattern, not a derivative of AWS code.
