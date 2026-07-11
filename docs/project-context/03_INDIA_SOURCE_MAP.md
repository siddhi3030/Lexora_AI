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
