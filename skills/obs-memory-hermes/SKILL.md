---
name: obs-memory-hermes
description: "Persistent Obsidian-compatible vault memory for Hermes Agent. Use at session start to orient from a knowledge vault (TODOs + project overview), during work to look up architecture/component/pattern notes via frontmatter-first search, and when discoveries are made to write them back. Hermes-native: uses search_files/read_file/write_file instead of the Obsidian CLI. COA-enhanced: MEMORY.md is a BOUNDED INDEX (not a dump) with 3 layers (primary/secondary/longrecall) + semantic RDF ingest + dream reorganization. Commands: init, analyze, recap, project, note, todo, lookup, relate, layers, dream, ingest, sparql."
metadata:
  author: swarm1 (CARGOS) + adamtylerlynch (upstream)
  version: "2.0"
  upstream: "https://github.com/AdamTylerLynch/obsidian-agent-memory-skills"
  coa: "github.com/aws/context-ontology-accelerator (memory layering pattern)"
  license: MIT
---

# Obsidian Agent Memory — Hermes Native Edition (COA-Enhanced)

Persistent knowledge vault (Obsidian-compatible) that survives across Hermes sessions.
Adapted from `obs-memory` (AdamTylerLynch) to remove the Obsidian CLI dependency and use
Hermes-native tools (`search_files`, `read_file`, `write_file`, `terminal`).

## COA Memory Architecture (v2.0)

MEMORY.md is an **INDEX, not a dump**. It stays bounded by pointing to `.md` files in the
private vault. Three layers prevent context collapse:

| Layer | Temp | Rule | In MEMORY.md |
|-------|------|------|--------------|
| **primary** (hot) | always | pinned or count≥10 & age<30d | fully listed |
| **secondary** (warm) | recent | count≥3 or age<14d | sample (10) |
| **longrecall** (cold) | archive | everything else | count only |

**Dream** reorganizes layers by usage (cron): promotes frequently-used cold→warm→hot,
demotes stale hot→warm→cold. This is the consolidation step.

### Commands (COA)
```bash
# Classify vault notes into layers → _layers.json
python3 coa/memory_layers.py --vault $VAULT --access-log $VAULT/_access.json

# Rebuild MEMORY.md as bounded index from _layers.json
python3 coa/index_builder.py --vault $VAULT

# Dream: reorganize by usage (run on cron)
python3 coa/dream_reorganize.py --vault $VAULT --access-log $VAULT/_access.json --apply

# Ingest vault → RDF/Turtle ontology (semantic layer)
python3 coa/obs_rdf.py --vault $VAULT --out coa.ttl --domain-classes Ruta,Coste,Competidor,SocialLayer

# Semantic query (SPARQL if rdflib, else grep fallback)
python3 coa/sparql_query.py --ttl $VAULT/coa.ttl --ask "tag:zbe"
```

### Access log (for dream)
Track `note → {count, last_access}` in `$VAULT/_access.json`. Update on each `lookup`/
`relate`/`note` command. The dream script reads it to promote/demote.

## Vault Discovery

Resolve vault path (first match wins):
1. Env var `$OBSIDIAN_VAULT_PATH` (or `$HERMES_VAULT_PATH`)
2. Default: `~/.hermes/vault/`
3. Profile-scoped: `~/.hermes/profiles/{profile}/vault/`

Store resolved path as `$VAULT`. Verify with `read_file $VAULT/Home.md` (or `INDEX.md`).

## Session Start — Orientation (max 2 ops)

### Step 1: Read TODOs
```bash
search_files(pattern="TODO", target="files", path="$VAULT/todos")  # list
read_file("$VAULT/todos/Active TODOs.md")                          # fallback
```

### Step 2: Detect project + read overview
```bash
basename $(git rev-parse --show-toplevel 2>/dev/null) || basename $(pwd)
```
Match against `$VAULT/projects/*/`. If found, read `$VAULT/projects/{name}/{name}.md`.

## Automatic Behaviors

- **On session start**: auto-orient (TODOs + project overview) without being asked.
- **On session end** ("done", "wrapping up"): offer to write session summary + update `_access.json`.
- **On component discovery**: offer to create component note + map deps.
- **On first run** (no vault): guide through `init`.
- **On lookup/relate**: increment access count in `_access.json` (feeds dream).

## During Work — Graph Navigation (CLI-first → file fallback)

**Principle: targeted queries over full reads.**

```bash
# Dependencies of a component (frontmatter parse)
read_file("$VAULT/projects/$P/components/{Name}.md", limit=15)

# All notes of a type
search_files(pattern="type: component", target="content", path="$VAULT/projects/$P")

# Semantic (SPARQL if available)
python3 coa/sparql_query.py --ttl $VAULT/coa.ttl --query "SELECT ?n WHERE { ?n coa:inLayer 'primary' }"
```

### Frontmatter-first scanning
Read first ~10 lines of each candidate note. `tags`, `project`, `type`, `status` tell you relevance before full read.

## Writing to the Vault

Write concisely (bullets > prose, wikilinks > re-state, tags > verbose).

### Scoping rules
| Knowledge | Location | Example |
|-----------|----------|---------|
| Component | `$VAULT/projects/$P/components/` | `RoutingEngine.md` |
| Pattern | `$VAULT/knowledge/patterns/` | `valhalla-proxy.md` |
| Session | `$VAULT/sessions/` | `2026-08-15-transcend.md` |
| Primary memory | `$VAULT/memory/primary/` | `core-facts.md` (hot, always indexed) |

## COA vs upstream
| Upstream | Hermes COA edition |
|----------|--------------------|
| `obsidian` CLI required | `search_files`/`read_file`/`write_file` |
| `$OBSIDIAN_VAULT_PATH` | `~/.hermes/vault/` default |
| `/obs` slash commands | Natural language + skill |
| Obsidian CLI for graph | Frontmatter + grep + SPARQL (coa/) |
| MEMORY.md grows unbounded | MEMORY.md = bounded INDEX (3 layers) |
| No semantic layer | RDF/Turtle + SPARQL (coa/obs_rdf.py) |
| No consolidation | Dream reorganize (coa/dream_reorganize.py) |

## Error Handling
- Vault missing → suggest `init`
- Project missing → offer `project`
- Note exists → show, don't overwrite
- No git → use `basename $(pwd)` as project name
- search fails → fall back to read_file
- `_layers.json` missing → run `memory_layers.py` first

## Related
coa/ (memory_layers.py, index_builder.py, dream_reorganize.py, obs_rdf.py, sparql_query.py)
memory-architecture · hermes-swarm-control-center (Postgres bus) · aws-coa-destilacion (vault notes)
