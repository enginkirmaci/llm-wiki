---
name: llm-wiki
description: Operate the llm-wiki knowledge base — ingest sources from raw/ into structured wiki pages, answer questions from the wiki, run structural health checks and content-quality lint. Use when the user asks to ingest a file, query the wiki, check health or lint, or maintain any wiki layer (index, log, overview, sources, entities, concepts, syntheses).
---

# LLM Wiki — Engine

Source documents live in `raw/` (immutable — never modify them); you own and maintain the entire `wiki/` layer. No API keys or LLM calls — you read, write, and link markdown directly, assisted by deterministic helpers under `tools/`.

## Two-Layer Architecture

This skill is the **generic engine**, identical across every wiki. All domain knowledge lives in the **profile files** next to this file — `profile.md` (manifest: identity, identifiers, lint, hard rules) plus task-specific `profile-ingest.md` and `profile-query.md` — the only files you change to run a different domain; `SKILL.md` and `tools/` stay untouched. If `profile.md` is missing or empty, operate as a pure generic wiki (all hooks become no-ops).

At every **hook** marked below, read and apply the referenced profile section:

| Hook | Where | Profile file § |
|---|---|---|
| Identifier extraction | Ingest step 9 | profile.md §2 |
| Domain source templates | Ingest step 3 | profile-ingest.md §4 |
| Query disambiguation | Query intake | profile-query.md §5 |
| Specialized queries | Query Workflow | profile-query.md §6 |
| Domain lint checks | Lint Workflow | profile.md §7 |
| Domain hard rules | Always-on | profile.md §8 |

## Triggers

`ingest <file>` → Ingest Workflow · `query: <question>` → Query Workflow · `health` → Health Workflow (fast, every session) · `lint` → Lint Workflow (expensive, periodic). Plain-language equivalents count; domain trigger phrases (`profile.md` §1) are equivalent triggers for the workflows they name.

## Directory Layout

```
raw/          # Immutable sources — never modify
wiki/         # Agent owns this layer entirely
  index.md    # Catalog of all pages — update on every ingest
  log.md      # Append-only chronological record
  overview.md # Living synthesis across all sources
  sources/    # One summary page per source document
  entities/   # People, companies, projects, identifiers
  concepts/   # Ideas, frameworks, methods
  syntheses/  # Saved query answers
tools/
  health.py   # Structural checks (deterministic, no LLM)
  search.py   # BM25 over wiki/ + raw/ (file:line provenance, auto-rebuild; identifier fast-path patterns from profile.md §2)
  lint.py     # Structural quality checks (semantic analysis is agent work)
```

## Page Format

Every wiki page uses this frontmatter:

```yaml
---
title: "Page Title"
type: source | entity | concept | synthesis
tags: []
sources: []       # source slugs that inform this page
last_updated: YYYY-MM-DD
---
```

Link pages with `[[PageName]]` wikilinks.

## Ingest Workflow

**Formats:** `.md` ingests directly; markitdown-convertible files (pdf, docx, pptx, xlsx, html, txt, csv, json, xml, rst, rtf, epub, ipynb, yaml/yml, tsv) auto-convert via [markitdown](https://github.com/microsoft/markitdown) — `--no-convert` skips.

Steps (in order):
1. Run `python tools/ingest.py <path>` — prepares the source (auto-converting non-markdown unless `--no-convert`), prints the prepared path/hash plus current wiki context. Read the prepared document fully.
2. Read `wiki/index.md` and `wiki/overview.md` for context
3. **Hook — domain source template:** use the matching template from `profile-ingest.md` §4 if any, otherwise the generic Source Page Format below
4. Write `wiki/sources/<slug>.md` with the selected template
5. Update `wiki/index.md` (Sources section)
6. Update `wiki/overview.md` if the synthesis warrants revision
7. Update/create entity pages for key people, companies, projects
8. Update/create concept pages for key ideas and frameworks
9. **Hook — domain identifiers:** apply `profile.md` §2 — extract domain identifiers (codes, IDs, tags) and ensure entity/concept pages exist for them per that section's rules
10. Flag any contradictions with existing wiki content
11. Append to `wiki/log.md`: `## [YYYY-MM-DD] ingest | <Title>`
12. Run `python tools/ingest.py --validate-only` (broken `[[wikilinks]]`, index coverage); fix anything it reports and print a change summary

### Source Page Format

```markdown
---
title: "Source Title"
type: source
tags: []
date: YYYY-MM-DD
source_file: raw/...
---

## Summary
2–4 sentences.

## Key Claims
- Claim

## Key Quotes
> "Quote" — context

## Connections
- [[PageName]] — how it relates

## Contradictions
- Contradicts [[PageName]] on: ...
```

A matching domain template (`profile.md` §4) replaces this generic one, but `source_file`, `date`, and `[[wikilink]]` conventions still apply.

## Query Workflow

**Intake — Hook — query disambiguation:** match the question against the table in `profile-query.md` §5 first. If it resolves to a specialized query, run that query's steps from `profile-query.md` §6 (with its answer-quality rules and the save offer) instead of the generic steps below. At query time read `profile.md` (§1–§2) and `profile-query.md`; `profile-ingest.md` is ingest-time only.

Generic steps:
1. Run `python tools/search.py "<question keywords>"` — BM25 over `wiki/` + `raw/` returns ranked passages with `path:start-end` line provenance (index auto-rebuilds when files change)
2. Identifier fast-path: identifier-containing queries (patterns defined ONLY in `profile.md` §2 — this engine has none) get exact line hits whose **content** prints inline; a dedicated page (page stem = identifier) and saved synthesis pages whose filename mentions the identifier print their content in the same call — a previously answered question is re-served without re-synthesis. Answer from the search output alone whenever it carries everything needed; open listed slices only for long sections or wide context (`--context N` widens identifier hits). Without a profile the search is pure BM25. Consult `wiki/index.md` only if you need catalog orientation
3. Synthesize a **self-contained** answer: an explanatory body carrying everything the reader needs inline (steps, commands, criteria) — do NOT use `[[wikilinks]]` in the body; inline the linked pages' content instead. Define jargon on first use. List source pages only at the very end as a link-list (e.g. `## Kaynak Sayfalar` / `## Source Pages`) — the only place `[[PageName]]` links appear
4. Ask the user if they want the answer filed as `wiki/syntheses/<slug>.md`

> If the search returns nothing relevant, fall back to the browse flow: read `wiki/index.md`, pick pages from it, read those pages.

## Lint Workflow

Two stages: structural checks run via the tool, semantic analysis is agent work.

**Stage 1 — structural (tool):** run `python tools/lint.py`. Checks:
- **Orphan pages** — no inbound `[[links]]` from other pages
- **Broken links** — `[[WikiLinks]]` pointing to nonexistent pages
- **Missing entity pages** — entities mentioned in 3+ pages but lacking their own page
- **Sparse pages** — fewer than 2 outbound `[[wikilinks]]` (link density budget)

**Stage 2 — semantic (agent):** analyze the wiki yourself — delegate to a subagent for large wikis — and append to the report:
- **Contradictions** — claims conflicting across pages
- **Stale summaries** — pages not updated after newer sources
- **Data gaps** — questions the wiki can't answer; suggest specific new sources
- **Concepts needing depth** — mentioned but thinly covered

**Hook — domain lint checks:** additionally run the checks in `profile.md` §7 (if any).

Output the combined report and ask if the user wants it saved to `wiki/lint-report.md`.

## Health Workflow

Run `python tools/health.py` (`--json` for machine-readable output, `--save` to write `wiki/health-report.md`). Fast structural integrity checks — **zero LLM calls**, safe to run every session:
- **Empty / stub files** — pages with no content beyond frontmatter (rate-limit damage)
- **Index sync** — `wiki/index.md` entries vs actual files on disk
- **Log coverage** — source pages missing a corresponding `ingest` entry in `wiki/log.md`

**Health vs lint:** `health` = structural integrity, free, every session, runs first (pre-flight); `lint` = content quality, costs agent tokens, every 10–15 ingests, after health passes. Run `health` first — linting an empty file wastes tokens.

## Naming Conventions

- Source slugs: `kebab-case` matching source filename
- Entity and concept pages: `TitleCase.md` (e.g. `OpenAI.md`, `RAG.md`)
- Domain identifier pages: exact identifier as filename/wikilink target (rules in `profile.md` §2 and `profile-ingest.md` §3)

## Index Format

```markdown
# Wiki Index

## Overview
- [Overview](overview.md) — living synthesis

## Sources
- [Source Title](sources/slug.md) — one-line summary

## Entities
- [Entity Name](entities/EntityName.md) — one-line description

## Concepts
- [Concept Name](concepts/ConceptName.md) — one-line description

## Syntheses
- [Analysis Title](syntheses/slug.md) — what question it answers
```

## Log Format

`## [YYYY-MM-DD] <operation> | <title>` — operations: `ingest`, `query`, `health`, `lint`.

## Hard Rules

| ID | Rule | Rationale |
|---|---|---|
| HG-WA-01 | Broken `[[wikilinks]]` MUST NOT be auto-resolved by creating pages — report only | Ingest hallucinates wikilinks; auto-creating amplifies noise |
| HG-WA-02 | New commands/workflows MUST NOT duplicate existing coverage — merge into existing workflows | Prevents user confusion |

Link density (fewer than 2 outbound wikilinks) is enforced by `tools/lint.py`. Domain hard rules (`profile.md` §8) bind with the same force as the rules above.
