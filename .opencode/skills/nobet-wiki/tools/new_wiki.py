"""
Scaffold a fresh LLM Wiki instance for a different domain.

The new wiki mirrors this layout: everything the skill needs lives under
.opencode/skills/<skill-name>/ (generic SKILL.md, skeleton profile.md,
tools/, raw/, wiki/, index/), with AGENTS.md at the repository root. The
new wiki is fully standalone: open it in OpenCode and its bundled skill is
auto-discovered.

Usage:

    python <skill>/tools/new_wiki.py <dest> --domain <name> [--skill-name <skill-name>]

Example:

    python <skill>/tools/new_wiki.py C:\\Repos\\finans-wiki --domain finans

(<skill> = this skill's root directory — the parent of tools/.)
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from tools._utils import force_utf8_stdio

force_utf8_stdio()

SKILL_ROOT = Path(__file__).resolve().parent.parent
REPO_ROOT = SKILL_ROOT.parents[2]   # repository root hosting this skill


def engine_skill_name() -> str:
    """Skill identifier declared in this engine's SKILL.md frontmatter."""
    text = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
    for line in text.splitlines():
        if line.startswith("name:"):
            return line.removeprefix("name:").strip().strip('"')
    sys.exit("error: cannot read the skill name from SKILL.md frontmatter")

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

The phrases defined here are the domain source of truth. SKILL.md
(including its frontmatter description) stays domain-free — it is the
generic engine. For reliable triggering from sessions opened outside this
repository, mirror the phrases into ambient instructions: the repo-root
AGENTS.md and/or the machine's global OpenCode instructions
(~/.config/opencode/AGENTS.md, wired via the `instructions` config key).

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

AGENTS_TEMPLATE = """# LLM Wiki

This repository is an agent-maintained knowledge wiki for the **{domain}**
domain. The entire wiki system — skill, tools, sources, knowledge layer —
lives inside the **`{skill_name}` skill** at `.opencode/skills/{skill_name}/`
(SKILL.md = generic engine, profile.md = domain layer). Invoke that skill
for any wiki operation: ingesting files, querying, health/lint checks, or
editing any wiki page (index, log, overview, sources, entities, concepts,
syntheses).

## Hard Rules

- `raw/` is immutable — never modify source documents.
- **HG-WA-01** — broken `[[wikilinks]]` MUST NOT be auto-resolved by creating pages; report only.
- **HG-WA-02** — new commands/workflows MUST NOT duplicate existing coverage; merge instead.
"""


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("dest", type=Path, help="Destination directory (must not already exist)")
    parser.add_argument("--domain", required=True, help="Short domain id used in profile.md (e.g. finans)")
    parser.add_argument("--skill-name",
                        help="Skill directory name in the new repo (default: <domain>-wiki)")
    args = parser.parse_args(argv)

    skill_name = args.skill_name or f"{args.domain}-wiki"
    if "/" in skill_name or "\\" in skill_name or skill_name in (".", ".."):
        sys.exit(f"error: invalid --skill-name {skill_name!r}")

    dest = args.dest
    if dest.exists() and any(dest.iterdir()):
        sys.exit(f"error: {dest} already exists and is not empty")

    dest.mkdir(parents=True)

    # Everything the skill needs goes under .opencode/skills/<skill-name>/.
    skill_dir = dest / ".opencode" / "skills" / skill_name
    skill_dir.mkdir(parents=True)

    # Engine SKILL.md + tools copied wholesale; SKILL.md stays domain-free
    # (domain triggers live in profile.md §1 and are bridged to triggering
    # via ambient instructions — repo AGENTS.md / global OpenCode config —
    # never by editing the engine). Only the skill identifier is re-pointed
    # to the new wiki's own skill name: it appears in the frontmatter `name:`
    # and in the install-path examples throughout SKILL.md.
    engine_name = engine_skill_name()
    skill_md = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
    (skill_dir / "SKILL.md").write_text(skill_md.replace(engine_name, skill_name),
                                        encoding="utf-8")
    shutil.copytree(SKILL_ROOT / "tools", skill_dir / "tools",
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))

    # Skeleton profile.md to fill in.
    (skill_dir / "profile.md").write_text(
        PROFILE_TEMPLATE.format(domain=args.domain), encoding="utf-8")

    # Working directories + cache home.
    (skill_dir / "raw").mkdir()
    (skill_dir / "raw" / ".gitkeep").touch()
    (skill_dir / "wiki").mkdir()
    (skill_dir / "index").mkdir()

    # Ambient instructions for OpenCode sessions opened at the new root.
    repo_agents = REPO_ROOT / "AGENTS.md"
    if repo_agents.exists():
        agents_md = repo_agents.read_text(encoding="utf-8")
        (dest / "AGENTS.md").write_text(agents_md.replace(engine_name, skill_name),
                                        encoding="utf-8")
    else:
        # Skill running from a moved/global location — no repo root beside
        # it to copy AGENTS.md from; write a minimal generic one instead.
        (dest / "AGENTS.md").write_text(
            AGENTS_TEMPLATE.format(domain=args.domain, skill_name=skill_name),
            encoding="utf-8")

    (dest / ".gitignore").write_text(
        "__pycache__/\n*.pyc\nraw/\nwiki/\nindex/\n", encoding="utf-8")

    print(f"New wiki scaffolded at: {dest.resolve()}")
    print(f"Next: fill in  {skill_dir / 'profile.md'}")
    print(f"Then: drop sources into {skill_dir / 'raw'} and open the folder in OpenCode.")


if __name__ == "__main__":
    main()
