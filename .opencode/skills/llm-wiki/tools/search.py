#!/usr/bin/env python3
"""
BM25 passage search over the wiki and raw source layers.

Deterministic helper — no LLM calls. Indexes every markdown page in wiki/
(meta pages excluded) and every markdown document in raw/, split into
heading sections (long sections are windowed), and ranks passages with
BM25. Every passage carries file + line-range provenance so the agent can
read only the relevant slices instead of whole pages or grep fan-out.

Domain identifier fast-path: identifier patterns are defined by the wiki's
profile.md (machine-readable `identifiers:` block in §2 — the ONLY place
domain identifiers are defined; this tool contains none). Queries containing
those identifiers additionally get exact case-sensitive line hits across
both layers, with the matched lines' CONTENT printed so a lookup can
usually be answered from the search output alone; use --context N to widen
each hit with N surrounding lines (merged ranges). When an identifier
matches a dedicated wiki page (a page whose stem equals the identifier),
that page's content is printed inline as well — and so is the content of
saved synthesis pages whose filename mentions the identifier, so a
previously answered question is served in the same single call. Without a
profile (or identifiers block) the search is pure BM25.

The index is cached at index/.search_index.json (inside the skill directory)
and silently rebuilds whenever any indexed file's hash changes (single hash
standard: sha256, 16 chars).

Usage:
    python .opencode/skills/llm-wiki/tools/search.py "<query>"              # BM25 passages (+ fast-path)
    python .opencode/skills/llm-wiki/tools/search.py "<code> <step>"        # joined identifier forms per profile
    python .opencode/skills/llm-wiki/tools/search.py "free text query" --layer raw --top 5
    python .opencode/skills/llm-wiki/tools/search.py "<identifier>" --context 3  # widen hit context
    python .opencode/skills/llm-wiki/tools/search.py "..." --json           # machine-readable output
    python .opencode/skills/llm-wiki/tools/search.py "..." --rebuild        # force full index rebuild

Exit codes: 0 normal (including "no results" — that is an answer),
1 on usage error.
"""

import sys
import json
import math
import re
import argparse
import unicodedata
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from tools._utils import SKILL_ROOT, INDEX_CACHE_DIR, PROFILE_FILE, RAW_DIR, read_file, sha256, all_wiki_pages

SEARCH_CACHE = INDEX_CACHE_DIR / ".search_index.json"
CACHE_VERSION = 1
K1, B = 1.5, 0.75
SECTION_MAX_LINES = 120
WINDOW_LINES = 60
WINDOW_OVERLAP = 10
SNIPPET_CHARS = 200
MAX_IDENTIFIERS = 5
MAX_LINES_PER_FILE = 20
MAX_CONTEXT_LINES = 80   # cap on printed content lines per file
MAX_PAGE_LINES = 80      # cap on dedicated-page content printed inline
MAX_SYNTH_PAGES = 2      # cap on synthesis pages inlined per identifier
LINE_PRINT_MAX = 240     # per-line truncation when printing hit content

HEADING_RE = re.compile(r"^(#{1,6})\s+(.*)$")


def collect_files():
    """All indexable markdown files as (path, layer) pairs."""
    files = [(p, "wiki") for p in all_wiki_pages(extra_exclude={"health-report.md"})]
    files += [(p, "raw") for p in sorted(RAW_DIR.glob("*.md"))]
    return files


def build_passages(rel: str, layer: str, text: str) -> list[dict]:
    """Split one document into passages, keeping absolute line numbers."""
    lines = text.splitlines()
    body_start = 0
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                body_start = i + 1
                break
    body = lines[body_start:]

    sections = []  # (heading_path, start_idx, end_idx) over body
    stack = []
    cur_start, cur_heading = 0, ""
    for idx, line in enumerate(body):
        m = HEADING_RE.match(line)
        if not m:
            continue
        if idx > cur_start:
            sections.append((cur_heading, cur_start, idx))
        level, title = len(m.group(1)), m.group(2).strip()
        stack = [(l, t) for (l, t) in stack if l < level] + [(level, title)]
        cur_heading = " > ".join(t for _, t in stack)
        cur_start = idx
    if cur_start < len(body):
        sections.append((cur_heading, cur_start, len(body)))

    passages = []
    for heading, a, b in sections:
        chunk = body[a:b]
        if not any(l.strip() for l in chunk):
            continue
        if b - a > SECTION_MAX_LINES:
            step = WINDOW_LINES - WINDOW_OVERLAP
            for w in range(0, b - a, step):
                if w > 0 and w + WINDOW_OVERLAP >= b - a:
                    continue  # remnant fully covered by the previous window
                window = chunk[w:w + WINDOW_LINES]
                if not any(l.strip() for l in window):
                    continue
                passages.append({
                    "path": rel, "layer": layer, "heading": heading,
                    "start": body_start + a + w + 1,
                    "end": body_start + a + w + len(window),
                    "text": "\n".join(window).strip("\n"),
                })
        else:
            passages.append({
                "path": rel, "layer": layer, "heading": heading,
                "start": body_start + a + 1,
                "end": body_start + b,
                "text": "\n".join(chunk).strip("\n"),
            })
    return passages


def tokenize(text: str) -> list[str]:
    norm = unicodedata.normalize("NFC", text).lower()
    return re.findall(r"\w+", norm, re.UNICODE)


def build_index(docs: list[tuple[str, str, str]]) -> dict:
    """docs: (rel_path, layer, text) -> full index dict."""
    passages = []
    for rel, layer, text in docs:
        passages.extend(build_passages(rel, layer, text))

    postings: dict[str, list[list[int]]] = {}
    lengths = []
    for pid, p in enumerate(passages):
        tokens = tokenize(p["text"])
        lengths.append(len(tokens))
        for term, tf in Counter(tokens).items():
            postings.setdefault(term, []).append([pid, tf])
    avgdl = (sum(lengths) / len(lengths)) if lengths else 1.0
    return {
        "version": CACHE_VERSION,
        "files": {rel: sha256(text, truncate=16) for rel, _, text in docs},
        "passages": passages,
        "postings": postings,
        "lengths": lengths,
        "avgdl": avgdl,
    }


def load_or_build(files, force: bool = False) -> tuple[dict, bool, list]:
    """Return (index, rebuilt, docs). Rehashes files; rebuilds + saves on mismatch.

    docs is the (rel_path, layer, text) list — reused by the identifier scan
    so files are read exactly once per query.
    """
    docs, manifest = [], {}
    for path, layer in files:
        text = read_file(path)
        rel = path.relative_to(SKILL_ROOT).as_posix()
        docs.append((rel, layer, text))
        manifest[rel] = sha256(text, truncate=16)

    if not force and SEARCH_CACHE.exists():
        try:
            cache = json.loads(SEARCH_CACHE.read_text(encoding="utf-8"))
            if cache.get("version") == CACHE_VERSION and cache.get("files") == manifest:
                return cache, False, docs
        except (json.JSONDecodeError, OSError):
            pass

    index = build_index(docs)
    SEARCH_CACHE.parent.mkdir(parents=True, exist_ok=True)
    SEARCH_CACHE.write_text(
        json.dumps(index, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
    print(f"search: index rebuilt — {len(index['passages'])} passages, "
          f"{len(manifest)} files", file=sys.stderr)
    return index, True, docs


def bm25_rank(index: dict, query: str, top: int, layer: str | None) -> list[tuple[int, float]]:
    qtokens = tokenize(query)
    if not qtokens:
        return []
    n = len(index["passages"])
    avgdl = index["avgdl"] or 1.0
    lengths = index["lengths"]
    scores: dict[int, float] = {}
    for term, qtf in Counter(qtokens).items():
        plist = index["postings"].get(term)
        if not plist:
            continue
        df = len(plist)
        idf = math.log(1.0 + (n - df + 0.5) / (df + 0.5))
        for pid, tf in plist:
            if layer and index["passages"][pid]["layer"] != layer:
                continue
            denom = tf + K1 * (1.0 - B + B * lengths[pid] / avgdl)
            scores[pid] = scores.get(pid, 0.0) + qtf * idf * tf * (K1 + 1.0) / denom
    return sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))[:top]


def _unquote(s: str) -> str:
    s = s.strip()
    if len(s) >= 2 and s[0] == s[-1] and s[0] in "'\"":
        return s[1:-1]
    return s


def load_identifier_specs(path: Path = PROFILE_FILE) -> list[dict]:
    """Parse the machine-readable `identifiers:` block from profile.md.

    The domain's identifier patterns live ONLY here (profile.md §2); this
    tool applies whatever the block declares. Format: each `- pattern:` item
    extracts scan candidates from the query; `join: ['{1}-{2}', ...]`
    derives literals from capture groups ({1} = group 1); `exclude:` drops
    candidates that fullmatch it. A missing profile/block yields [] — the
    search then runs as pure BM25. Malformed regexes are skipped with a
    stderr warning instead of failing the query.
    """
    text = read_file(path)
    block = None
    for m in re.finditer(r"```[^\n]*\n(.*?)```", text, re.DOTALL):
        if re.search(r"^identifiers:\s*$", m.group(1), re.MULTILINE):
            block = m.group(1)
            break
    if block is None:
        return []

    specs, cur = [], None
    for line in block.splitlines():
        pm = re.match(r"^\s*-\s+pattern:\s*(.+?)\s*$", line)
        if pm:
            cur = {"pattern": _unquote(pm.group(1))}
            specs.append(cur)
            continue
        if cur is None:
            continue
        jm = re.match(r"^\s+join:\s*\[(.*?)\]\s*$", line)
        if jm:
            cur["join"] = [_unquote(t) for t in jm.group(1).split(",") if t.strip()]
            continue
        em = re.match(r"^\s+exclude:\s*(.+?)\s*$", line)
        if em:
            cur["exclude"] = _unquote(em.group(1))

    out = []
    for spec in specs:
        try:
            out.append({
                "pattern": spec["pattern"],
                "join": spec.get("join"),
                "re": re.compile(spec["pattern"]),
                "exclude_re": re.compile(spec["exclude"]) if spec.get("exclude") else None,
            })
        except re.error as e:
            print(f"search: ignoring bad identifier pattern {spec['pattern']!r}: {e}",
                  file=sys.stderr)
    return out


def extract_identifiers(query: str, specs: list[dict]) -> list[str]:
    """Extract exact-scan identifier strings, in profile-declared order.

    Each spec's pattern matches the query; a match yields its full text, or
    one candidate per join template ({N} expands to capture group N).
    Duplicates are dropped; the MAX_IDENTIFIERS cap bounds the scan.
    """
    ids: list[str] = []
    for spec in specs:
        for m in spec["re"].finditer(query):
            if spec.get("join"):
                cands = [re.sub(r"\{(\d+)\}", lambda g: m.group(int(g.group(1))) or "",
                                tmpl)
                         for tmpl in spec["join"]]
            else:
                cands = [m.group(0)]
            for c in cands:
                if spec["exclude_re"] and spec["exclude_re"].fullmatch(c):
                    continue
                if c not in ids:
                    ids.append(c)
    return ids[:MAX_IDENTIFIERS]


def merge_ranges(lines: list[int], context: int) -> list[list[int]]:
    """Merge 1-based hit lines, each widened by ±context, into inclusive ranges."""
    if not lines:
        return []
    expanded = [[max(1, n - context), n + context] for n in sorted(lines)]
    merged = [expanded[0]]
    for a, b in expanded[1:]:
        if a <= merged[-1][1] + 1:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    return merged


def _inline_page(rel: str, docs_by_rel: dict) -> dict | None:
    """Page content block for inline printing (capped), or None if unreadable."""
    text = docs_by_rel.get(rel)
    if text is None:
        return None
    plines = text.splitlines()
    return {
        "path": rel,
        "lines": [l[:LINE_PRINT_MAX] for l in plines[:MAX_PAGE_LINES]],
        "truncated": len(plines) > MAX_PAGE_LINES,
    }


def identifier_hits(query: str, docs, page_stems: dict, synth_rels: list[str],
                    specs: list[dict], context: int = 0) -> list[dict]:
    docs_by_rel = {rel: text for rel, _layer, text in docs}
    results = []
    for ident in extract_identifiers(query, specs):
        files, blocks_by_rel = [], {}
        for rel, _layer, text in docs:
            lines = [i + 1 for i, line in enumerate(text.splitlines()) if ident in line]
            if not lines:
                continue
            ranges = merge_ranges(lines[:MAX_LINES_PER_FILE], context)
            if sum(b - a + 1 for a, b in ranges) > MAX_CONTEXT_LINES:
                ranges = merge_ranges(lines, 0)  # context would flood output — drop it
            all_lines = text.splitlines()
            blocks = []
            shown = 0
            for a, b in ranges:
                seg = [f"{n}: {all_lines[n - 1][:LINE_PRINT_MAX]}"
                       for n in range(a, min(b, len(all_lines)) + 1)]
                blocks.append({"range": [a, b], "lines": seg})
                shown += len(seg)
                if shown >= MAX_CONTEXT_LINES:
                    break
            files.append({"path": rel, "ranges": ranges})
            blocks_by_rel[rel] = blocks
        page_rel = page_stems.get(ident)
        page_content = _inline_page(page_rel, docs_by_rel) if page_rel else None
        # saved syntheses whose filename mentions the identifier (e.g.
        # job02803-hata-analizi.md for JOB02803) — inline their full answer
        syntheses = []
        needle = ident.lower()
        for rel in synth_rels:
            stem = rel.rsplit("/", 1)[-1].removesuffix(".md").lower()
            if needle in stem and rel != page_rel:
                block = _inline_page(rel, docs_by_rel)
                if block:
                    syntheses.append(block)
                if len(syntheses) >= MAX_SYNTH_PAGES:
                    break
        results.append({
            "id": ident,
            "page": page_rel,
            "page_content": page_content,
            "syntheses": syntheses,
            "files": files,
            "blocks": blocks_by_rel,
        })
    return results


def snippet_of(text: str) -> str:
    flat = " ".join(text.split())
    return flat[:SNIPPET_CHARS] + ("…" if len(flat) > SNIPPET_CHARS else "")


def print_text(index: dict, ranked, idents, rebuilt: bool, query: str):
    print(f'# Search — "{query}"')
    print(f"Indexed: {len(index['passages'])} passages "
          f"({'rebuilt' if rebuilt else 'fresh'})")
    if not ranked:
        print()
        print("No passages matched. Fall back to reading wiki/index.md "
              "and browsing pages.")
    else:
        print()
        print(f"## Passages (top {len(ranked)})")
        for rank, (pid, score) in enumerate(ranked, 1):
            p = index["passages"][pid]
            print(f"{rank}. [{p['layer']}] {p['path']}:{p['start']}-{p['end']}"
                  f" — {score:.2f} — {p['heading'] or '(intro)'}")
            print(f"   > {snippet_of(p['text'])}")
    if idents:
        print()
        print("## Identifier Hits")
        for r in idents:
            if not r["files"] and not r["page"]:
                print(f"- {r['id']} — no hits in wiki/ or raw/")
                continue
            print(f"- {r['id']} — page: {r['page'] or 'no dedicated page'}")
            pc = r["page_content"]
            if pc:
                note = " (truncated)" if pc["truncated"] else ""
                print(f"  ~ {pc['path']}{note}:")
                for line in pc["lines"]:
                    print(f"    {line}")
            for sp in r["syntheses"]:
                note = " (truncated)" if sp["truncated"] else ""
                print(f"  ~ {sp['path']} (saved synthesis){note}:")
                for line in sp["lines"]:
                    print(f"    {line}")
            for f in r["files"]:
                if not f["ranges"]:
                    continue
                print(f"  - {f['path']}:")
                for block in r["blocks"].get(f["path"], []):
                    a, b = block["range"]
                    label = f"L{a}" if a == b else f"L{a}-{b}"
                    print(f"    {label}:")
                    for line in block["lines"]:
                        print(f"      {line}")
            if not r["files"] and r["page"]:
                print("  - (no raw hits — see dedicated page)")


def print_json(index: dict, ranked, idents, rebuilt: bool, query: str):
    payload = {
        "query": query,
        "index": {"passages": len(index["passages"]), "rebuilt": rebuilt},
        "passages": [
            {
                "path": (p := index["passages"][pid])["path"],
                "layer": p["layer"],
                "heading": p["heading"],
                "start": p["start"],
                "end": p["end"],
                "score": round(score, 4),
                "snippet": snippet_of(p["text"]),
            }
            for pid, score in ranked
        ],
        "identifiers": [
            {
                "id": r["id"],
                "page": r["page"],
                "page_content": r["page_content"],
                "syntheses": r["syntheses"],
                "files": [
                    {**f, "blocks": r["blocks"].get(f["path"], [])}
                    for f in r["files"]
                ],
            }
            for r in idents
        ],
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))


def main() -> int:
    if len(sys.argv) == 1:
        print("usage: python .opencode/skills/llm-wiki/tools/search.py \"<query>\" [--top N] "
              "[--layer wiki|raw] [--context N] [--json] [--rebuild]",
              file=sys.stderr)
        return 1
    ap = argparse.ArgumentParser(description="BM25 passage search (deterministic)")
    ap.add_argument("query", nargs="*")
    ap.add_argument("--top", type=int, default=8)
    ap.add_argument("--layer", choices=["wiki", "raw"])
    ap.add_argument("--context", type=int, default=0,
                    help="widen each identifier hit with N surrounding lines")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--rebuild", action="store_true")
    args = ap.parse_args()
    if not args.query:
        print("Error: empty query.", file=sys.stderr)
        return 1
    query = " ".join(args.query)

    files = collect_files()
    if not files:
        print("No documents to index (wiki/ and raw/ are empty).")
        return 0

    index, rebuilt, docs = load_or_build(files, force=args.rebuild)
    ranked = bm25_rank(index, query, args.top, args.layer)
    wiki_pages = all_wiki_pages(extra_exclude={"health-report.md"})
    page_stems = {p.stem: p.relative_to(SKILL_ROOT).as_posix() for p in wiki_pages}
    synth_rels = [p.relative_to(SKILL_ROOT).as_posix() for p in wiki_pages
                  if p.parent.name == "syntheses"]
    specs = load_identifier_specs()
    idents = []
    if extract_identifiers(query, specs):
        # docs come from load_or_build — files are read once per query
        idents = identifier_hits(query, docs, page_stems, synth_rels, specs,
                                 args.context)

    if args.json:
        print_json(index, ranked, idents, rebuilt, query)
    else:
        print_text(index, ranked, idents, rebuilt, query)
    return 0


if __name__ == "__main__":
    sys.exit(main())
