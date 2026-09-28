# LLM Wiki

Agent-maintained knowledge wiki: drop source documents into `raw/`, tell the agent to ingest them — it reads them, extracts knowledge, and builds a persistent interlinked wiki in `wiki/`. You never write the wiki by hand.

## How It Works

```
raw/          # Immutable source documents — never modify these
wiki/         # Agent-owned knowledge layer (index, log, overview,
              #   sources/, entities/, concepts/, syntheses/)
tools/        # Deterministic Python utilities (health, lint, search, ingest, refresh)
.opencode/skills/llm-wiki/   # The skill: SKILL.md (engine) + profile files (domain)
```

The agent reads every source, writes structured wiki pages, cross-links them with `[[wikilinks]]`, flags contradictions at ingest time, and keeps a living synthesis in `overview.md`. Unlike RAG, knowledge compiles once and compounds — it is not re-derived at query time.

## Two-Layer Skill

The skill has exactly two layers. Running this engine for a different domain means rewriting only the profile files:

- **`SKILL.md`** — the generic engine: workflows (ingest, query, health, lint), page formats, naming conventions. Identical across every wiki built on it.
- **Profile files** — the domain layer, split by task: `profile.md` (manifest: domain identity, identifier extraction rules, domain lint checks, hard rules), `profile-ingest.md` (specialized page/source templates — here: shift on-call logs), `profile-query.md` (specialized queries).

This repo currently runs the **nobet** profile (Takas Production on-call/shift logs).

## Running Multiple Wikis

One repo = one wiki. To spin up another domain, scaffold a standalone copy — engine and tools are copied as-is, you only fill in the new profile files:

```bash
python tools/new_wiki.py C:\Repos\llm-wiki-finans --domain finans
```

Then drop sources into the new repo's `raw/` and open that folder in OpenCode — its bundled skill (engine + its own profile files) is auto-discovered there.

## Usage

Open in OpenCode and talk to the agent:

```
ingest raw/nobet/2024-q1-log.md       # ingest with auto-conversion (PDF, DOCX, PPTX, ...)
query: JOB04091 neden hata aldı?      # domain lookups per profile-query.md
query: MSCINCOM hataları
health                                # structural check, zero LLM calls
lint                                  # content quality: orphans, contradictions, gaps
```

Queries run over a BM25 passage index (`tools/search.py`) that returns file:line provenance across `wiki/` and `raw/` — the agent reads only the relevant slices instead of whole pages.

## Browse in Obsidian

The wiki is plain markdown with consistent `[[wikilinks]]` + YAML frontmatter — open `wiki/` directly in Obsidian and get a growing knowledge graph for free. Filter `index.md`/`log.md` from Graph View to keep it readable.

## License

MIT — see [LICENSE](LICENSE).
