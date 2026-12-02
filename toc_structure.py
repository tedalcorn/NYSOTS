#!/usr/bin/env python3
"""Independent read of each book's table of contents, with nesting.

Used two ways:
- build_analysis_outputs.py asks which contents entries are group headings (entries with other entries nested
  under them), so they are not counted as commitments.
- run_quality_checks.py reconciles every contents entry against the inventory, so a proposal the generators
  skipped shows up by name instead of going unnoticed.

It deliberately does not share page ranges with the generators: it reads every page before the body starts.
"""

import re
import subprocess
from pathlib import Path

SOURCE_ROOT = Path("/Users/tedalcorn/Documents/*Resumes/ -Job Applications/2026 01 Hochul Policy Shop/-SOTS")

BOOKS = {
    "2022": {"pdf": "2022StateoftheStateBook.pdf"},
    "2023": {"pdf": "2023SOTSBook.pdf"},
    "2024": {"pdf": "2024-SOTS-Book-Online.pdf"},
    "2025": {"pdf": "2025StateoftheStateBook.pdf"},
    "2026": {"pdf": "2026StateoftheStateBook.pdf"},
}
MAX_FRONT_MATTER_PAGES = 40

NESTED_CONTENTS = {"2024", "2025", "2026"}  # books whose contents nest proposals under group headings
DIVISION_RE = re.compile(r"^(SECTION|Section|Chapter|Part|PART)\s+[\dIVXLC]+(-[A-Z])?\s*:")
LEADER_RE = re.compile(r"\s*\.{2,}\s*\d*\s*$|\s{2,}\d{1,3}\s*$|\s\d{1,3}\s*$")
SKIP_RE = re.compile(r"^(TABLE OF CONTENTS|Table of Contents|FOREWORD|Foreword|END NOTES|Endnotes|\d{4} STATE OF THE STATE|\d{4} State of the State|\d+)\s*\.*\s*\d*$")


def normalize_title(text):
    text = (text or "").replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    text = text.lower().replace("&", "and")
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text).split())


def _has_page_ref(line):
    return bool(re.search(r"\.{2,}\s*\d*\s*$|\s\d{1,3}\s*$", line))


def toc_pages(year):
    """Contents pages, found by their look (most lines end in a page reference), not by a fixed page range."""
    book = BOOKS[year]
    text = subprocess.check_output(
        ["pdftotext", "-f", "1", "-l", str(MAX_FRONT_MATTER_PAGES), "-layout", str(SOURCE_ROOT / book["pdf"]), "-"],
        text=True,
        errors="ignore",
    )
    pages = text.split("\f")
    started = False
    kept = []
    for page in pages:
        if not started:
            if not re.search(r"TABLE OF CONTENTS|Table of Contents", page):
                continue
            started = True
            page = re.split(r"TABLE OF CONTENTS|Table of Contents", page, maxsplit=1)[1]
        elif not _looks_like_contents(page):
            break
        kept.append(page)
    return kept


def _looks_like_contents(page):
    lines = [line for line in page.splitlines() if line.strip() and not SKIP_RE.match(line.strip())]
    if len(lines) < 3:
        return False
    refs = sum(1 for line in lines if _has_page_ref(line.rstrip()))
    return refs / len(lines) >= 0.4


def read_toc(year):
    """Return contents entries in order: dicts with title, kind (division|entry), indent, division, has_children."""
    entries = []
    division = ""
    pending = None  # an entry whose title wraps onto the next line

    def close(item):
        item["title"] = " ".join(LEADER_RE.sub("", item["title"]).split())
        if re.search(r"[A-Za-z]{3}", item["title"]):
            entries.append(item)

    two_column = year == "2023"
    for page_index, page in enumerate(toc_pages(year)):
        lines = page.splitlines()
        if two_column:
            # 2023 sets the contents in two columns; read the left column, then the right
            split_at = _column_split(lines)
            lines = [line[:split_at] for line in lines] + [line[split_at:] for line in lines]
        for raw in lines:
            if not raw.strip():
                continue
            stripped = raw.strip()
            if SKIP_RE.match(stripped):
                continue
            indent = len(raw) - len(raw.lstrip())
            bullet = stripped.startswith("•")
            if bullet:
                stripped = stripped.lstrip("• ").strip()
                indent += 2
            if DIVISION_RE.match(stripped) or (pending and pending["kind"] == "division" and not _has_page_ref(pending["title"])):
                if pending and pending["kind"] == "division" and not DIVISION_RE.match(stripped):
                    pending["title"] += " " + stripped
                    if _has_page_ref(stripped):
                        close(pending)
                        division = pending["title"]
                        pending = None
                    continue
                if pending:
                    close(pending)
                pending = {"title": stripped, "kind": "division", "indent": indent, "division": "", "bullet": False, "page": page_index}
                if _has_page_ref(stripped):
                    close(pending)
                    division = pending["title"]
                    pending = None
                continue
            if pending and pending["kind"] == "entry" and not bullet:
                pending["title"] += " " + stripped
                if _has_page_ref(stripped):
                    close(pending)
                    pending = None
                continue
            if pending:
                close(pending)
                if pending["kind"] == "division":
                    division = pending["title"]
            pending = {"title": stripped, "kind": "entry", "indent": indent, "division": division, "bullet": bullet, "page": page_index}
            if _has_page_ref(stripped):
                close(pending)
                pending = None
    if pending:
        close(pending)

    # Indentation is only comparable within a page: pdftotext shifts and rescales each page's left edge, so an entry
    # is never called a group heading on the strength of an entry on the following page. A heading that falls on the
    # last line of a contents page is therefore missed here; the quality checks catch it as an item with no text.
    nested_books = year in NESTED_CONTENTS
    for i, item in enumerate(entries):
        item["has_children"] = False
        if item["kind"] != "entry" or not nested_books:
            continue
        nxt = entries[i + 1] if i + 1 < len(entries) else None
        if nxt and nxt["kind"] == "entry" and nxt["page"] == item["page"]:
            item["has_children"] = nxt["indent"] > item["indent"] + 1
    return entries


def _column_split(lines):
    width = max((len(line) for line in lines), default=0)
    best, best_blank = width // 2, -1
    for col in range(max(20, width // 2 - 15), min(width, width // 2 + 15)):
        blank = sum(1 for line in lines if len(line) <= col or line[col - 1 : col + 2].strip() == "")
        if blank > best_blank:
            best, best_blank = col, blank
    return best


def group_headings(year):
    return {item["title"] for item in read_toc(year) if item["kind"] == "entry" and item["has_children"]}


def divisions_without_entries(year):
    entries = read_toc(year)
    empty = []
    for i, item in enumerate(entries):
        if item["kind"] != "division":
            continue
        nxt = entries[i + 1] if i + 1 < len(entries) else None
        if nxt is None or nxt["kind"] == "division":
            # a top-level section followed directly by its first part is not empty
            if nxt and nxt["indent"] > item["indent"]:
                continue
            if nxt and re.match(r"^(SECTION|Section|Chapter)", item["title"]) and re.match(r"^(Part|PART)", nxt["title"]):
                continue
            empty.append(item["title"])
    return empty


if __name__ == "__main__":
    for year in BOOKS:
        toc = read_toc(year)
        ents = [e for e in toc if e["kind"] == "entry"]
        print(year, "contents pages", len(toc_pages(year)), "divisions", sum(1 for e in toc if e["kind"] == "division"), "entries", len(ents), "group headings", sum(1 for e in ents if e["has_children"]), "empty divisions", divisions_without_entries(year))
