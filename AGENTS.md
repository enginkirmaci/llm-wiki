# LLM Wiki

This repository is an agent-maintained knowledge wiki: source documents live in `raw/` (immutable), and the agent builds and maintains a structured, interlinked wiki in `wiki/`. You never write the wiki by hand — describe what you want and follow the skill below.

## Directory Layout

```
raw/          # Immutable source documents — never modify these
wiki/         # Agent-owned knowledge layer (created at first ingest)
tools/        # Standalone Python scripts (health.py, lint.py, ingest.py, ...)
.opencode/    # OpenCode integration — skills
```

## Operating the Wiki

ALL operational workflows — ingest, query, health, lint — live in the **`llm-wiki` skill** at `.opencode/skills/llm-wiki/SKILL.md`. Invoke that skill for any wiki operation: ingesting files, querying, health/lint checks, or editing any wiki page (index, log, overview, sources, entities, concepts, syntheses).

Quick pre-flight: `python tools/health.py` is deterministic, zero-LLM, and safe to run every session.

The skill has two layers:

- **`SKILL.md`** — the generic engine: page formats, workflows, naming conventions. Identical across every wiki built on this skill; do not put domain knowledge here.
- **Profile files** — the domain layer: `profile.md` is the manifest (domain identity, identifier extraction rules, domain lint checks, hard rules — read at every task); `profile-ingest.md` carries the specialized page/source templates (ingest-time only); `profile-query.md` carries query disambiguation and specialized lookups (query-time). **These three files define what this wiki is about.** To run this wiki for a different domain, rewrite the profile files only — `SKILL.md` and `tools/` stay as they are.

## Hard Rules

- `raw/` is immutable — never modify source documents.
- **HG-WA-01** — broken `[[wikilinks]]` MUST NOT be auto-resolved by creating pages; report only.
- **HG-WA-02** — new commands/workflows MUST NOT duplicate existing coverage; merge instead.
