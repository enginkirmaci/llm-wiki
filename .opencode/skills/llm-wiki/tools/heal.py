#!/usr/bin/env python3
"""
Missing Entity Page Helper

Detects entities referenced by 3+ wiki pages that lack their own page,
and reports each one with the pages mentioning it.

The agent writes the entity pages themselves (entity page format: SKILL.md),
optionally delegating each page to a subagent. Re-run lint afterwards to
confirm the gaps are closed.

Usage:
    python .opencode/skills/llm-wiki/tools/heal.py
"""

import re
import sys
from pathlib import Path

# Bootstrap shared utilities
sys.path.insert(0, str(Path(__file__).parent.parent))
from tools._utils import SKILL_ROOT, WIKI_DIR, all_wiki_pages
from tools.lint import find_missing_entities

ENTITIES_DIR = WIKI_DIR / "entities"


def sanitize_filename(name: str) -> str:
    """Strip characters that are unsafe in filenames.

    Removes path separators, null bytes, and leading dots to prevent
    directory traversal when deriving filenames from wiki link names.
    """
    original = name
    name = re.sub(r"[/\\:\0]", "", name)
    name = name.lstrip(".")
    name = "_".join(name.split())
    if not name:
        raise ValueError(f"Entity name became empty after sanitization: {original!r}")
    return name


def search_sources(entity: str, pages: list[Path]) -> list[Path]:
    """Find up to 15 pages where this entity is mentioned natively."""
    sources = []
    for p in pages:
        if "entities" not in str(p.parent) and "concepts" not in str(p.parent):
            content = p.read_text(encoding="utf-8")
            if entity.lower() in content.lower():
                sources.append(p)
    return sources[:15]


def heal_missing_entities():
    pages = all_wiki_pages()
    missing_entities = find_missing_entities(pages)

    if not missing_entities:
        print("No missing entity pages — every referenced entity has a page!")
        return

    print(f"Found {len(missing_entities)} missing entity nodes. Agent tasks:")

    for entity in missing_entities:
        sources = search_sources(entity, pages)
        print(f"\n=== AGENT TASK: {entity} ===")
        print(f"  Write wiki/entities/{sanitize_filename(entity)}.md")
        print("  (entity page format: SKILL.md Page Format)")
        print(f"  Referenced by {len(sources)} page(s):")
        for s in sources:
            print(f"    - {s.relative_to(SKILL_ROOT)}")

    print(f"\n{len(missing_entities)} entity page(s) to write. Re-run lint afterwards to confirm.")


if __name__ == "__main__":
    heal_missing_entities()
