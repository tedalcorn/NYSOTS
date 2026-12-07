#!/usr/bin/env python3
"""Count how often each constituency's search words appear in each State of the State book.

Reads the book PDFs directly (the whole book as a reader would search it), not the commitment inventory,
so introductions and sidebars count. Two parts of each book are left out: the table of contents, which
repeats every title, and the end notes, which are citations.

Writes:
  site/data/mentions.json            counts per group, term and year, plus words per book
  site/data/mentions-hits-YEAR.json  every hit with its page and a snippet, loaded when a cell is opened
  mentions-by-term.csv               the same counts as a flat table
"""
import csv
import json
import re
import subprocess
from pathlib import Path

import extract_commitment_text as ect
import mentions_lexicon

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "site" / "data"
YEARS = list(ect.YEAR_CONFIGS)
SNIPPET = 90  # characters of context on each side of a hit


def book_pages(year):
    """[(pdf page number, text)] for the searchable part of the book."""
    config = ect.YEAR_CONFIGS[year]
    raw = subprocess.run(["pdftotext", "-layout", str(config["pdf"]), "-"], check=True, capture_output=True, text=True).stdout
    pages = raw.split("\f")
    def is_contents(text):
        lines = [line.strip() for line in text.splitlines() if len(line.strip()) > 8]
        return bool(lines) and sum(1 for line in lines if re.search(r"[\s.]\d{1,3}$", line)) / len(lines) >= 0.4

    contents_start = next((i + 1 for i, text in enumerate(pages[:40]) if re.search(r"table of contents", text, re.I)), None)
    contents_end = contents_start or 0  # exclusive
    while contents_start and contents_end <= len(pages) and is_contents(pages[contents_end - 1]):
        contents_end += 1
    notes_start = next(
        (i + 1 for i, text in enumerate(pages) if i + 1 > config["body_start"] and re.search(r"\bEND ?NOTES\b", text[:160])),
        len(pages) + 1,
    )
    vocabulary = set(re.findall(r"[a-z]+(?:-[a-z]+)*", re.sub(r"-\n", "\n", raw).lower()))
    out = []
    for number, text in enumerate(pages, start=1):
        if (contents_start and contents_start <= number < contents_end) or number >= notes_start:
            continue
        out.append((number, clean(text, vocabulary)))
    return out, (contents_start, contents_end - 1), notes_start


HEADER = re.compile(r"(20\d\d\s+STATE\s*OF\s*THE\s+STATE|20\d\d State of the State)\s*\d*", re.I)


def page_lines(text):
    lines = []
    for line in text.splitlines():
        stripped = line.strip()
        if HEADER.fullmatch(stripped) or re.fullmatch(r"\d{1,3}", stripped):  # running headers, bare page numbers
            continue
        lines.append(stripped)
    return "\n".join(lines)


def clean(text, vocabulary):
    """One page as a single line of text. A word hyphenated across a line break is rejoined ("afford-/able");
    a real compound keeps its hyphen ("anti-/Black", "low-/income"). The book's own vocabulary decides which."""
    def rejoin(match):
        first, second = match.group(1), match.group(2)
        joined = first + second
        if second[0].isupper() or (joined.lower() not in vocabulary and (first + "-" + second).lower() in vocabulary):
            return first + "-" + second
        if joined.lower() not in vocabulary and first.lower() in vocabulary and second.lower() in vocabulary and len(first) > 2 and len(second) > 3:
            return first + "-" + second
        return joined
    joined = re.sub(r"([A-Za-z]+)-\n([A-Za-z]+)", rejoin, page_lines(text))
    return re.sub(r"\s+", " ", joined).strip()


def item_lookup(year):
    """page -> [(commitment id, title)] so a hit can link to the commitment that page belongs to."""
    data = json.loads((OUT / "site-data.json").read_text())
    by_page = {}
    for item in data["commitments"]:
        if str(item["year"]) != year or not item.get("source_page"):
            continue
        start = int(item["source_page"])
        end = int(item.get("source_page_end") or start)
        for page in range(start, end + 1):
            by_page.setdefault(page, []).append(item)
    return by_page


def compiled():
    groups = []
    for group in mentions_lexicon.GROUPS:
        terms = []
        for label, pattern, flags in group["terms"]:
            terms.append((label, re.compile(pattern, 0 if "cs" in flags else re.I)))
        groups.append((group, terms))
    return groups


def find_item(candidates, snippet_core):
    """Of the commitments on this page, the one whose text holds the matched passage."""
    probe = re.sub(r"\W+", " ", snippet_core).strip().lower()
    for item in candidates:
        body = re.sub(r"\W+", " ", (item.get("title", "") + " " + (item.get("text") or item.get("commitment_text") or ""))).lower()
        if probe and probe in body:
            return item
    return None


def taste(hits, limit, spread=True):
    """A few short passages for the hover box, from different pages where possible, cut at word boundaries."""
    chosen, pages = [], set()
    for hit in hits:
        if spread and hit["p"] in pages:
            continue
        pages.add(hit["p"])
        chosen.append(hit)
        if len(chosen) == limit:
            break
    for hit in hits:
        if len(chosen) >= limit:
            break
        if hit not in chosen:
            chosen.append(hit)
    out = []
    for hit in chosen:
        before = hit["l"].lstrip("…")[-48:]
        after = hit["r"].rstrip("…")[:48]
        before = before[before.find(" ") + 1:] if " " in before else before
        after = after[:after.rfind(" ")] if " " in after else after
        out.append([before, hit["m"], after])
    return out


def main():
    groups = compiled()
    summary = {"years": YEARS, "book_words": {}, "book_pages": {}, "groups": []}
    counts = {}  # (group id, term label or None) -> {year: n}
    samples = {}  # (group id, term label or None) -> {year: [[before, match, after], ...]}, a taste for the hover box
    proposal_counts, proposal_samples = {}, {}
    all_items = json.loads((OUT / "site-data.json").read_text())["commitments"]
    summary["proposal_totals"] = {}
    flat = []
    for year in YEARS:
        pages, contents_start, notes_start = book_pages(year)
        summary["book_words"][year] = sum(len(text.split()) for _, text in pages)
        summary["book_pages"][year] = len(pages)
        by_page = item_lookup(year)
        items = [item for item in all_items if str(item["year"]) == year]
        item_text = {item["id"]: re.sub(r"\s+", " ", item["title"] + ". " + (item.get("commitment_text") or "")) for item in items}
        summary["proposal_totals"][year] = len(items)
        hits = {}
        in_proposals = {}
        for group, terms in groups:
            spans_seen = []
            group_hits = []
            group_found = []
            for label, pattern in terms:
                term_hits = []
                for page, text in pages:
                    for match in pattern.finditer(text):
                        start, end = match.span()
                        if start == end:
                            continue
                        left = text[max(0, start - SNIPPET):start]
                        right = text[end:end + SNIPPET]
                        core = text[max(0, start - 25):end + 25]
                        item = find_item(by_page.get(page, []), core)
                        term_hits.append({
                            "p": page,
                            "l": ("…" if start > SNIPPET else "") + left,
                            "m": match.group(0),
                            "r": right + ("…" if end + SNIPPET < len(text) else ""),
                            "id": item["id"] if item else "",
                        })
                        spans_seen.append((page, start, end))
                counts.setdefault((group["id"], label), {})[year] = len(term_hits)
                samples.setdefault((group["id"], label), {})[year] = taste(term_hits, 3)
                group_hits.append(term_hits)
                hits[group["id"] + "|" + label] = term_hits
                # proposals: each commitment whose title or text holds the word, counted once however often it appears
                found = []
                for item in items:
                    text = item_text[item["id"]]
                    matches = [m for m in pattern.finditer(text) if m.end() > m.start()]
                    if not matches:
                        continue
                    first = matches[0]
                    found.append([item["id"], len(matches), text[max(0, first.start() - SNIPPET):first.start()], first.group(0), text[first.end():first.end() + SNIPPET]])
                found.sort(key=lambda row: -row[1])
                in_proposals[group["id"] + "|" + label] = found
                proposal_counts.setdefault((group["id"], label), {})[year] = len(found)
                proposal_samples.setdefault((group["id"], label), {})[year] = [row[0] for row in found[:3]]
                group_found.append(found)
                flat.append({"year": year, "group": group["name"], "term": label, "mentions": len(term_hits), "proposals": len(found)})
            # group total counts each stretch of text once, even if two terms overlap on it
            spans_seen.sort()
            total, last = 0, (None, -1)
            for page, start, end in spans_seen:
                if (page, start) == (last[0], last[1]) or (page == last[0] and start < last[2]):
                    last = (page, last[1], max(last[2], end))
                    continue
                total += 1
                last = (page, start, end)
            counts.setdefault((group["id"], None), {})[year] = total
            # for the group, one from each word in turn, most-mentioned words first
            ordered = sorted((h for h in group_hits if h), key=len, reverse=True)
            mixed = [h[i] for i in range(3) for h in ordered if i < len(h)]
            samples.setdefault((group["id"], None), {})[year] = taste(mixed, 3, spread=False)
            merged = {}
            for found in group_found:
                for row in found:
                    merged[row[0]] = merged.get(row[0], 0) + row[1]
            proposal_counts.setdefault((group["id"], None), {})[year] = len(merged)
            proposal_samples.setdefault((group["id"], None), {})[year] = sorted(merged, key=lambda key: -merged[key])[:3]
        hits["__proposals"] = in_proposals
        (OUT / f"mentions-hits-{year}.json").write_text(json.dumps(hits, ensure_ascii=False, separators=(",", ":")))
        print(f"{year}: pages searched {len(pages)} (contents p.{contents_start[0]}-{contents_start[1]} and end notes from p.{notes_start} left out), words {summary['book_words'][year]:,}")

    for group, terms in groups:
        summary["groups"].append({
            "id": group["id"],
            "name": group["name"],
            "counts": counts[(group["id"], None)],
            "samples": samples[(group["id"], None)],
            "proposals": proposal_counts[(group["id"], None)],
            "proposal_samples": proposal_samples[(group["id"], None)],
            "terms": [{
                "label": label,
                "counts": counts[(group["id"], label)],
                "samples": samples[(group["id"], label)],
                "proposals": proposal_counts[(group["id"], label)],
                "proposal_samples": proposal_samples[(group["id"], label)],
            } for label, _ in terms],
        })
    (OUT / "mentions.json").write_text(json.dumps(summary, ensure_ascii=False, separators=(",", ":")))
    with open(ROOT / "mentions-by-term.csv", "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["year", "group", "term", "mentions", "proposals"])
        writer.writeheader()
        writer.writerows(flat)
    print("Wrote site/data/mentions.json, mentions-hits-YEAR.json and mentions-by-term.csv")


if __name__ == "__main__":
    main()
