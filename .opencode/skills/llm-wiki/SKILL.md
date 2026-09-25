---
name: llm-wiki
description: Operate the llm-wiki knowledge base in this repository — ingest source documents from raw/ into structured wiki pages, answer questions from the wiki, run structural health checks, run content-quality lint, and build the knowledge graph. Use whenever the user asks to ingest a file, query the wiki, check wiki health or lint, build or report on the graph, or maintain any wiki layer (index, log, overview, sources, entities, concepts, syntheses).
---

# LLM Wiki — Engine

This skill defines how to operate the knowledge wiki in this repository. Source documents live in `raw/` (immutable — never modify them); you own and maintain the entire `wiki/` layer. No API key or Python scripts are needed for the agent-driven workflows — read, write, and link markdown directly.

## Two-Layer Architecture

This skill is the **generic engine** — it is identical across every wiki built on it. All domain-specific knowledge lives in exactly one file, **`profile.md`** (next to this file). That is the only file you change to run a different domain wiki.

- **SKILL.md** (this file): workflows, page formats, lint/health/graph mechanics. Same for every wiki.
- **profile.md**: domain identity, identifier extraction, specialized page templates, specialized queries, domain lint checks, domain hard rules.

At every **hook** marked below, read `profile.md` and apply the referenced section:

| Hook | Workflow | Profile section |
|---|---|---|
| Domain identifier extraction | Ingest step 8 | §2 |
| Domain source templates | Ingest, source page format | §4 |
| Query disambiguation | Query Workflow, intake | §5 |
| Specialized queries | Query Workflow, specialized | §6 |
| Domain lint checks | Lint Workflow | §7 |
| Domain hard rules | Always-on | §8 |

Re-pointing this repository to another domain = rewriting `profile.md` only; `SKILL.md` and `tools/` stay untouched. If `profile.md` is missing or empty, operate as a pure generic wiki (all hooks become no-ops).

## Triggers

| Trigger | Workflow |
|---|---|
| `ingest <file>` | Ingest Workflow |
| `query: <question>` | Query Workflow |
| `health` | Health Workflow (fast, every session) |
| `lint` | Lint Workflow (expensive, periodic) |
| `build graph` | Graph Workflow |
| `graph report` | Graph Health Report |

Plain English requests mapping to these operations are equivalent to the triggers. Domain-specific trigger phrases (shorthand lookups, domain jargon) are listed in `profile.md` §1 — treat them as equivalent triggers for the workflows they name.

## Directory Layout

```
raw/          # Immutable source documents — never modify these
wiki/         # Agent owns this layer entirely
  index.md    # Catalog of all pages — update on every ingest
  log.md      # Append-only chronological record
  overview.md # Living synthesis across all sources
  sources/    # One summary page per source document
  entities/   # People, companies, projects, products, identifiers
  concepts/   # Ideas, frameworks, methods, theories
  syntheses/  # Saved query answers
graph/        # Auto-generated graph data
tools/        # Standalone Python scripts
  health.py   # Structural checks (deterministic, no LLM calls)
  lint.py     # Content quality checks (uses LLM for semantic analysis)
  build_graph.py  # Knowledge graph generation
```

## Page Format

Every wiki page uses this frontmatter:

```yaml
---
title: "Page Title"
type: source | entity | concept | synthesis
tags: []
sources: []       # list of source slugs that inform this page
last_updated: YYYY-MM-DD
---
```

Use `[[PageName]]` wikilinks to link to other wiki pages.

## Ingest Workflow

**Supported formats:** Markdown (`.md`) is ingested directly. Non-markdown files (`.pdf`, `.docx`, `.pptx`, `.xlsx`, `.html`, `.txt`, `.csv`, `.json`, `.xml`, `.rst`, `.rtf`, `.epub`, `.ipynb`, `.yaml`, `.yml`, `.tsv`, `.wav`, `.mp3`) are auto-converted to markdown via [markitdown](https://github.com/microsoft/markitdown) before ingestion. Use `--no-convert` to skip auto-conversion.

Steps (in order):
1. Read the source document fully (auto-convert if non-markdown)
2. Read `wiki/index.md` and `wiki/overview.md` for current wiki context
3. **Hook — domain source template:** if the source matches a template in `profile.md` §4, use it; otherwise use the generic Source Page Format below
4. Write `wiki/sources/<slug>.md` using the selected template
5. Update `wiki/index.md` — add entry under Sources section
6. Update `wiki/overview.md` — revise synthesis if warranted
7. Update/create entity pages for key people, companies, projects mentioned
8. Update/create concept pages for key ideas and frameworks discussed
9. **Hook — domain identifiers:** apply `profile.md` §2 — extract domain-specific identifiers (codes, IDs, tags) and ensure entity/concept pages exist for them per that section's rules
10. Flag any contradictions with existing wiki content
11. Append to `wiki/log.md`: `## [YYYY-MM-DD] ingest | <Title>`
12. **Post-ingest validation** — check for broken `[[wikilinks]]`, verify all new pages are in `index.md`, print a change summary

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
2–4 sentence summary.

## Key Claims
- Claim 1
- Claim 2

## Key Quotes
> "Quote here" — context

## Connections
- [[EntityName]] — how they relate
- [[ConceptName]] — how it connects

## Contradictions
- Contradicts [[OtherPage]] on: ...
```

A source may qualify for a domain template (`profile.md` §4) — in that case the domain template replaces this generic one, but `source_file`, `date`, and `[[wikilink]]` conventions still apply.

## Query Workflow

**Intake — Hook — query disambiguation:** before anything else, match the question against the disambiguation table in `profile.md` §5. If it resolves to a specialized query, run that query's steps from `profile.md` §6 (applying its answer-quality rules and offering to save to `wiki/syntheses/`) instead of the generic steps below.

Generic steps:
1. Read `wiki/index.md` to identify relevant pages
2. Read those pages
3. Synthesize a **self-contained** answer (answer-quality rules): the body must be explanatory and carry everything the reader needs inline — do NOT use `[[wikilinks]]` in the body; instead inline the relevant content from the linked pages (steps, commands, criteria) so the reader never has to open them. Define jargon on first use. List source pages only at the very end as a link-list (e.g. `## Kaynak Sayfalar` / `## Source Pages`) — that end list is the only place `[[PageName]]` links appear
4. Ask the user if they want the answer filed as `wiki/syntheses/<slug>.md`

## Lint Workflow

Check for:
- **Orphan pages** — wiki pages with no inbound `[[links]]` from other pages
- **Broken links** — `[[WikiLinks]]` pointing to pages that don't exist
- **Contradictions** — claims that conflict across pages
- **Stale summaries** — pages not updated after newer sources
- **Missing entity pages** — entities mentioned in 3+ pages but lacking their own page
- **Sparse pages** — pages with fewer than 2 outbound `[[wikilinks]]` (link density budget)
- **Data gaps** — questions the wiki can't answer; suggest new sources

**Hook — domain lint checks:** additionally run the checks in `profile.md` §7 (if any).

Graph-aware checks (require `graph.json` from `build graph`):
- **Hub stubs** — god nodes (degree > μ+2σ) with thin content (< 500 chars)
- **Fragile bridges** — community pairs connected by only 1 edge
- **Isolated communities** — clusters with zero external connections

Output a lint report and ask if the user wants it saved to `wiki/lint-report.md`.

## Health Workflow

Run: `python tools/health.py` (or `python tools/health.py --json` for machine-readable output)

Fast structural integrity checks — **zero LLM calls**, safe to run every session:
- **Empty / stub files** — pages with no content beyond frontmatter (rate-limit damage)
- **Index sync** — `wiki/index.md` entries vs actual files on disk
- **Log coverage** — source pages missing a corresponding `ingest` entry in `wiki/log.md`

Output a health report. Use `--save` to write to `wiki/health-report.md`.

### Health vs Lint Boundary

| Dimension | `health` | `lint` |
|---|---|---|
| **Scope** | Structural integrity | Content quality |
| **LLM calls** | Zero | Yes (semantic analysis) |
| **Cost** | Free | Tokens |
| **Frequency** | Every session, before other work | Every 10-15 ingests |
| **Checks** | Empty files, index sync, log sync | Orphans, broken links, contradictions, gaps |
| **Tool** | `tools/health.py` | `tools/lint.py` |
| **Run order** | First (pre-flight) | After health passes |

> Run `health` first — linting an empty file wastes tokens.

## Graph Workflow

First try: `python tools/build_graph.py --open`

If Python/deps unavailable, build manually:
1. Search for all `[[wikilinks]]` across wiki pages
2. Build nodes (one per page) and edges (one per link)
3. Infer implicit relationships not captured by wikilinks — tag `INFERRED` with confidence score; low confidence → `AMBIGUOUS`
4. Write `graph/graph.json` with `{nodes, edges, built: date}`
5. Write `graph/graph.html` as a self-contained vis.js visualization

## Graph Health Report

Triggered by `python tools/build_graph.py --report`.

The `--report` flag generates a structured graph health report covering:
- **Health summary** — edges/node ratio, orphan %, community count, link density
- **Orphan nodes** — pages with zero graph connections
- **God nodes** — hub pages with degree > μ+2σ (disproportionate connectivity)
- **Fragile bridges** — community pairs connected by only 1 edge
- **Phantom hubs** — `[[wikilinks]]` referenced by 2+ existing pages but pointing to non-existent pages (page creation signals)

Use `--save` to write the report to `graph/graph-report.md`.

## Naming Conventions

- Source slugs: `kebab-case` matching source filename
- Entity pages: `TitleCase.md` (e.g. `OpenAI.md`, `SamAltman.md`)
- Concept pages: `TitleCase.md` (e.g. `ReinforcementLearning.md`, `RAG.md`)
- Domain identifier pages (e.g. code-ID-named entities or concepts): naming rules come from `profile.md` §2–§3 and always use the exact identifier as the filename/wikilink target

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

`## [YYYY-MM-DD] <operation> | <title>`

Operations: `ingest`, `query`, `health`, `lint`, `graph`, `report`

## Design Constraints (Auto-Linking — Open)

Phase 3 proposes automatic `[[wikilink]]` insertion based on graph analysis. The following hard rules apply:

### Promotion Gate: `draft → stable`
- Auto-linked edges start as `DRAFT` (visible in graph, not written to page body)
- A dedicated `promote` pass validates source grounding + consistency
- Only edges that pass get materialized as `[[wikilinks]]` in the page
- **Link density budget**: a page must have ≥2 outbound wikilinks before promotion

### Hard Rules
| ID | Rule | Rationale |
|---|---|---|
| HG-WA-01 | Graph layer MUST NOT auto-create pages from broken links — report only | LLM ingest produces hallucinated wikilinks; auto-creating amplifies noise |
| HG-WA-02 | New commands/workflows MUST NOT duplicate existing coverage | Prevents user confusion; merge into existing workflows instead |

Domain hard rules (defined in `profile.md` §8) bind with the same force as the rules above.

> This skill file is also injected verbatim into the LLM prompts of `tools/ingest.py` and `tools/query.py` — together with `profile.md`, via `load_schema()` in `tools/_utils.py`. Keep both valid when edited from either side.
