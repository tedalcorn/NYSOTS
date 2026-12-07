
External agenda crosswalks (`crosswalks/`):
- Purpose: test an outside policy agenda against (a) what Hochul has committed to in the SOTS books and (b) what New York has actually implemented. Extends the project from an internal continuity tracker to a gap-finder.
- `northwell-gvp-playbook-2026-ny-crosswalk.csv` — **NOT COMMITTED; local only.** Held out of the public repo pending agency verification, because it scores New York implementation status from desk research alone (including "promised, not delivered" calls). Do not publish until confirmed with DOH/OGVP. Northwell Center for Gun Violence Prevention, *Leveraging Health Policy to Prevent Gun Violence: A Playbook for State and Federal Leaders* (2026). 32 state-level measures scored: `ny_status` (GAP / PARTIAL / PARTIAL_PILOT / PARTIAL_REGRESSED / PROMISED_NOT_DELIVERED / SUBSTANTIALLY_DONE / DONE_WITH_CAVEAT), `sots_evidence`, `real_world_evidence`, `opportunity_rank`. Source: https://onwardpublishing.com/nh/NHGVPPPlaybook/ (22pp; page images resolve to online.fliphtml5.com/onward/ddtg/).
- `sots-gun-violence-commitments-2022-2026.csv` — all 34 gun-related SOTS commitments 2022–2026 with a `health_framed` flag.
- Caveat: `real_world_evidence` is desk research as of 2026-09-15, not FOIL-verified. Confirm with DOH/OGVP before publishing any "not delivered" claim.

Extraction bug fixed 2026-09-24 (`generate_later_year_trackers.py`):
- `toc_end` was set short for 2025 (12, should be 14) and 2026 (16, should be 18), so the TOC parse stopped before the last chapters and their proposals never entered the inventory. 2024's range was correct; 2022/2023 use different generators and were unaffected.
- Recovered 81 commitments: 2025 168 -> 214 (Ch.14 Social Services & Equity, Ch.15 Building a Sustainable Future), 2026 176 -> 211 (Ch.10 Protecting NY's Environment, Ch.11 Building Resilient Communities). Corpus 916 -> 997.
- Consequence: any composition analysis run before this date understated climate/environment and equity in 2025-2026. The pre-fix numbers showed climate falling to 2.4% of 2025 items; corrected it is 6.1%.
- Lesson for new years: verify `max(source_page)` against the source PDF's last content page before trusting any trend.

Composition analysis (`crosswalks/build_composition.py`):
- `section_bucket` is NOT comparable across years (2022-2024 normalized buckets, 2025-2026 raw chapter headings) and `overlap_theme` is a hand-assigned lookup whose granularity drifts by year. Neither supports a trend. The script re-classifies all rows with one title-first ruleset so residual error is uniform.
- Outputs `composition-by-domain.csv` (share of items and share of words per domain per year) and `agenda-character-by-year.csv` (new vs continuation, quantification, dollar figures, median length).
- Accuracy: ~10% unclassified, and spot-checks still find occasional wrong-bucket calls. Good for direction of travel on large moves; do NOT quote single-year shares to a decimal as fact. An LLM classification pass over the 997 items is the real fix.

Fixes 2026-10-17 (commit fa7734f, pushed and verified live):
- `build_analysis_outputs.py`: HEADERISH_2023 had listed five real 2023 Section II mental health commitments as headers
  (added in adc949e "drop header rows"), so the 2023 inventory lacked insurance coverage, school-age services,
  admissions/discharge and outpatient items and held only bullet stubs for the rest. Restored: 2023 corpus 133 -> 137.
  Consequence: 2023 commitment IDs from 2023017 on shift by +4, so old `?commitment=2023xxx` deep links point elsewhere.
- `extract_commitment_text.py`: (a) bullet blocks no longer count as item headings (chapter intros repeat item titles
  as bullets); (b) the footnote stripper no longer deletes digits after a decimal point ("$1.2 billion" had become
  "$1. billion" in 44 places); the "$1. Billion" title override was removed.
- Pipeline order: build_analysis_outputs.py -> extract_commitment_text.py -> rerun_text_inference.py -> build_site_data.py
  -> cp site/data/site-data.json docs/data/

Completeness fixes and agency provenance, 2026-12-02 (commit c6fee31 plus a follow-up the same day; pushed, live):
- Trigger: comparing the tracker with a manually built list showed whole groups of proposals missing. All were in the
  books' contents pages. Causes, all in the generators:
  - `generate_2022_tracker.py` read contents pages 11-19; the contents end on 20 (five ethics/voting proposals lost).
    A Part with no bulleted proposals (Part IV-G, the ConnectALL broadband plan) produced nothing; it is now one item.
  - `generate_2023_tracker.py` read pages 12-20; the contents end on 21 (all eleven Section XIV proposals lost).
    Also: `part` was never reset at a new SECTION, so ~80 rows carried "Part IV-C" as their subsection; and Section XI
    (child care) was labeled "Government / democracy" (now "Child care").
  - `generate_later_year_trackers.py`: the running page header glued to the last contents line of each page prefixed
    the next title, which cleaning then dropped as a "source header" (two 2024 proposals); the foreword was prepended
    to the first proposal's title (2025's middle-class tax cut).
- Group headings: `toc_structure.py` reads the contents pages independently, with nesting. In 2024-2026 an entry with
  entries nested under it is a group heading, not a proposal; `clean_later_year_rows` drops those in addition to the
  hand list (34 rows that had been counted as commitments, ten of them with no text at all).
- Corpus 1,001 -> 987 (2022 226, 2023 148, 2024 203, 2025 202, 2026 208): 20 added, 34 headings removed.
  IDs are positional, so 620 commitments were renumbered. `id-changes-2026-12-02.csv` maps old to new.
  `sots/record-health-mh/data` was remapped with it the same day.
- **Quality step (run it every time, last in the pipeline):** `run_quality_checks.py` now exits non-zero and lists
  problems if (a) any contents entry is neither in the inventory nor dropped for a stated reason, (b) a
  Section/Part/Chapter has nothing listed under it and no inventory item, (c) a heading in the body of a book matches
  no contents entry or inventory item, or (d) an inventory item has no body text. Details in
  `contents-reconciliation.csv`. `toc_structure.py` finds the contents pages itself and shares no page ranges with the
  generators, so a wrong range in a generator cannot hide from it. Run against the pre-fix data it reports 31 problems.
- Lead agency now carries its basis (`lead_agency_basis`, `lead_agency_basis_detail` in the inventories and site data):
  - `named`: the proposal's title or text names the agency (439 items). Lead = named in the title, else named most
    often; other named agencies are supporting.
  - `inferred`: nothing is named; the lead is a guess from the subject of the title (`TOPIC_AGENCY_RULES` in
    `build_analysis_outputs.py`), else from the chapter (the generators' `infer_agencies`) (494 items). The site shows
    these in italics with the reason.
  - `assigned`: `MANUAL_ROW_OVERRIDES` (7). Blank: no basis for a guess (47).
  - Checked offline against an outside list of known leads for 2022-2025: named leads agreed 85% of the time, inferred
    79%. That list is not in this repo and nothing was copied from it; it was used only to choose between rule designs.
- Trap found the same day: `choose_best_match` adds 0.15 when two items share a lead agency. Once nearly every item had
  a lead, that bonus plus the theme bonus linked items with no title word in common, and the share of "new" items fell
  from about 65% to about 46%. Fixed: the agency bonus applies only when both leads are named or assigned, and a match
  needs at least one shared title word. After any change to agency or theme assignment, check
  `crosswalks/agenda-character-by-year.csv` (`pct_new`) before and after.
- `crosswalks/build_composition.py` prints tables when run; it writes the CSVs only through `write_outputs()`.
- Pipeline order: generate_2022_tracker.py, generate_2023_tracker.py, generate_later_year_trackers.py ->
  build_analysis_outputs.py -> extract_commitment_text.py -> rerun_text_inference.py -> build_site_data.py ->
  run_quality_checks.py -> cp site/{app.js,styles.css,index.html} docs/ and site/data/site-data.json docs/data/
  (bump `?v=` in index.html when app.js or styles.css change; now 20261202).
- Adding a new year: no page range to maintain for the check. Add the book to `toc_structure.BOOKS` (and to
  `NESTED_CONTENTS` if its contents nest proposals under group headings) and to the generator and extract configs.

Mentions tab, 2026-12-07:
- Purpose: people search the SOTS book for their constituency's words (LGBTQ, Indigenous, union, Black). The tab
  counts those words in each book, by group and by word, 2022-2026, and lets a reader open every mention in context.
- `mentions_lexicon.py` holds the groups and words (38 groups, about 220 word patterns; artificial intelligence is its own group, split from business 12/7; each faith tradition is its own group, alongside a "faith in general" group). To add a group or word, edit
  it and run `python3 build_mentions.py`, then copy `site/data/mentions*.json` to `docs/data/`. Exclusions for
  other meanings ("credit union", "Cooper Union", "state in the union", "digital citizenship") sit beside each word.
- `build_mentions.py` reads the book PDFs (`pdftotext -layout`), not the inventory, so forewords, chapter
  introductions and sidebars count. Left out: contents pages (found by their look) and end notes (citations).
  A word hyphenated across a line break is rejoined; a real compound keeps its hyphen, decided by the book's own
  vocabulary. Run it after `build_site_data.py`: it uses site-data.json to link a mention to its commitment.
- Outputs: `site/data/mentions.json` (counts, words per book), `site/data/mentions-hits-YEAR.json` (every mention with
  page and snippet, fetched when a cell is clicked), `mentions-by-term.csv`.
- A group total counts a stretch of text once even if two of its words overlap there.
- The books differ in length (2022 about 56,000 words searched, 2025 about 32,000), so raw counts fall for almost
  every group after 2022. The tab's "Per 10,000 words" switch corrects for that.
- Not hand-audited: the word patterns were spot-checked in context, not read hit by hit. Broad words (families,
  business, students, equity, diverse) include general uses.
- Same day, after Ted's review: (1) a Mentions / Proposals switch. "Proposals" counts commitments whose title or text
  holds a word, once each (searched in the inventory text, so foreword mentions do not count); a word used ten times
  in one proposal counts once. (2) Groups and words sort highest-first on the most recent book. (3) The trend column
  is a five-column sparkline scaled to the row's peak, not a percent (the percent compared only the first and last
  book). (4) Hovering a number shows up to three trimmed mentions or proposal titles; data for that is in
  `mentions.json` (`samples`, `proposal_samples`); the full lists are in `mentions-hits-YEAR.json` (`__proposals`).
- Addresses (12/7/26): the site uses the URL hash. `#agencies`, `#themes`, `#mentions` (opens on proposals),
  `#mentions/words` (every-mention count), `#commitment/2024146`, `#agency/DOH`. Commitments is the default and
  has no hash. Older `?commitment=` and `?view=` links still work and are rewritten to the hash form. Logic:
  `currentHash()`, `applyHash()`, `updateUrl()` in `site/app.js`. Add a new tab's name to `VIEWS`.
