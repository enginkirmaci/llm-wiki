#!/usr/bin/env python3
"""
Prepare source documents for agent-driven ingest and validate the wiki.

The LLM knowledge work (writing pages, updating index/overview, flagging
contradictions) is performed by the agent following the Ingest Workflow in
this skill's SKILL.md. This tool covers only the deterministic
parts:

  - Prints a prepared-source summary (path, hash) plus the consolidated
    wiki context (index, overview, recent sources) for the agent
  - Validates wiki integrity (--validate-only): broken links, index coverage

Markdown (.md) only — convert other formats to markdown before ingesting.

Usage:
    python <skill>/tools/ingest.py <path> [path2 ...]    # prepare sources
    python <skill>/tools/ingest.py --validate-only       # run validation only

(<skill> = this skill's root directory — the parent of tools/. Tools run
from any working directory.)
"""

import sys
from pathlib import Path

# Bootstrap shared utilities
sys.path.insert(0, str(Path(__file__).parent.parent))
from tools._utils import (
    SKILL_ROOT, WIKI_DIR, INDEX_FILE, OVERVIEW_FILE, resolve_input_path,
    read_file, sha256, extract_wikilinks, all_wiki_pages,
)


def build_wiki_context() -> str:
    parts = []
    if INDEX_FILE.exists():
        parts.append(f"## wiki/index.md\n{read_file(INDEX_FILE)}")
    if OVERVIEW_FILE.exists():
        parts.append(f"## wiki/overview.md\n{read_file(OVERVIEW_FILE)}")
    # Include a few recent source pages for contradiction checking
    sources_dir = WIKI_DIR / "sources"
    if sources_dir.exists():
        recent = sorted(sources_dir.glob("*.md"), key=lambda p: p.stat().st_mtime, reverse=True)[:5]
        for p in recent:
            parts.append(f"## {p.relative_to(SKILL_ROOT)}\n{p.read_text(encoding='utf-8')}")
    return "\n\n---\n\n".join(parts)


def validate_ingest(changed_pages: list[str] | None = None) -> dict:
    """Validate wiki integrity after an ingest.

    Checks:
      1. Broken wikilinks in changed pages (or all pages if none specified)
      2. Pages not registered in index.md

    Returns dict with 'broken_links' and 'unindexed' lists.
    """
    existing_pages = {p.stem.lower() for p in all_wiki_pages()}
    index_content = read_file(INDEX_FILE).lower()

    # Determine which pages to scan for broken links
    if changed_pages:
        scan_paths = [WIKI_DIR / p for p in changed_pages if (WIKI_DIR / p).exists()]
    else:
        scan_paths = [p for p in WIKI_DIR.rglob("*.md")
                      if p.name not in ("index.md", "log.md", "lint-report.md")]

    # Check 1: Broken wikilinks
    broken_links = []
    for page_path in scan_paths:
        content = read_file(page_path)
        rel = str(page_path.relative_to(WIKI_DIR))
        for link in extract_wikilinks(content):
            # Normalize: strip paths, check stem only
            link_stem = Path(link).stem.lower() if '/' in link else link.lower()
            if link_stem not in existing_pages:
                broken_links.append((rel, link))

    # Check 2: Unindexed pages (only check changed pages)
    unindexed = []
    for p in (changed_pages or []):
        page_path = WIKI_DIR / p
        if page_path.exists():
            # Check if the page filename appears in index.md
            stem = page_path.stem.lower()
            if stem not in index_content and p not in ("log.md", "overview.md"):
                unindexed.append(p)

    return {"broken_links": broken_links, "unindexed": unindexed}


def ingest(source_path: str):
    source = Path(source_path)
    if not source.exists():
        print(f"Error: file not found: {source_path}")
        sys.exit(1)

    if source.suffix.lower() != ".md":
        print(f"  ⚠️  Skipping {source.name}: only markdown is ingested — convert it to .md first.")
        return

    source_content = source.read_text(encoding="utf-8")
    source_hash = sha256(source_content, truncate=16)

    print(f"\nPrepared: {source.name}  (hash: {source_hash})")
    src = source.resolve()
    print(f"  Path: {src.relative_to(SKILL_ROOT) if src.is_relative_to(SKILL_ROOT) else src}")

    wiki_context = build_wiki_context()
    if wiki_context:
        print("\nCurrent wiki state (index + overview + recent sources):")
        print(wiki_context)

    print("\n→ AGENT TASK: perform the Ingest Workflow (steps 4–12) from")
    print(f"  {SKILL_ROOT / 'SKILL.md'} for this source — write")
    print("  wiki/sources/<slug>.md, update index/overview and entity/concept")
    print("  pages, flag contradictions, append to wiki/log.md — then run")
    print(f"  python {Path(__file__).resolve()} --validate-only.")


if __name__ == "__main__":
    # Handle --validate-only flag
    if len(sys.argv) == 2 and sys.argv[1] == "--validate-only":
        print("Running wiki validation (no ingest)...\n")
        result = validate_ingest()
        if result["broken_links"]:
            print(f"Broken wikilinks: {len(result['broken_links'])}")
            for page, link in result["broken_links"][:20]:
                print(f"  wiki/{page} → [[{link}]]")
            if len(result["broken_links"]) > 20:
                print(f"  ... and {len(result['broken_links']) - 20} more")
        else:
            print("No broken wikilinks found.")
        print()
        index_content = read_file(INDEX_FILE).lower()
        unindexed_all = []
        for p in WIKI_DIR.rglob("*.md"):
            if p.name in ("index.md", "log.md", "lint-report.md", "overview.md"):
                continue
            if p.stem.lower() not in index_content:
                unindexed_all.append(str(p.relative_to(WIKI_DIR)))
        if unindexed_all:
            print(f"Pages not in index.md: {len(unindexed_all)}")
            for up in unindexed_all[:20]:
                print(f"  wiki/{up}")
            if len(unindexed_all) > 20:
                print(f"  ... and {len(unindexed_all) - 20} more")
        else:
            print("All pages are indexed.")
        sys.exit(0)

    # Parse flags
    args = [a for a in sys.argv[1:] if not a.startswith("--")]

    if not args:
        print(f"Usage: python {Path(__file__).resolve()} <path-to-source> [path2 ...] [dir1 ...]")
        print(f"       python {Path(__file__).resolve()} --validate-only")
        print("\nOnly markdown (.md) files are ingested — convert other formats first.")
        sys.exit(1)

    paths_to_process = []
    for arg in args:
        p = resolve_input_path(Path(arg))
        if p.is_file():
            if p.suffix.lower() == ".md":
                paths_to_process.append(p)
            else:
                print(f"  ⚠️  Skipping non-markdown file: {p.name} — convert to .md first")
        elif p.is_dir():
            for f in p.rglob("*"):
                if f.is_file() and f.suffix.lower() == ".md":
                    paths_to_process.append(f)
        else:
            import glob
            for f in glob.glob(arg, recursive=True):
                g_p = Path(f)
                if g_p.is_file() and g_p.suffix.lower() == ".md":
                    paths_to_process.append(g_p)

    # Deduplicate while preserving order
    unique_paths = []
    seen = set()
    for p in paths_to_process:
        abs_p = p.resolve()
        if abs_p not in seen:
            seen.add(abs_p)
            unique_paths.append(p)

    if not unique_paths:
        print("Error: no markdown files found to ingest.")
        sys.exit(1)

    if len(unique_paths) > 1:
        print(f"Batch mode: found {len(unique_paths)} files to prepare.")

    for p in unique_paths:
        ingest(str(p))
