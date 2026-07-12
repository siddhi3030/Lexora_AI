# Known Limitations & Action Items Backlog (reset 2026-07-11)

**Reset for the UI-first restart.** The previous version of this file tracked gaps in the discarded Phase 1/2 backend code (Docker verification, Contract Act ingestion gaps, etc.) — those are moot now that code is archived, not being built on. Starting fresh. Same format as before: log every phase's real gaps here rather than letting them live only in chat scrollback.

## Action items (things only the user can do — not code)

| # | Item | Why it matters | Status |
|---|---|---|---|
| A1 | Create a git remote (GitHub or otherwise), push, and confirm CI actually runs green | Phase 4's CI workflow exists but has never executed — no remote exists yet to push to | Open |

## Known limitations (engineering follow-ups, not user actions)

| # | Item | Why it matters | Status |
|---|---|---|---|
| L1 | `effective_date` for the Payment of Wages Act and Consumer Protection Act falls back to `enactment_date` (`effective_date_is_simplified=True`) because both Acts' real commencement is by separate Central Government notification, not a fixed date in the Act's own text, and the actual notification dates weren't confirmed from the ingested PDF itself | Phase 7 generation must not present these dates as verified law — the flag exists precisely so downstream code can gate on it | Open — revisit if/when a phase needs real per-provision commencement dates (likely Phase 6/7 quality pass) |
| L2 | Chunk text still carries occasional inline amendment-bracket noise (e.g. a stray `3[` mid-sentence marking where a later amendment's inserted text begins) that isn't stripped — distinct from the footnote-*line* stripping that chunker.py does handle | Cosmetic only (spot-checked across all 3 Acts, doesn't affect section identity, citation, or completeness) but could look odd if quoted verbatim in a generated answer | Open — a full inline-bracket normalization pass is real additional work, deferred rather than rushed |
| L3 | Per-chunk `source_url` is the Act's whole-PDF URL, not a deep link to the specific section (India Code's per-section URLs need internal DB IDs not available without scraping their search API) | Still a real, traceable, official source per chunk — just not maximally precise | Open — low priority unless a future phase specifically needs section-level deep links |
| L4 | Landlord-tenant has zero ingested sources (state-law territory, no central Act) despite being an in-scope launch practice area per `01_PROJECT_BRIEF.md` | Any query in this practice area has nothing to retrieve against yet; a real dense-retrieval test against a landlord-tenant query during Phase 6 returned irrelevant Contract Act clauses at a cosine similarity high enough (~0.61) that it's a genuine near-miss for the abstention threshold, not just a low-confidence toss-up | Open — flagged by Phase 5's kickoff as a known gap, not something to solve here; needs a state-by-state ingestion plan in a future phase |
| L5 | The retrieval abstention threshold (ADR-006, `-8.0`) is a single global constant tuned to the current 587-chunk/3-Act corpus and the current reranker model; it doesn't yet distinguish "genuinely out-of-scope topic" from "in-scope topic the pipeline did a bad job retrieving for this particular phrasing" — both abstain identically | Phase 7/8 may need to route these two cases differently (e.g. escalation vs. a clarifying question) | Open — re-derive from fresh score samples if the corpus grows or the reranker model changes; revisit the single-bucket behavior if Phase 7/8 needs the distinction |
| L6 | Citation-code query detection (`retrieval/lexical.py`'s `_CITATION_PATTERN` and `_ACT_ALIASES`) is a fixed regex + a short hand-written list of Act-name aliases, not a general NLU classifier | Works for the phrasings tested in the gold set ("section 15", "s. 15(3)", "§ 15", "...of the Contract Act") but will miss citation phrasings not covered by the pattern, and act-name disambiguation only recognizes the 3 currently-ingested Acts by name | Open — low priority at 3 Acts; revisit if the corpus grows to enough Acts that silent act-name misses become likely |

## Review cadence

Skim this file at the start of every new phase kickoff.
