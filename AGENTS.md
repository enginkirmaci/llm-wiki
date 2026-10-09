# LLM Wiki

This repository is an agent-maintained knowledge wiki. The entire wiki system — skill, tools, sources, knowledge layer — lives inside the **`nobet-wiki` skill** at `.opencode/skills/nobet-wiki/`; the repository root holds only launcher-level files (`AGENTS.md`, `README.md`, `LICENSE`). You never write the wiki by hand — describe what you want and follow the skill below.

## Directory Layout

```
.opencode/skills/nobet-wiki/  # The whole wiki system — everything the skill needs
  SKILL.md     # Generic engine (workflows, page formats, naming)
  profile.md   # Domain layer — the single file defining what this wiki is about
  tools/       # Deterministic Python scripts (health.py, lint.py, ingest.py, ...)
  raw/         # Immutable source documents — never modify these (gitignored)
  wiki/        # Agent-owned knowledge layer (created at first ingest; gitignored)
  index/       # Search/refresh caches (gitignored)
```

## Operating the Wiki

ALL operational workflows — ingest, query, health, lint — live in the **`nobet-wiki` skill** at `.opencode/skills/nobet-wiki/SKILL.md`. Invoke that skill for any wiki operation: ingesting files, querying, health/lint checks, or editing any wiki page (index, log, overview, sources, entities, concepts, syntheses).

The skill can also be installed **globally** so this wiki is operable from any project: symlink the skill dir into `~/.config/opencode/skills/` (Linux/macOS) or create a junction into `%USERPROFILE%\.config\opencode\skills\` (Windows) — commands in README → Global Install. The skill is fully self-sufficient and zero-dependency — every tool is stdlib-only Python 3.11+, so it can equally be moved to the global config outright; there is nothing to install. The tools resolve `profile.md`, `raw/`, `wiki/`, and `index/` from their own location — they run from any working directory on any OS, and skill-relative inputs like `raw/foo.md` always resolve.

Quick pre-flight: `python .opencode/skills/nobet-wiki/tools/health.py` (or, from any directory, `python ~/.config/opencode/skills/nobet-wiki/tools/health.py`) is deterministic, zero-LLM, and safe to run every session.

The skill has two layers:

- **`SKILL.md`** — the generic engine: page formats, workflows, naming conventions. Identical across every wiki built on this skill; do not put domain knowledge here.
- **`profile.md`** — the domain layer: domain identity, identifier extraction rules, specialized page/query templates, domain lint checks and hard rules. **The single file that defines what this wiki is about.** To run this wiki for a different domain, rewrite `profile.md` only — `SKILL.md` and `tools/` stay as they are.

## Hard Rules

- `raw/` is immutable — never modify source documents.
- **HG-WA-01** — broken `[[wikilinks]]` MUST NOT be auto-resolved by creating pages; report only.
- **HG-WA-02** — new commands/workflows MUST NOT duplicate existing coverage; merge instead.
