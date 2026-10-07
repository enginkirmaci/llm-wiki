# LLM Wiki

Agent-maintained knowledge wiki: drop source documents into the wiki's `raw/` layer, tell the agent to ingest them — it reads them, extracts knowledge, and builds a persistent interlinked wiki in `wiki/`. You never write the wiki by hand. Everything the wiki needs — engine, tools, sources, knowledge layer — lives inside the skill at `.opencode/skills/llm-wiki/`.

## How It Works

```
.opencode/skills/llm-wiki/   # The whole wiki system — everything the skill needs
  SKILL.md                   # The engine (generic)
  profile.md                 # The domain layer (this repo: nobet shift on-call logs)
  tools/                     # Deterministic Python utilities (health, lint, search, ingest, refresh)
  raw/                       # Immutable source documents (gitignored)
  wiki/                      # Agent-owned knowledge layer (index, log, overview,
                             #   sources/, entities/, concepts/, syntheses/)
  index/                     # Search/refresh caches (gitignored)
```

The agent reads every source, writes structured wiki pages, cross-links them with `[[wikilinks]]`, flags contradictions at ingest time, and keeps a living synthesis in `overview.md`. Unlike RAG, knowledge compiles once and compounds — it is not re-derived at query time.

## Two-Layer Skill

The skill has exactly two layers. Running this engine for a different domain means rewriting one file:

- **`SKILL.md`** — the generic engine: workflows (ingest, query, health, lint), page formats, naming conventions. Identical across every wiki built on it.
- **`profile.md`** — the domain layer: domain identity, identifier extraction rules (here: JOB IDs and appl codes), specialized templates (here: shift on-call logs), specialized queries, domain lint checks and hard rules.

This repo currently runs the **nobet** profile (Takas Production on-call/shift logs).

## Running Multiple Wikis

One repo = one wiki. To spin up another domain, scaffold a standalone copy — engine and tools are copied as-is into the new wiki's skill directory, you only fill in the new `profile.md`:

```bash
python .opencode/skills/llm-wiki/tools/new_wiki.py C:\Repos\llm-wiki-finans --domain finans
```

Then drop sources into the new wiki's `raw/` and open that folder in OpenCode — its bundled skill (engine + its own `profile.md`) is auto-discovered there.

## Usage

Open in OpenCode and talk to the agent:

```
ingest raw/nobet/2024-q1-log.md       # ingest with auto-conversion (PDF, DOCX, PPTX, ...)
query: JOB04091 neden hata aldı?      # domain lookups per profile.md
query: MSCINCOM hataları
health                                # structural check, zero LLM calls
lint                                  # content quality: orphans, contradictions, gaps
```

Queries run over a BM25 passage index (`.opencode/skills/llm-wiki/tools/search.py`) that returns file:line provenance across `wiki/` and `raw/` — the agent reads only the relevant slices instead of whole pages.

## Browse in Obsidian

The wiki is plain markdown with consistent `[[wikilinks]]` + YAML frontmatter — open `.opencode/skills/llm-wiki/wiki/` directly in Obsidian and get a growing knowledge graph for free. Filter `index.md`/`log.md` from Graph View to keep it readable.

## License

MIT — see [LICENSE](LICENSE).
