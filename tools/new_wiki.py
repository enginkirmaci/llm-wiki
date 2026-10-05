"""
E Scaffold a fresh LLM Wiki instance for a different domain.

Copies the generic engine (SKILL.md, tools/, AGENTS.md) into a new directory
and writes a skeleton profile.md to fill in. The new wiki is fully standalone:
open it in OpenCode and its bundled skill is auto-discovered.

Usage:

    python tools/new_wiki.py <dest> --domain <name>

Example:

    python tools/new_wiki.py C:\\Repos\\llm-wiki-finans --domain finans
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from tools._utils import force_utf8_stdio

force_utf8_stdio()

REPO_ROOT = Path(__file__).parent.parent

PROFILE_TEMPLATE = """---
domain: {domain}
description: "TODO: one-line description of what this wiki covers (drives skill auto-trigger)"
languages: [en]
---

# Domain Profile — {domain}

This file is the domain layer of the generic wiki engine (SKILL.md). It is
the ONLY file you edit to define this wiki; SKILL.md and tools/ stay intact.

Fill every section below; empty sections mean the engine falls back to its
generic behavior for that hook.

## 1. Identity & Triggers

TODO: what this wiki covers, example user questions, domain trigger phrases.

## 2. Identifier Extraction

TODO: domain identifiers (codes, IDs, tags) to extract on ingest, the regex
or pattern to match them, when a dedicated page becomes mandatory, and any
reverse-lookup rules (compound references -> identifier).

## 3. Specialized Page Templates

TODO: entity/concept page templates for the identifiers above (filename
convention + frontmatter + sections). Delete if not needed.

## 4. Domain Source Templates

TODO: specialized source page templates; sources matching them use these
instead of the generic Source Page Format.

## 5. Query Disambiguation

TODO: table mapping query patterns (codes, free text) to lookups. Delete if
every question is a generic query.

## 6. Specialized Queries

TODO: step-by-step specialized lookups referenced by section 5. Delete if
not needed.

## 7. Domain Lint Checks

TODO: extra lint checks beyond the generic ones. Delete if not needed.

## 8. Domain Hard Rules

TODO: domain hard rules table (same force as HG-WA-01/02 in SKILL.md).
"""


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("dest", type=Path, help="Destination directory (must not already exist)")
    parser.add_argument("--domain", required=True, help="Short domain id used in profile.md (e.g. finans)")
    args = parser.parse_args(argv)

    dest = args.dest
    if dest.exists() and any(dest.iterdir()):
        sys.exit(f"error: {dest} already exists and is not empty")

    dest.mkdir(parents=True)

    # Engine tools (deterministic scripts) — safe to copy wholesale.
    shutil.copytree(REPO_ROOT / "tools", dest / "tools",
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))

    # Skill: generic SKILL.md verbatim + skeleton profile.md to fill in.
    skill_dir = dest / ".opencode" / "skills" / "llm-wiki"
    skill_dir.mkdir(parents=True)
    shutil.copyfile(REPO_ROOT / ".opencode" / "skills" / "llm-wiki" / "SKILL.md",
                    skill_dir / "SKILL.md")
    (skill_dir / "profile.md").write_text(
        PROFILE_TEMPLATE.format(domain=args.domain), encoding="utf-8")

    # Ambient instructions for OpenCode sessions opened at the new root.
    shutil.copyfile(REPO_ROOT / "AGENTS.md", dest / "AGENTS.md")

    # Empty working directories.
    (dest / "raw").mkdir()
    (dest / "raw" / ".gitkeep").touch()
    (dest / "wiki").mkdir()

    (dest / ".gitignore").write_text(
        "tools/__pycache__/\n*.pyc\n", encoding="utf-8")

    stub = skill_dir / "profile.md"
    print(f"New wiki scaffolded at: {dest.resolve()}")
    print(f"Next: fill in  {dest / '.opencode' / 'skills' / 'llm-wiki' / 'profile.md'}")
    print("Then: drop sources into raw/ and open the folder in OpenCode.")


if __name__ == "__main__":
    main()
