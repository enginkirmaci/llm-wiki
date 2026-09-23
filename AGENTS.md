# LLM Wiki

This repository is an agent-maintained knowledge wiki: source documents live in `raw/` (immutable), and the agent builds and maintains a structured, interlinked wiki in `wiki/`. You never write the wiki by hand — describe what you want and follow the skill below.

## Directory Layout

```
raw/          # Immutable source documents — never modify these
wiki/         # Agent-owned knowledge layer (created at first ingest)
graph/        # Auto-generated graph data
tools/        # Standalone Python scripts (health.py, lint.py, build_graph.py, ...)
.opencode/    # OpenCode integration — skills
```

## Operating the Wiki

ALL operational workflows — ingest, query, health, lint, graph — live in the **`llm-wiki` skill** at `.opencode/skills/llm-wiki/SKILL.md`. Invoke that skill for any wiki operation: ingesting files, querying, health/lint checks, graph builds, or editing any wiki page (index, log, overview, sources, entities, concepts, syntheses).

Quick pre-flight: `python tools/health.py` is deterministic, zero-LLM, and safe to run every session.

The skill file is the single source of truth for page formats, templates, naming conventions, and workflow steps. `tools/ingest.py` and `tools/query.py` inject the same file into their LLM prompts via `SCHEMA_FILE` in `tools/_utils.py` — if you move or rename it, update that constant.

## Hard Rules

- `raw/` is immutable — never modify source documents.
- **HG-WA-01** — the graph layer MUST NOT auto-create pages from broken links; report only.
- **HG-WA-02** — new commands/workflows MUST NOT duplicate existing coverage; merge instead.
