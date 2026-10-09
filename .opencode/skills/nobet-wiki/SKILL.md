---
name: nobet-wiki
description: "Operate the nobet-wiki knowledge base — ingest markdown source documents from raw/ into structured wiki pages, answer questions from the wiki, run structural health checks, and run content-quality lint. Use whenever the user asks to ingest a file, query the wiki, check wiki health or lint, or maintain any wiki layer (index, log, overview, sources, entities, concepts, syntheses). This wiki's domain and its trigger phrases are defined in profile.md §1."
---

# LLM Wiki — Engine

This skill defines how to operate an agent-maintained knowledge wiki. Everything the skill needs lives inside its own directory: `profile.md` next to this file, plus `tools/`, `raw/`, and `wiki/`. The skill may be installed as a **project skill** (`.opencode/skills/nobet-wiki/`) or **globally** (`~/.config/opencode/skills/nobet-wiki/` on Linux/macOS — a symlink; `%USERPROFILE%\.config\opencode\skills\nobet-wiki\` on Windows — a junction) — both expose the same files. Source documents in `raw/` are immutable — never modify them; you own and maintain the entire `wiki/` layer. No API key or LLM calls are needed for the agent-driven workflows — you read, write, and link markdown directly, assisted by deterministic helpers under `tools/`.

**Command convention:** tool commands below are written as `python <skill>/tools/<script>.py`, where `<skill>` is this skill's own directory — the folder containing this SKILL.md (e.g. `~/.config/opencode/skills/nobet-wiki` for the global install, `.opencode/skills/nobet-wiki` for a project install; on Windows `%USERPROFILE%\.config\opencode\skills\nobet-wiki`, and PowerShell expands `~` the same way). The tools are stdlib-only (zero dependencies — nothing to install), cross-platform, and resolve `profile.md`, `raw/`, `wiki/`, and `index/` from their own location, so every command runs from any working directory on any OS. Only input document paths come from your current directory: absolute and existing relative paths pass through, and skill-relative paths like `raw/foo.md` also work.

## Two-Layer Architecture

This skill is the **generic engine** — it is identical across every wiki built on it. All domain-specific knowledge lives in exactly one file, **`profile.md`** (next to this file). That is the only file you change to run a different domain wiki.

- **SKILL.md** (this file): workflows, page formats, lint/health mechanics. Same for every wiki.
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

Plain English requests mapping to these operations are equivalent to the triggers. Domain-specific trigger phrases (shorthand lookups, domain jargon) are listed in `profile.md` §1 — treat them as equivalent triggers for the workflows they name.

## Directory Layout

Everything lives inside this skill's own directory (`<skill>`); paths below are relative to it:

```
SKILL.md     # This engine file (generic — identical across every wiki)
profile.md   # Domain layer — the single file that defines this wiki
tools/       # Deterministic Python scripts
  health.py  # Structural checks (deterministic, no LLM calls)
  search.py  # BM25 passage search over wiki/ + raw/ (file:line provenance, auto-rebuilding index; identifier fast-path patterns come from profile.md §2)
  lint.py    # Structural quality checks (semantic analysis is agent work)
raw/         # Immutable source documents — never modify these
wiki/        # Agent owns this layer entirely
  index.md   # Catalog of all pages — update on every ingest
  log.md     # Append-only chronological record
  overview.md# Living synthesis across all sources
  sources/   # One summary page per source document
  entities/  # People, companies, projects, products, identifiers
  concepts/  # Ideas, frameworks, methods, theories
  syntheses/ # Saved query answers
index/       # Cache home (.search_index.json, .refresh_cache.json) — gitignored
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

**Supported formats:** Markdown (`.md`) only — convert other formats (PDF, DOCX, …) to markdown before ingesting.

Steps (in order):
1. Prepare the source: run `python <skill>/tools/ingest.py <path>` — it prints the prepared path/hash plus the current wiki context. Then read the prepared document fully.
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
12. **Post-ingest validation** — run `python <skill>/tools/ingest.py --validate-only` (checks broken `[[wikilinks]]` and index coverage); fix anything it reports and print a change summary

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

**Intake — Hook — query disambiguation:** before anything else, match the question against the disambiguation table in `profile.md` §5. If it resolves to a specialized query, run that query's steps from `profile.md` §6 (applying its answer-quality rules and offering to save to `wiki/syntheses/`) instead of the generic steps below. At query time read only `profile.md` §5–§6 — the other sections are ingest/lint-time and need not be loaded.

Generic steps:
1. Run `python <skill>/tools/search.py "<question keywords>"` — BM25 over `wiki/` + `raw/` returns ranked passages with `path:start-end` line provenance (the index auto-rebuilds when files change)
2. Identifier fast-path: queries containing the domain's identifiers (patterns defined ONLY in `profile.md` §2 — this engine has none) get exact line hits whose **content** is printed inline, and an identifier matching a dedicated page (a page whose stem equals the identifier, e.g. an entity page named after it) prints that page's content too — as do saved synthesis pages whose filename mentions the identifier, so a previously answered question is served in the same single call — answer from the search output alone whenever it already carries everything needed; open listed slices only when the snippets are insufficient (long sections, wide context — `--context N` widens identifier hits). Without a profile the search is pure BM25. Consult `wiki/index.md` only if you need catalog orientation
3. Synthesize a **self-contained** answer (answer-quality rules): the body must be explanatory and carry everything the reader needs inline — do NOT use `[[wikilinks]]` in the body; instead inline the relevant content from the linked pages (steps, commands, criteria) so the reader never has to open them. Define jargon on first use. List source pages only at the very end as a link-list (e.g. `## Kaynak Sayfalar` / `## Source Pages`) — that end list is the only place `[[PageName]]` links appear
4. Ask the user if they want the answer filed as `wiki/syntheses/<slug>.md`

> If the search returns nothing relevant, fall back to the browse flow: read `wiki/index.md`, pick pages from it, and read those pages.

## Lint Workflow

Two stages: structural checks run via the tool, semantic analysis is agent work.

**Stage 1 — structural (tool):** run `python <skill>/tools/lint.py`. It checks:
- **Orphan pages** — wiki pages with no inbound `[[links]]` from other pages
- **Broken links** — `[[WikiLinks]]` pointing to pages that don't exist
- **Missing entity pages** — entities mentioned in 3+ pages but lacking their own page
- **Sparse pages** — pages with fewer than 2 outbound `[[wikilinks]]` (link density budget)

**Stage 2 — semantic (agent):** analyze the wiki yourself — delegate to a subagent for large wikis — and append these sections to the report:
- **Contradictions** — claims that conflict across pages
- **Stale summaries** — pages not updated after newer sources
- **Data gaps** — questions the wiki can't answer; suggest specific new sources
- **Concepts needing depth** — mentioned but thinly covered

**Hook — domain lint checks:** additionally run the checks in `profile.md` §7 (if any).

Output the combined report and ask if the user wants it saved to `wiki/lint-report.md`.

## Health Workflow

Run: `python <skill>/tools/health.py` (or `python <skill>/tools/health.py --json` for machine-readable output)

Fast structural integrity checks — **zero LLM calls**, safe to run every session:
- **Empty / stub files** — pages with no content beyond frontmatter (rate-limit damage)
- **Index sync** — `wiki/index.md` entries vs actual files on disk
- **Log coverage** — source pages missing a corresponding `ingest` entry in `wiki/log.md`

Output a health report. Use `--save` to write to `wiki/health-report.md`.

### Health vs Lint Boundary

| Dimension | `health` | `lint` |
|---|---|---|
| **Scope** | Structural integrity | Content quality |
| **LLM calls** | Zero | Structural via tool; semantic sections by agent |
| **Cost** | Free | Tokens |
| **Frequency** | Every session, before other work | Every 10-15 ingests |
| **Checks** | Empty files, index sync, log sync | Orphans, broken links, contradictions, gaps |
| **Tool** | `tools/health.py` | `tools/lint.py` |
| **Run order** | First (pre-flight) | After health passes |

> Run `health` first — linting an empty file wastes tokens.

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

Operations: `ingest`, `query`, `health`, `lint`

## Hard Rules

| ID | Rule | Rationale |
|---|---|---|
| HG-WA-01 | Broken `[[wikilinks]]` MUST NOT be auto-resolved by creating pages — report only | LLM ingest produces hallucinated wikilinks; auto-creating amplifies noise |
| HG-WA-02 | New commands/workflows MUST NOT duplicate existing coverage | Prevents user confusion; merge into existing workflows instead |

Link density (fewer than 2 outbound wikilinks on a page) is enforced by `tools/lint.py`. Domain hard rules (defined in `profile.md` §8) bind with the same force as the rules above.

> The Python tools are deterministic helpers (conversion, validation, structural checks, search) — every knowledge step in the workflows above is performed by you, the agent.
