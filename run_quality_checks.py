#!/usr/bin/env python3

import csv
import difflib
import json
import re
import sys
from pathlib import Path

import build_analysis_outputs as bao
import extract_commitment_text as ect
import toc_structure


ROOT = Path(__file__).resolve().parent
SITE_DATA = ROOT / "site" / "data" / "site-data.json"
HEADER_AUDIT = ROOT / "header-audit.csv"
AGENCY_AUDIT = ROOT / "agency-plausibility-flags.csv"
LOW_TEXT_AUDIT = ROOT / "low-text-audit.csv"
CONTENTS_RECONCILIATION = ROOT / "contents-reconciliation.csv"

ACTION_PREFIXES = (
    "create",
    "expand",
    "increase",
    "improve",
    "protect",
    "reduce",
    "provide",
    "establish",
    "launch",
    "support",
    "fund",
    "build",
    "develop",
    "modernize",
    "reform",
    "invest",
    "promote",
    "strengthen",
    "advance",
    "secure",
    "allow",
    "pass",
    "implement",
    "combat",
    "open",
    "double",
    "triple",
    "deliver",
    "ensure",
)

AGENCY_KEYWORDS = {
    "DMV": ["dmv", "driver's license", "drivers license", "vehicle", "moped", "road test", "traffic safety", "registration", "drugged driving", "dwi"],
    "DFS": ["insurance", "insurer", "premium", "bank", "banking", "loan", "financial", "fraud", "pharmacy benefit manager", "pbm"],
    "HCR": ["housing", "tenant", "rent", "homeless", "shelter", "homeownership", "starter home", "basement apartment", "office conversion", "rebuild homes", "disaster recovery", "resiliency"],
    "OCFS": ["child care", "children", "family", "youth", "foster", "child welfare", "early childhood"],
    "DOH": ["health", "medicaid", "hospital", "medical", "public health", "care", "patient", "vital records", "aging", "women, infants and children", "wic", "contraception", "pharmacist"],
    "DEC": ["water", "parks", "environment", "flood", "dam", "pfas", "lake", "drinking water", "conservation", "recycling", "circular economy"],
    "DOT": ["transportation", "transit", "road", "bridge", "highway", "rail", "bike", "pedestrian", "subway", "commute", "route", "expressway", "skyway", "corridor", "interchange"],
    "Empire State Development": ["economic development", "small business", "downtown", "manufacturing", "innovation", "startup", "mwbe", "site", "semiconductor", "arts", "business"],
}


def load_commitments():
    return json.loads(SITE_DATA.read_text())["commitments"]


def normalize(text):
    return re.sub(r"\s+", " ", text or "").strip().lower()


def is_header_like(commitment):
    title = commitment["title"]
    normalized_title = normalize(title)
    text = normalize(commitment.get("commitment_text", ""))
    subgoals = commitment.get("subgoals") or []
    reasons = []

    word_count = len(title.split())
    action_like = normalized_title.startswith(ACTION_PREFIXES)
    has_future_action = any(token in text for token in ["governor hochul will", "new york will", "the state will", "she will", "governor hochul is launching", "governor hochul is proposing"])

    if word_count <= 2:
        reasons.append("very_short_title")
    if not text:
        reasons.append("no_body_text")
    if word_count <= 4 and not action_like:
        reasons.append("short_non_action_title")
    if commitment.get("text_capture_confidence") == "medium":
        reasons.append("medium_text_match")
    if not subgoals and not has_future_action:
        reasons.append("no_detected_commitment_language")

    return reasons


def agency_mismatch_reasons(commitment):
    text = normalize(" ".join([commitment["title"], commitment.get("commitment_text", ""), " ".join(commitment.get("theme_labels", []))]))
    reasons = []
    for agency in commitment.get("all_agencies", []):
        keywords = AGENCY_KEYWORDS.get(agency)
        if not keywords:
            continue
        if not any(keyword in text for keyword in keywords):
            reasons.append(f"{agency}:no_keyword_overlap")
    return reasons


def write_csv(path, rows, fieldnames):
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


DIVISION_PREFIX = re.compile(r"^(SECTION|Section|Chapter|Part|PART)\s+[\dIVXLC]+(-[A-Z])?\s*:\s*")


def _close(title, candidates, threshold=0.9):
    if title in candidates:
        return True
    return any(
        abs(len(title) - len(candidate)) < 25 and difflib.SequenceMatcher(None, title, candidate).ratio() >= threshold
        for candidate in candidates
    )


def reconcile_contents():
    """Check the inventory against each book, three ways. Returns (csv rows, list of problems).

    1. Every entry on the contents pages must be in the inventory or have been dropped for a stated reason.
       toc_structure reads the contents on its own (it finds the pages itself and does not use the generators'
       page ranges), so a proposal a generator skips is listed here by name.
    2. A Section/Part/Chapter with nothing listed under it must itself be in the inventory.
    3. Every heading in the body of the book must match a contents entry or an inventory item, which catches a
       proposal the contents page left out.
    Plus: no inventory item may have an empty body, and the inventory must reach the last contents entry.
    """
    rows = []
    problems = []
    for year, config in ect.YEAR_CONFIGS.items():
        inventory = ect.read_rows(config["inventory"])
        inventory_titles = {toc_structure.normalize_title(row["proposal_title"]) for row in inventory}
        raw = bao.read_csv(bao.INPUT_FILES[year])
        if year == "2022":
            _, dropped = bao.clean_2022_rows(raw)
        elif year == "2023":
            _, dropped = bao.clean_2023_rows(raw)
        else:
            _, dropped = bao.clean_later_year_rows(raw, year)
        dropped_reason = {toc_structure.normalize_title(title): reason for title, reason in dropped}

        toc = toc_structure.read_toc(year)
        contents_titles = set()
        for entry in toc:
            title = toc_structure.normalize_title(entry["title"])
            bare = toc_structure.normalize_title(DIVISION_PREFIX.sub("", entry["title"]))
            contents_titles.update({title, bare})
            if entry["kind"] == "division":
                continue
            if _close(title, inventory_titles):
                status = "in inventory"
            elif entry["has_children"]:
                status = "not a proposal: group heading (proposals nested under it)"
            elif year == "2022" and not entry["bullet"]:
                status = "not a proposal: unbulleted label"
            elif title in dropped_reason or _close(title, set(dropped_reason)):
                status = "not a proposal: dropped in cleaning (" + dropped_reason.get(title, "listed heading") + ")"
            else:
                status = "MISSING FROM INVENTORY"
                problems.append(f"{year}: contents entry not in inventory: {entry['title']}")
            rows.append({"year": year, "check": "contents entry", "division": entry["division"], "title": entry["title"], "status": status})

        for division in toc_structure.divisions_without_entries(year):
            bare = toc_structure.normalize_title(DIVISION_PREFIX.sub("", division))
            status = "in inventory" if _close(bare, inventory_titles) else "MISSING FROM INVENTORY"
            if status != "in inventory":
                problems.append(f"{year}: section with nothing listed under it and no inventory item: {division}")
            rows.append({"year": year, "check": "section with no entries", "division": division, "title": division, "status": status})

        last_page = max((int(row["source_page_end"] or row["source_page"] or 0) for row in inventory), default=0)
        known = inventory_titles | contents_titles | set(dropped_reason)
        known |= {toc_structure.normalize_title(value) for value in ect.TITLE_MATCH_OVERRIDES.values()}
        started = False
        for block in ect.page_blocks(config["pdf"], config["body_start"]):
            title = toc_structure.normalize_title(block["text"])
            if title in inventory_titles:
                started = True
            if not started or block["page"] > last_page or not block["is_heading"] or block["is_bullet"]:
                continue
            if len(title.split()) < 3 or re.match(r"^(part|section|chapter) ", title) or _close(title, known, 0.85):
                continue
            problems.append(f"{year}: heading in the book (p.{block['page']}) not in contents or inventory: {block['text'][:90]}")
            rows.append({"year": year, "check": "body heading", "division": f"p.{block['page']}", "title": block["text"][:200], "status": "NOT IN CONTENTS OR INVENTORY"})

        for row in inventory:
            if not (row.get("commitment_text") or "").split():
                problems.append(f"{year}: inventory item with no body text (heading, or text not captured): {row['proposal_title']}")
                rows.append({"year": year, "check": "empty item", "division": row.get("subsection", ""), "title": row["proposal_title"], "status": "NO BODY TEXT"})

        entries = [entry for entry in toc if entry["kind"] == "entry" and not entry["has_children"]]
        counted = sum(1 for row in rows if row["year"] == year and row["check"] == "contents entry" and row["status"] == "in inventory")
        print(f"{year}: {len(entries)} contents entries, {counted} matched to the {len(inventory)} inventory items, last page {last_page}")
    return rows, problems


def main():
    commitments = load_commitments()

    header_rows = []
    agency_rows = []
    low_text_rows = []

    for commitment in commitments:
        header_reasons = is_header_like(commitment)
        if header_reasons:
            header_rows.append(
                {
                    "id": commitment["id"],
                    "year": commitment["year"],
                    "title": commitment["title"],
                    "lead_agencies": "; ".join(commitment.get("lead_agencies", [])),
                    "text_capture_confidence": commitment.get("text_capture_confidence", ""),
                    "subgoal_count": len(commitment.get("subgoals") or []),
                    "reasons": "; ".join(header_reasons),
                }
            )

        agency_reasons = agency_mismatch_reasons(commitment)
        if agency_reasons:
            agency_rows.append(
                {
                    "id": commitment["id"],
                    "year": commitment["year"],
                    "title": commitment["title"],
                    "lead_agencies": "; ".join(commitment.get("lead_agencies", [])),
                    "supporting_agencies": "; ".join(commitment.get("supporting_agencies", [])),
                    "reasons": "; ".join(agency_reasons),
                }
            )

        word_count = len((commitment.get("commitment_text") or "").split())
        if word_count <= 40:
            low_text_rows.append(
                {
                    "id": commitment["id"],
                    "year": commitment["year"],
                    "title": commitment["title"],
                    "word_count": word_count,
                    "text_capture_confidence": commitment.get("text_capture_confidence", ""),
                    "lead_agencies": "; ".join(commitment.get("lead_agencies", [])),
                    "supporting_agencies": "; ".join(commitment.get("supporting_agencies", [])),
                    "subgoal_count": len(commitment.get("subgoals") or []),
                }
            )

    write_csv(
        HEADER_AUDIT,
        header_rows,
        ["id", "year", "title", "lead_agencies", "text_capture_confidence", "subgoal_count", "reasons"],
    )
    write_csv(
        AGENCY_AUDIT,
        agency_rows,
        ["id", "year", "title", "lead_agencies", "supporting_agencies", "reasons"],
    )
    write_csv(
        LOW_TEXT_AUDIT,
        low_text_rows,
        ["id", "year", "title", "word_count", "text_capture_confidence", "lead_agencies", "supporting_agencies", "subgoal_count"],
    )
    print(f"Wrote {HEADER_AUDIT.name}, {AGENCY_AUDIT.name}, and {LOW_TEXT_AUDIT.name}")

    reconciliation_rows, problems = reconcile_contents()
    write_csv(CONTENTS_RECONCILIATION, reconciliation_rows, ["year", "check", "division", "title", "status"])
    print(f"Wrote {CONTENTS_RECONCILIATION.name}")
    if problems:
        print(f"\nCOMPLETENESS CHECK FAILED: {len(problems)} problem(s). Fix these before publishing.")
        for problem in problems:
            print("  - " + problem)
        sys.exit(1)
    print("Completeness check passed: every contents entry and body heading is accounted for.")


if __name__ == "__main__":
    main()
