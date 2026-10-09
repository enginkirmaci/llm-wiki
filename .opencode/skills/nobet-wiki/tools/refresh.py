#!/usr/bin/env python3
"""
Report stale source pages by comparing raw document hashes against stored
hashes, and mark re-ingested sources as fresh.

The re-ingest itself is the agent's job (Ingest Workflow in SKILL.md).
After re-ingesting changed sources, run with --mark-refreshed to record
the new raw hashes so they stop showing up as stale.

Usage:
    python <skill>/tools/refresh.py                        # report stale sources
    python <skill>/tools/refresh.py --force                # list all sources, not only stale ones
    python <skill>/tools/refresh.py --page sources/X       # scope to a specific page
    python <skill>/tools/refresh.py --mark-refreshed       # record current raw hashes as fresh

(<skill> = this skill's root directory — the parent of tools/. Tools run
from any working directory.)
"""

import sys
import json
import re
from pathlib import Path
from datetime import date

# Bootstrap shared utilities
sys.path.insert(0, str(Path(__file__).parent.parent))
from tools._utils import SKILL_ROOT, INDEX_CACHE_DIR, WIKI_DIR, RAW_DIR, read_file, sha256

SOURCES_DIR = WIKI_DIR / "sources"
REFRESH_CACHE = INDEX_CACHE_DIR / ".refresh_cache.json"


def load_refresh_cache() -> dict:
    if REFRESH_CACHE.exists():
        try:
            return json.loads(REFRESH_CACHE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, IOError):
            return {}
    return {}


def save_refresh_cache(cache: dict):
    REFRESH_CACHE.parent.mkdir(parents=True, exist_ok=True)
    REFRESH_CACHE.write_text(json.dumps(cache, indent=2, ensure_ascii=False), encoding="utf-8")


def extract_source_file(content: str) -> str | None:
    """Extract source_file from YAML frontmatter."""
    match = re.search(r'^source_file:\s*(.+)$', content, re.MULTILINE)
    if match:
        return match.group(1).strip().strip('"').strip("'")
    return None


def find_stale_sources(force: bool = False) -> list[tuple[Path, Path]]:
    """Return list of (wiki_source_page, raw_document) pairs that need refresh."""
    cache = load_refresh_cache()
    stale = []

    if not SOURCES_DIR.exists():
        return stale

    for wiki_page in sorted(SOURCES_DIR.glob("*.md")):
        content = read_file(wiki_page)
        source_file = extract_source_file(content)
        if not source_file:
            continue

        raw_path = SKILL_ROOT / source_file
        if not raw_path.exists():
            # Try relative to raw/
            raw_path = RAW_DIR / source_file
            if not raw_path.exists():
                continue

        raw_content = read_file(raw_path)
        current_hash = sha256(raw_content, truncate=16)
        cached_hash = cache.get(str(raw_path))

        if force or cached_hash != current_hash:
            stale.append((wiki_page, raw_path))

    return stale


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Report stale wiki source pages")
    parser.add_argument("--force", action="store_true", help="List all sources, not only stale ones")
    parser.add_argument("--page", type=str, help="Scope to a specific wiki source page (e.g., sources/my-page)")
    parser.add_argument("--mark-refreshed", action="store_true",
                        help="Record current raw hashes as fresh (run after re-ingesting)")
    args = parser.parse_args()

    if args.page:
        # Scope to a single specific page
        wiki_page = WIKI_DIR / args.page
        if not wiki_page.suffix:
            wiki_page = wiki_page.with_suffix(".md")
        if not wiki_page.exists():
            print(f"Page not found: {wiki_page}")
            sys.exit(1)
        content = read_file(wiki_page)
        source_file = extract_source_file(content)
        if not source_file:
            print(f"No source_file found in frontmatter of {wiki_page.name}")
            sys.exit(1)
        raw_path = SKILL_ROOT / source_file
        if not raw_path.exists():
            raw_path = RAW_DIR / source_file
        if not raw_path.exists():
            print(f"Raw document not found: {source_file}")
            sys.exit(1)
        if args.mark_refreshed:
            stale = [(wiki_page, raw_path)]
        else:
            cache = load_refresh_cache()
            if args.force or cache.get(str(raw_path)) != sha256(read_file(raw_path), truncate=16):
                stale = [(wiki_page, raw_path)]
            else:
                print(f"{wiki_page.name} is up to date.")
                return
    else:
        stale = find_stale_sources(force=args.force)

    if not stale:
        print("All source pages are up to date. Nothing to refresh.")
        return

    if args.mark_refreshed:
        cache = load_refresh_cache()
        for wiki_page, raw_path in stale:
            cache[str(raw_path)] = sha256(read_file(raw_path))
        save_refresh_cache(cache)
        print(f"Marked {len(stale)} source(s) as refreshed.")
        return

    print(f"Found {len(stale)} stale source page(s):")
    for wiki_page, raw_path in stale:
        print(f"  • {wiki_page.name} ← {raw_path.relative_to(SKILL_ROOT)}")

    print("\n→ Re-ingest the changed sources via the Ingest Workflow (SKILL.md),")
    print(f"  then run: python {Path(__file__).resolve()} --mark-refreshed")


if __name__ == "__main__":
    main()
