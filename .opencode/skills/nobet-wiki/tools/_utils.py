"""
Shared utilities for LLM Wiki tools.

Centralizes functions that were previously copy-pasted across tool files:
read_file, write_file, sha256, extract_wikilinks, all_wiki_pages, append_log.

Tools are deterministic helpers — every LLM/knowledge step is performed by
the agent per SKILL.md.
"""

from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path

# ── Paths ──────────────────────────────────────────────────────────────

# The skill directory is the wiki instance root: tools/, raw/, wiki/,
# index/ and profile.md all live inside it. resolve() anchors every path
# to the real skill location, so the tools behave identically whether
# they are invoked via a project path or a global symlink such as
# ~/.config/opencode/skills/<skill-name>.
SKILL_ROOT = Path(__file__).resolve().parent.parent
WIKI_DIR = SKILL_ROOT / "wiki"
RAW_DIR = SKILL_ROOT / "raw"
INDEX_CACHE_DIR = SKILL_ROOT / "index"   # search/refresh caches
PROFILE_FILE = SKILL_ROOT / "profile.md"
INDEX_FILE = WIKI_DIR / "index.md"
LOG_FILE = WIKI_DIR / "log.md"
OVERVIEW_FILE = WIKI_DIR / "overview.md"


def resolve_input_path(p: Path) -> Path:
    """Resolve a user-supplied input path.

    Absolute and existing cwd-relative paths pass through untouched; a
    relative path that doesn't exist from the cwd is retried against the
    skill root, so `raw/foo.md` works from any working directory.
    """
    if p.is_absolute() or p.exists():
        return p
    candidate = SKILL_ROOT / p
    return candidate if candidate.exists() else p


# ── Console encoding ───────────────────────────────────────────────────

def force_utf8_stdio() -> None:
    """Force UTF-8 on stdout/stderr regardless of console or redirection.

    On Windows the default console codec is the legacy locale codepage
    (e.g. cp1252/cp857). When output is piped or captured (agent harness,
    CI, ``> file``), Python switches from the wide-char console API to that
    codec, and any non-Latin-1 character — Turkish text from the wiki, the
    report emoji — raises UnicodeEncodeError. Reconfiguring the streams to
    UTF-8 with replacement fallback removes both the crash and the
    dependence on the caller's environment (no PYTHONIOENCODING needed).
    """
    for stream in (sys.stdout, sys.stderr):
        reconfig = getattr(stream, "reconfigure", None)
        if reconfig is not None:
            try:
                reconfig(encoding="utf-8", errors="replace")
            except (ValueError, OSError):
                pass
        else:  # e.g. pytest capture proxies without reconfigure
            try:
                stream.buffer.write = _utf8_write(stream)
            except AttributeError:
                pass


def _utf8_write(stream):
    buffer = stream.buffer

    def write(data: str):
        if isinstance(data, bytes):
            buffer.write(data)
        else:
            buffer.write(data.encode("utf-8", errors="replace"))
        buffer.flush()

    return write


# Re-run safely on every import; cheap when already UTF-8.
force_utf8_stdio()

# Default metadata files to exclude from wiki page listings.
_META_EXCLUDE = {"index.md", "log.md", "lint-report.md"}


# ── File I/O ───────────────────────────────────────────────────────────

def read_file(path: Path) -> str:
    """Read file contents as UTF-8. Returns empty string if file doesn't exist."""
    return path.read_text(encoding="utf-8") if path.exists() else ""


def write_file(path: Path, content: str):
    """Write UTF-8 content to file, creating parent directories as needed."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    print(f"  wrote: {path.relative_to(SKILL_ROOT)}")


# ── Hashing ────────────────────────────────────────────────────────────

def sha256(text: str, truncate: int = 0) -> str:
    """SHA-256 hex digest of *text*, optionally truncated to *truncate* chars.

    Default is the full 64-char hash.  Pass truncate=16 for the short form
    used by ingest.py and refresh.py.
    """
    h = hashlib.sha256(text.encode()).hexdigest()
    return h[:truncate] if truncate else h


# ── Wiki helpers ───────────────────────────────────────────────────────

def extract_wikilinks(content: str, unique: bool = False) -> list[str]:
    """Extract all [[WikiLink]] targets from page content.

    Args:
        unique: Deduplicate results.
    """
    links = re.findall(r"\[\[([^\]]+)\]\]", content)
    return list(set(links)) if unique else links


def all_wiki_pages(extra_exclude: set[str] | None = None) -> list[Path]:
    """Return all .md files in wiki/, excluding metadata files.

    Args:
        extra_exclude: Additional filenames to skip (e.g. {"health-report.md"}).
    """
    exclude = _META_EXCLUDE | (extra_exclude or set())
    return [p for p in WIKI_DIR.rglob("*.md") if p.name not in exclude]


def append_log(entry: str):
    """Prepend a log entry to wiki/log.md (newest-first).

    Creates the file with a standard header if it doesn't exist.
    Preserves the prepend semantics used by ingest.py and lint.py.
    """
    entry_text = entry.strip()

    if not LOG_FILE.exists():
        LOG_FILE.write_text(
            "# Wiki Log\n\n"
            "> Records important additions, revisions, and clarifications in the "
            "project knowledge layer. Maintained in append-only mode for agent and "
            "human traceability.\n\n"
            f"{entry_text}\n",
            encoding="utf-8",
        )
        return

    existing = read_file(LOG_FILE).rstrip()
    if not existing:
        existing = (
            "# Wiki Log\n\n"
            "> Records important additions, revisions, and clarifications in the "
            "project knowledge layer. Maintained in append-only mode for agent and "
            "human traceability."
        )
    LOG_FILE.write_text(existing + "\n\n" + entry_text + "\n", encoding="utf-8")
