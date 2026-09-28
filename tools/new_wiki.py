"""
E Scaffold a fresh LLM Wiki instance for a different domain.

Copies the generic engine (SKILL.md, tools/, AGENTS.md) into a new directory
and writes skeleton profile files (profile.md manifest + profile-ingest.md +
profile-query.md) to fill in. The new wiki is fully standalone:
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

REPO_ROOT = Path(__file__).parent.parent

PROFILE_TEMPLATE = """---
domain: {domain}
description: "TODO: one-line description of what this wiki covers (drives skill auto-trigger)"
languages: [en]
---

# Domain Profile — {domain}

This file is the manifest of the domain layer for the generic wiki engine
(SKILL.md): identity, identifiers, lint checks and hard rules live here.
Task-specific content lives in sibling files; section numbers are shared
across the three profile files:

| File | Read when | Content |
|---|---|---|
| `profile.md` (this file) | Always | §1 identity/triggers, §2 identifiers (machine-read `identifiers:` block), §7 lint, §8 hard rules |
| `profile-ingest.md` | Ingest only | §3 specialized page templates, §4 domain source templates |
| `profile-query.md` | Query only | §5 query disambiguation, §6 specialized queries |

To run this wiki for a different domain, edit only these three files;
SKILL.md and tools/ stay intact. Empty sections mean the engine falls back
to its generic behavior for that hook.

## 1. Identity & Triggers

TODO: what this wiki covers, example user questions, domain trigger phrases.

## 2. Identifier Extraction

TODO: domain identifiers (codes, IDs, tags) to extract on ingest, the regex
or pattern to match them, when a dedicated page becomes mandatory, and any
reverse-lookup rules (compound references -> identifier). Add the
machine-readable `identifiers:` YAML block here for tools/search.py.

## 7. Domain Lint Checks

TODO: extra lint checks beyond the generic ones. Delete if not needed.

## 8. Domain Hard Rules

TODO: domain hard rules table (same force as HG-WA-01/02 in SKILL.md).
"""

INGEST_TEMPLATE = """# Domain Profile — {domain} · Ingest Layer

Task-specific domain content for ingest time: specialized page templates
(§3) and domain source templates (§4). The manifest is `profile.md`; section
numbers are shared across the three profile files. Read only during ingest.

## 3. Specialized Page Templates

TODO: entity/concept page templates for the identifiers defined in
profile.md §2 (filename convention + frontmatter + sections). Delete if
not needed.

## 4. Domain Source Templates

TODO: specialized source page templates; sources matching them use these
instead of the generic Source Page Format. Delete if not needed.
"""

QUERY_TEMPLATE = """# Domain Profile — {domain} · Query Layer

Task-specific domain content for query time: query disambiguation (§5) and
specialized queries (§6). The manifest is `profile.md`; section numbers are
shared across the three profile files. Read at query time together with
profile.md §1–§2; profile-ingest.md is not needed.

## 5. Query Disambiguation

TODO: table mapping query patterns (codes, free text) to lookups. Delete if
every question is a generic query.

## 6. Specialized Queries

TODO: step-by-step specialized lookups referenced by section 5. Delete if
not needed.
"""


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("dest", type=Path, help="Destination directory (must not already exist)")
    parser.add_argument("--domain", required=True, help="Short domain id used in the profile files (e.g. finans)")
    args = parser.parse_args(argv)

    dest = args.dest
    if dest.exists() and any(dest.iterdir()):
        sys.exit(f"error: {dest} already exists and is not empty")

    dest.mkdir(parents=True)

    # Engine tools (deterministic scripts) — safe to copy wholesale.
    shutil.copytree(REPO_ROOT / "tools", dest / "tools",
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))

    # Skill: generic SKILL.md verbatim + skeleton profile files to fill in.
    skill_dir = dest / ".opencode" / "skills" / "llm-wiki"
    skill_dir.mkdir(parents=True)
    shutil.copyfile(REPO_ROOT / ".opencode" / "skills" / "llm-wiki" / "SKILL.md",
                    skill_dir / "SKILL.md")
    (skill_dir / "profile.md").write_text(
        PROFILE_TEMPLATE.format(domain=args.domain), encoding="utf-8")
    (skill_dir / "profile-ingest.md").write_text(
        INGEST_TEMPLATE.format(domain=args.domain), encoding="utf-8")
    (skill_dir / "profile-query.md").write_text(
        QUERY_TEMPLATE.format(domain=args.domain), encoding="utf-8")

    # Ambient instructions for OpenCode sessions opened at the new root.
    shutil.copyfile(REPO_ROOT / "AGENTS.md", dest / "AGENTS.md")

    # Empty working directories.
    (dest / "raw").mkdir()
    (dest / "raw" / ".gitkeep").touch()
    (dest / "wiki").mkdir()

    (dest / ".gitignore").write_text(
        "tools/__pycache__/\n*.pyc\n", encoding="utf-8")

    print(f"New wiki scaffolded at: {dest.resolve()}")
    print(f"Next: fill in  {skill_dir / 'profile.md'} (+ profile-ingest.md, profile-query.md)")
    print("Then: drop sources into raw/ and open the folder in OpenCode.")


if __name__ == "__main__":
    main()
