#!/usr/bin/env python3
from __future__ import annotations

"""
Lint the LLM Wiki for structural health issues.

Usage:
    python <skill>/tools/lint.py
    python <skill>/tools/lint.py --save          # save lint report to wiki/lint-report.md

(<skill> = this skill's root directory — the parent of tools/. Tools run
from any working directory.)

Structural checks (this tool):
  - Orphan pages (no inbound wikilinks from other pages)
  - Broken wikilinks (pointing to pages that don't exist)
  - Missing entity pages (entities mentioned in 3+ pages but no page)
  - Sparse pages (low outbound link density)

Semantic analysis (contradictions, stale content, data gaps, depth) is
performed by the agent per the SKILL.md Lint Workflow and appended to the
report.
"""

import re
import sys
import argparse
from pathlib import Path
from collections import defaultdict
from datetime import date

# Bootstrap shared utilities
sys.path.insert(0, str(Path(__file__).parent.parent))
from tools._utils import (
    SKILL_ROOT, WIKI_DIR, LOG_FILE,
    read_file, all_wiki_pages, extract_wikilinks, append_log,
)


def page_name_to_path(name: str) -> list[Path]:
    """Try to resolve a [[WikiLink]] to a file path."""
    candidates = []
    for p in all_wiki_pages():
        if p.stem.lower() == name.lower() or p.stem == name:
            candidates.append(p)
    return candidates


def find_orphans(pages: list[Path]) -> list[Path]:
    inbound = defaultdict(int)
    for p in pages:
        content = read_file(p)
        for link in extract_wikilinks(content):
            resolved = page_name_to_path(link)
            for r in resolved:
                inbound[r] += 1
    # overview.md and syntheses/ are entry-point pages discovered via index.md
    # (which is excluded from the link graph), so they cannot have inbound
    # content links by design.
    entry_points = (WIKI_DIR / "syntheses",)
    return [
        p for p in pages
        if inbound[p] == 0
        and p != WIKI_DIR / "overview.md"
        and p.parent not in entry_points
    ]


def find_broken_links(pages: list[Path]) -> list[tuple[Path, str]]:
    broken = []
    for p in pages:
        content = read_file(p)
        for link in extract_wikilinks(content):
            if not page_name_to_path(link):
                broken.append((p, link))
    return broken


def find_missing_entities(pages: list[Path]) -> list[str]:
    """Find entity-like names mentioned in 3+ pages but lacking their own page."""
    mention_counts: dict[str, int] = defaultdict(int)
    existing_pages = {p.stem.lower() for p in pages}
    for p in pages:
        content = read_file(p)
        links = extract_wikilinks(content)
        for link in links:
            if link.lower() not in existing_pages:
                mention_counts[link] += 1
    return [name for name, count in mention_counts.items() if count >= 3]


def check_link_density(pages: list[Path], min_outbound: int = 2) -> list[dict]:
    """Find pages with fewer than min_outbound outgoing wikilinks.

    Pages without enough outgoing connections contribute to wiki fragmentation.
    Excludes overview.md (which is a synthesis page with different linking patterns).
    """
    results = []
    for p in pages:
        if p.name == "overview.md":
            continue
        content = read_file(p)
        links = extract_wikilinks(content)
        # Deduplicate links per page
        unique_links = set(link.lower() for link in links)
        if len(unique_links) < min_outbound:
            results.append({
                "path": str(p.relative_to(SKILL_ROOT)),
                "outbound_links": len(unique_links),
                "links": sorted(unique_links),
            })
    results.sort(key=lambda x: x["outbound_links"])
    return results


def run_lint():
    pages = all_wiki_pages()
    today = date.today().isoformat()

    if not pages:
        print("Wiki is empty. Nothing to lint.")
        return ""

    print(f"Linting {len(pages)} wiki pages...")

    # Deterministic checks
    orphans = find_orphans(pages)
    broken = find_broken_links(pages)
    missing_entities = find_missing_entities(pages)

    print(f"  orphans: {len(orphans)}")
    print(f"  broken links: {len(broken)}")
    print(f"  missing entity pages: {len(missing_entities)}")

    # Link density check
    sparse_pages = check_link_density(pages)
    print(f"  sparse pages (< 2 outbound links): {len(sparse_pages)}")

    # Compose full report
    report_lines = [
        f"# Wiki Lint Report — {today}",
        "",
        f"Scanned {len(pages)} pages.",
        "",
        "## Structural Issues",
        "",
    ]

    if orphans:
        report_lines.append("### Orphan Pages (no inbound links)")
        for p in orphans:
            report_lines.append(f"- `{p.relative_to(SKILL_ROOT)}`")
        report_lines.append("")

    if broken:
        report_lines.append("### Broken Wikilinks")
        for page, link in broken:
            report_lines.append(f"- `{page.relative_to(SKILL_ROOT)}` links to `[[{link}]]` — not found")
        report_lines.append("")

    if missing_entities:
        report_lines.append("### Missing Entity Pages (mentioned 3+ times but no page)")
        heal_cmd = Path(__file__).resolve().parent / "heal.py"
        report_lines.append(f"> [!warning] Action Required\n> Run `python {heal_cmd}` to automatically materialize these missing entity pages.")
        for name in missing_entities:
            report_lines.append(f"- `[[{name}]]`")
        report_lines.append("")

    if not orphans and not broken and not missing_entities and not sparse_pages:
        report_lines.append("No structural issues found.")
        report_lines.append("")

    if sparse_pages:
        report_lines.append(f"### Sparse Pages — Low Outbound Link Density ({len(sparse_pages)} pages)")
        report_lines.append("These pages have fewer than 2 outbound wikilinks. Add connections to prevent orphan accumulation:")
        report_lines.append("")
        report_lines.append("| Page | Outbound Links | Existing Links |")
        report_lines.append("|---|---|---|")
        for sp in sparse_pages:
            existing = ", ".join(f"`[[{l}]]`" for l in sp["links"]) if sp["links"] else "—"
            report_lines.append(f"| `{sp['path']}` | {sp['outbound_links']} | {existing} |")
        report_lines.append("")

    report_lines.append("---")
    report_lines.append("")
    report_lines.append("## Semantic Analysis (agent step)")
    report_lines.append("")
    report_lines.append("Contradictions, stale content, data gaps and thin concepts are analyzed")
    report_lines.append("by the agent per the SKILL.md Lint Workflow and appended here before saving.")

    report = "\n".join(report_lines)
    print("\n" + report)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Lint the LLM Wiki")
    parser.add_argument("--save", action="store_true", help="Save lint report to wiki/lint-report.md")
    args = parser.parse_args()

    report = run_lint()

    if args.save and report:
        report_path = WIKI_DIR / "lint-report.md"
        report_path.write_text(report, encoding="utf-8")
        print(f"\nSaved: {report_path.relative_to(SKILL_ROOT)}")

    today = date.today().isoformat()
    append_log(f"## [{today}] lint | Wiki health check\n\nRan lint. See lint-report.md for details.")
