# India Source Map — for Phase 2 (Data Ingestion)

The original report covered India lightly (one row in a five-jurisdiction table). This expands it for the India-first build, with current access notes as of mid-2026.

## Primary/official sources

| Source | What it covers | Access notes |
|---|---|---|
| **India Code** (indiacode.nic.in) | Central Acts, subordinate legislation, search | Official, free, public. Primary source for statute text — start here for consumer-protection, employment, contract-law statutes. |
| **eCourts ecosystem** — five distinct surfaces, don't conflate them: | | |
| — Case Information System (CIS) | Runs inside court complexes; not directly public | Not a public ingestion source. |
| — eCourts Services portal/app | Citizen-facing case status, cause lists | Public, but scraping/automation needs care — check terms before building an automated pipeline against it directly. |
| — National Judicial Data Grid (NJDG) — njdg.ecourts.gov.in | Aggregated pendency/disposal stats + order/judgment repository for District & Subordinate Courts and High Courts | Public dashboard, government-run, under the e-Committee of the Supreme Court. Good for court-level metadata and case status, not full-text legal research by itself. |
| — Judgment Search portal | Full-text search of decided matters | Public. |
| **Supreme Court of India** judgments (JUDIS / e-SCR) | Apex court judgments | Official; treat as highest-precedential-signal source. |
| **State legislature / gazette portals** | State amendments to central Acts, state-specific rules (e.g., state Rent Control Acts, Shops & Establishments Acts) | Fragmented by state — budget real ingestion-engineering time here; this is the actual India complexity, not the central-law layer. |

## Third-party/aggregator sources (not official, use with clear provenance labeling)

| Source | Notes |
|---|---|
| **Indian Kanoon** | Widely used free case-law search engine; good for cross-checking, not a substitute for official text in your source-hierarchy scoring. |
| **eCourtsIndia.com (third-party API)** | Commercial REST API layering unified search over the fragmented eCourts surfaces (case status, orders, cause lists) across Supreme Court/25 High Courts/600+ district courts. Useful engineering shortcut for Phase 2/Phase 6 case-status features, but it's a paid third-party layer over public data, not itself an official source — label it accordingly in your source-hierarchy scoring (`06_COMPLIANCE_SAFETY_CHECKLIST.md`) and don't present its output as equivalent to official primary law. |
| **SCC Online / Manupatra** | Premium commercial legal databases used by Indian law firms; not needed for a consumer-scope v1, but relevant if Lexora ever moves toward the "legal professionals" segment. |

## Ingested sources (the actual vetted allowlist — nothing is ingested unless it's listed here first)

Every row below was added here *before* `backend/ingestion/sources.py` was updated to ingest it, per this project's "only ingest from the vetted source map" control. `backend/ingestion/sources.py` is the authoritative machine-readable registry (exact URLs, dates, practice-area tags); this table is the human-readable gate a new source has to clear first.

| Act/Rules | Jurisdiction | Official source URL | Ingested |
|---|---|---|---|
| The Indian Contract Act, 1872 | IN (central) | https://www.indiacode.nic.in/bitstream/123456789/2187/2/A187209.pdf | Phase 5 (2026-07-12) |
| The Payment of Wages Act, 1936 | IN (central) | https://www.indiacode.nic.in/bitstream/123456789/8324/1/payment_of_wages_act_1936.pdf | Phase 5 (2026-07-12) |
| The Consumer Protection Act, 2019 | IN (central) | https://www.indiacode.nic.in/bitstream/123456789/16939/1/a2019-35.pdf | Phase 5 (2026-07-12) |
| The Sale of Goods Act, 1930 | IN (central) | https://www.indiacode.nic.in/bitstream/123456789/2390/1/193003.pdf | 2026-07-28 corpus expansion |
| Consumer Protection (E-Commerce) Rules, 2020 | IN (central, delegated legislation under the Consumer Protection Act) | https://thc.nic.in/Central%20Governmental%20Rules/Consumer%20Protection%20(E-Commerce)%20Rules,%202020.pdf — a .nic.in government mirror, used because the issuing ministry's own site (consumeraffairs.nic.in) returned a TCP connection timeout from this environment, and India Code's own subordinate-legislation search interface couldn't be resolved to a stable direct URL for this specific document within reasonable effort. Legally identified as G.S.R. 462(E), dated 23 July 2020, confirmed against the fetched text itself, not assumed. **Source-quality caveat**: this copy is a scan with no text layer (OCR'd via Tesseract, not a clean digital extraction like every other row here) — see `backend/ingestion/special_sources.py`'s docstring and `11_KNOWN_LIMITATIONS_BACKLOG.md` (L23) for the full caveat. | 2026-07-28 corpus expansion |
| The Provincial Small Cause Courts Act, 1887 | IN (central) | https://www.indiacode.nic.in/bitstream/123456789/2312/4/A1887-9.pdf | 2026-07-28 corpus expansion |
| Code of Civil Procedure, 1908 — Order XXXVII (Summary Procedure) only | IN (central) | https://www.indiacode.nic.in/bitstream/123456789/13813/1/the_code_of_civil_procedure,_1908.pdf — only the Order XXXVII segment (7 rules) is ingested, deliberately extracted out of the ~300-page full Code; the rest of the CPC is out of scope for this ingestion. | 2026-07-28 corpus expansion |
| The Code on Wages, 2019 | IN (central) | https://www.indiacode.nic.in/bitstream/123456789/15793/1/aA2019-29.pdf — the "as on 21 November 2025" consolidated text, matching the real central notification date. **Supersession note**: partially supersedes the Payment of Wages Act, 1936 (both rows are kept ingested and retrievable — see that Act's own row and `11_KNOWN_LIMITATIONS_BACKLOG.md`'s tracked rollout-status item). | 2026-07-28 corpus expansion |
| The Delhi Shops and Establishments Act, 1954 | **Delhi (state, not central)** | https://www.indiacode.nic.in/bitstream/123456789/13587/1/delhishopsnestablishmentsact.pdf — India Code also indexes state Acts, not only central ones. This is this project's first state-level ingested source; `retrieval/pipeline.py::hybrid_search` gained a state-jurisdiction filter the same phase so this Act is only ever retrieved for a query whose confirmed state is Delhi (see `05_TECH_ARCHITECTURE.md`/the corpus-expansion phase report for why this was added rather than assumed safe). | 2026-07-28 corpus expansion |

## Source hierarchy for scoring (apply per the report's rule: official primary law > official agency/court guidance > trusted secondary > model prior)

1. India Code statute text, Supreme Court/High Court judgments from official portals, state gazette notifications.
2. NJDG/eCourts case-status metadata, official agency guidance (e.g., consumer affairs ministry FAQs).
3. Indian Kanoon and other secondary case-law aggregators, reputable legal commentary.
4. Model prior — only ever as a last resort with abstention/low-confidence flagging, never presented as equivalent to 1–3.

## What's structurally different from a US/EU-style build

- India's judiciary produces an enormous *volume* signal (~5+ crore/54 million pending cases as of Feb 2026 across courts) but the full-text corpus is fragmented across five different eCourts surfaces with per-state UI/data-model differences — plan real engineering time for normalization, not just parsing.
- Central legislation (India Code) is comparatively clean; state-level law is where the real ingestion complexity lives — mirrors the report's warning that "state-law depth must be handled separately."
- There is no PACER-equivalent paywall at the central level, which is a genuine advantage over the US path the original report described — India's official sources are free, which materially changes the cost model in `02_ROADMAP_PHASES.md` (no per-page ingestion fees to budget for, unlike PACER's $0.10/page).

## Regulatory/compliance context that affects ingestion & retention design

- **DPDP Act 2023 + DPDP Rules 2025:** Rules notified 13 Nov 2025, phased enforcement — Phase 1 (Data Protection Board established) effective immediately; Phase 2 (Consent Manager framework) from 13 Nov 2026; full enforcement (core Data Fiduciary obligations, breach notification, rights handling) from 13 May 2027. Treat 2026 as the "build year" — design consent capture, purpose limitation, data minimization, and breach-notification flows now so you're not retrofitting them before the May 2027 deadline. Penalties can reach ₹250 crore for serious violations.
- **Bar Council of India (BCI):** As of mid-2026, BCI has issued **no formal guidance** on AI use in legal practice — unlike the ABA (Opinion 512, July 2024) or the Bar Council of England & Wales (updated Nov 2025). Individual bodies are filling the gap ad hoc: the Bombay Bar Association published advisory (non-binding) AI guidelines in July 2025, and the Kerala High Court published binding AI-use policy for its district judiciary. Don't wait for BCI guidance to build safeguards — the Supreme Court is already sanctioning fabricated-citation filings (see below), so build the citation-verification gate now regardless of formal bar guidance.
- **Supreme Court scrutiny of AI-fabricated citations:** In Feb 2026, a Supreme Court bench (CJI Surya Kant, Nagarathna J., Bagchi J.) publicly flagged fabricated case citations filed via AI tools (e.g., a non-existent "Mercy v. Mankind" case), following earlier December 2025 and Bombay High Court incidents. This is direct, current validation of the source report's "mandatory quote-and-cite validation" requirement — it is not theoretical for the India build, it is an active judicial-scrutiny risk. Lexora's target use case (consumer self-serve, not court filings) reduces direct exposure, but any drafting feature that could feed into a filing must inherit the same verification discipline.
- **MeitY India AI Governance Guidelines (Nov 2025):** Non-binding "light-touch" national guidance under the IndiaAI Mission — seven principles ("sutras"), favors innovation with harm mitigation via existing law rather than new AI-specific statute (the standalone AI Ethics and Accountability Bill, 2025 is a Private Member's Bill, not yet enacted). Useful as a governance-framing reference, not a compliance requirement.

*Update this file whenever BCI issues formal guidance or the DPDP Rules' remaining delegated provisions (cross-border transfer restrictions, Significant Data Fiduciary designations) are notified — both are open items as of mid-2026.*
