# Phase 2 Kickoff Prompt — for Cowork

Paste this as the first message in a new Cowork session. Attach `00_CLAUDE_PROJECT_INSTRUCTIONS.md`, `01_PROJECT_BRIEF.md`, `02_ROADMAP_PHASES.md`, `03_INDIA_SOURCE_MAP.md`, `04_ANSWER_SCHEMA_AND_PROMPTS.md`, `05_TECH_ARCHITECTURE.md`, and `06_COMPLIANCE_SAFETY_CHECKLIST.md`. If you still have the Phase 1 repo (`lexora-phase1.zip` or its unzipped folder), attach/upload that too so Cowork builds on top of it instead of starting fresh.

---

```
I'm building Lexora — a jurisdiction-aware AI legal information assistant
for India, consumer self-serve. Phase 1 (repo scaffold, ADRs, CI,
health-check) is done. I need you to execute Phase 2: Data Layer — India
Source Ingestion Pipeline.

CONTEXT
Read all attached files before starting. Key ones for this phase:
- 03_INDIA_SOURCE_MAP.md — which sources are official vs. secondary, and
  their access notes
- 04_ANSWER_SCHEMA_AND_PROMPTS.md — the exact chunk/document annotation
  JSON schema this phase must produce
- 06_COMPLIANCE_SAFETY_CHECKLIST.md — provenance and retention rules that
  apply to ingestion from day one
- 05_TECH_ARCHITECTURE.md — the data flow this phase sits in, and the
  $0 budget constraint (see "Budget constraint" section)

Hard constraint carried over from Phase 1: $0 budget, local-only, no
deployment. Use only free/open-source Python libraries for scraping and
parsing (requests/httpx, BeautifulSoup/lxml, pdfplumber or PyMuPDF for
PDF Acts). No paid scraping/parsing services.

SCOPE FOR THIS PHASE — READ CAREFULLY
Phase 2 produces chunked, annotated TEXT records in Postgres. It does NOT
generate embeddings or do any retrieval — that's Phase 3. Add a vector
column to the schema if you want it ready, but leave it unpopulated. Don't
build retrieval logic here.

Source scope: start with India Code (central Acts) only — per
03_INDIA_SOURCE_MAP.md, this is the cleanest source and the actual
eCourts ecosystem is five separate surfaces with real per-state
complexity that's out of scope for a first pipeline run. Ingest real,
complete text (not placeholder/lorem-ipsum data) for these three central
Acts, chosen to map onto in-scope practice areas from 01_PROJECT_BRIEF.md:

1. Consumer Protection Act, 2019 (consumer_protection)
2. Indian Contract Act, 1872 (contract_explanation)
3. Payment of Wages Act, 1936 OR Industrial Employment (Standing Orders)
   Act, 1946 — pick whichever has cleaner source text (employment_basics)

Flag explicitly, don't silently skip: landlord-tenant is state-law
territory (Rent Control Acts vary by state), so no central Act covers it.
That's a known gap for a later phase, not something to solve here.

If you also want a small eCourts-derived slice to validate that part of
the pipeline shape, keep it minimal — a handful of judgments from the
official Judgment Search portal or Supreme Court e-SCR, clearly tagged
by source tier. Do not build automated scraping against the eCourts
Services portal/app specifically — 03_INDIA_SOURCE_MAP.md flags that one
as needing ToS review before automation, and that review hasn't happened.
If court-data ingestion turns out to be nontrivial, defer it entirely and
say so rather than building something fragile to hit a deadline.

DELIVERABLES

1. Ingestion parsers
   - A statute/section-aware parser for India Code Acts: given an Act,
     produce a hierarchical breakdown (Chapter > Part > Section >
     Sub-section) rather than flat text — the answer-quality requirement
     in Phase 4 depends on being able to cite a specific section, not
     just "this document somewhere."
   - (Optional, only if in scope per above) a minimal judgment parser
     for the small eCourts-derived slice.

2. Metadata schema + storage
   - Implement the chunk/document annotation schema from
     04_ANSWER_SCHEMA_AND_PROMPTS.md exactly: doc_id, jurisdiction
     (e.g. "IN" for central Acts), source_type, citation, effective_date,
     supersedes, practice_areas, risk_tags, and per-chunk labels
     (section_path, contains_rule_text, contains_deadline,
     contains_exceptions).
   - Postgres schema/migration for documents + chunks tables matching
     this shape, building on the Phase 1 Docker Compose Postgres
     instance (pgvector extension already enabled — leave the vector
     column present but null for now).
   - Every chunk must carry a traceable path back to the official source
     URL/citation it came from. This is the single most important
     property of this phase's output — Phase 4's citation-verification
     gate is only as good as the provenance Phase 2 attaches now.

3. De-duplication + versioning
   - Hash-based de-dup on content + citation so re-running ingestion
     doesn't create duplicate rows.
   - Versioning: if an Act is amended, keep the prior version rather than
     overwrite it, and set `supersedes` on the new version.

4. Source-freshness re-ingestion job
   - A script that re-checks the source Acts for changes and re-ingests
     if needed. For a local $0 prototype, a simple CLI command
     (e.g. `python -m ingestion.freshness_check`) plus a documented local
     cron example is enough — no cloud scheduler.
   - Actually run it twice against the same source and confirm the
     second run doesn't duplicate unchanged content.

EXIT CRITERIA — verify all before declaring Phase 2 done
[ ] At least one full pipeline run ingests a REAL India Code Act
    end-to-end into chunked, labeled records in Postgres — run it, don't
    just write the code. Show me a query result proving real chunked
    text with correct metadata is sitting in the table.
[ ] All three target Acts ingested with correct practice_area tags
[ ] Every chunk traces back to a real citation/section path — spot-check
    a few chunks against the actual Act text
[ ] De-dup verified: re-running ingestion on the same Act doesn't create
    duplicate chunks
[ ] Freshness job re-runs on a schedule without manual intervention —
    demonstrated by actually running it twice, not just a config file

HOW TO WORK
- Produce real files and actually run the pipeline against real source
  text — a parser that's never been run against the real India Code site
  doesn't meet the exit criteria.
- If India Code's site structure makes clean section-level parsing
  genuinely hard for a given Act, say so and show me what you got instead
  of silently flattening the hierarchy.
- Don't touch Phase 3 territory (embeddings, retrieval, reranking).
- If you hit a real ambiguity (e.g. an Act's official text is only
  available as a scanned PDF with no clean text layer), ask me rather
  than guessing at a workaround that might produce bad data quietly.

WHEN DONE, GIVE ME
1. A summary of what was built and which sources were actually ingested
2. The exit-criteria checklist, each item marked done/not done — and for
   anything you couldn't actually run/verify yourself, say so explicitly
   rather than marking it done on the strength of the code existing
3. Any scope calls you made that I should confirm (e.g. if you did
   attempt an eCourts slice, or hit a source you couldn't parse cleanly)
4. A one-line status update for the Lexora phase tracker
```
