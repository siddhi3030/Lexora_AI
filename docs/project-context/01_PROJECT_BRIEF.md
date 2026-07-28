# Lexora — Project Brief (India, Consumer, v1)

Distilled from the source report *"Production Guide to Building a Legal AI Assistant"* and narrowed to the three decisions locked in on 2026-07-09: **India · Consumers · Python/FastAPI/LangChain**.

## 1. Product thesis

Lexora is a **jurisdiction-aware legal information and workflow assistant**, not a universal lawyer-in-a-box. It reduces legal-information retrieval time, improves source-backed answer quality, accelerates first-draft documents, and creates auditable workflows — it does not "replace lawyers" or give unsupervised legal advice.

## 2. Locked decisions

| Decision | Value | Why |
|---|---|---|
| Jurisdiction | India — central legislation + eCourts-supported public court services | Avoids the false-generalization risk of an unspecified jurisdiction; India Code + eCourts give a workable official-source baseline |
| Primary users | Consumers (self-serve) | Report explicitly warns against serving consumers and legal professionals from day one with the same UX/risk posture |
| Legal scope (v1) | Consumer protection, landlord-tenant, employment basics, contract explanation/review, small-claims/civil procedure | Document-heavy, sourceable from official material, lower-to-medium risk |
| Out of scope (v1) | Family, immigration, tax, bankruptcy, criminal defense, time-critical litigation strategy | High-stakes, fact-sensitive; needs supervising counsel workflows not yet built |
| Delivery model | Multi-tenant SaaS (web first, mobile-friendly) | Matches consumer self-serve posture |
| Model stack | RAG-first, model-second | Citation fidelity and source grounding are the product, not a feature |
| Backend | Python + FastAPI | Per stack decision |
| Orchestration | LangChain / LlamaIndex | Per stack decision |
| Retrieval store (v1) | PostgreSQL + pgvector + lexical index | Fewest moving parts for a first private beta; graduate to OpenSearch or Qdrant/Milvus only if corpus size or search quality demands it |
| Budget | **$0 end-to-end** — no deployment/hosting spend (added 2026-07-10) | User constraint. Target is a fully working local prototype, Phases 1–9 (updated 2026-07-11 — eval/deployment/beta phases removed from scope entirely, not deferred). Forces free-tier hosted LLMs + local open-source embeddings/reranker. See `05_TECH_ARCHITECTURE.md` and `02_ROADMAP_PHASES.md`. |

## 3. Core product goals

- Reduce time-to-answer for common consumer legal questions in scope.
- Every material claim is source-backed and citable.
- First-draft documents (demand letters, notices) generated from templates, not freeform.
- Escalate — don't guess — on anything outside scope or high-risk.
- Auditable: every answer reproducible from logs (retrieval hits, prompt version, model version, disclaimer shown).

## 4. Differentiators to build toward (from competitor analysis)

Incumbents (CoCounsel, Lexis+ Protégé, Vincent AI, Harvey, Spellbook) are enterprise/legal-professional-oriented and not public-interest/consumer-affordability focused. Lexora's white space:

- **Jurisdiction gate before answer generation** (blocking, not optional, and specifically tuned to India's central/state split).
- **Source hierarchy scoring:** official primary law > official agency/court guidance > trusted secondary commentary > model prior.
- **Trust UX for non-experts** — expose jurisdiction, source type/date, confidence band, and escalation triggers directly in the UI, since consumers (unlike incumbents' professional users) can't self-verify.
- **Consumer-safe disclaimers and escalation built in from day one** — the competitor matrix shows this as a gap across every incumbent.
- **Affordability** as a target differentiator against premium-subscription incumbents.

## 5. Non-functional targets (recommended SLOs, not sourced facts)

- Availability: 99.9%+ (standard), 99.95%+ (enterprise tier, later).
- P95 latency: <8s short Q&A, <20s document Q&A on small uploads.
- Full answer-path reproducibility from logs for audit.

## 6. Biggest open strategic question (per report)

None — resolved for v1: India, consumers, narrow legal scope. Revisit "professionals" and "other jurisdictions" only after this beachhead is validated.

## 7. What changed from the general report

The source report was jurisdiction-agnostic and covered US/EU/UK/Canada/India source maps and a 5-vendor competitor set assuming any market. This brief — and the rest of the file set — narrows everything to India + consumer. References to PACER, EUR-Lex, Justice Laws Website (Canada), and legislation.gov.uk (UK) are **not applicable to v1** and should not drive engineering decisions; they're retained in the original report only as future-expansion context.

## 8. Shipped feature additions since v1 lock (post-launch, not part of the original Phase 1–9 scope)

Added after the Phase 1–9 prototype was declared done (`21_PHASE9_INTEGRATION_CLAUDE_CODE_PROMPT.md`'s "last planned phase" framing has since been superseded by these — see `02_ROADMAP_PHASES.md` for full build detail on each). Entry points below are from `00_FEATURE_INVENTORY.md`, the code-derived audit this table was built from.

| Feature | Status | Entry point |
|---|---|---|
| Hindi / multilingual UI + query/answer translation | Shipped | `preferred_language` field on `POST /api/query`, `LanguageSwitcher.tsx` |
| Multilingual Document Scan (Hindi OCR) | Shipped | `preferred_language` field on `POST /api/scan-document` |
| Document summarization (single + batch) | Shipped | `POST /api/documents/{id}/summarize`, `POST /api/documents/summarize`, `DocumentsModal.tsx` |
| Document comparison | Shipped | `POST /api/documents/compare`, `ComparisonModal.tsx` |
| Multi-turn conversation / follow-up questions | Shipped | `POST /api/conversations`, `POST /api/conversations/{id}/messages`, `FollowupThread.tsx` |
| Corpus expansion (5 sources) + state-jurisdiction retrieval filter | Shipped | `retrieval/pipeline.py::hybrid_search`'s `state` parameter; live-reflected in `GET /api/coverage` |

Landlord-tenant remains explicitly out of scope (§2's "legal scope" row above still lists it without that caveat — treat that as stale; every other doc that touches this, and the code itself, excludes it for lack of a central Act). This table will drift the same way that one did if it isn't updated alongside future feature work — check it against `00_FEATURE_INVENTORY.md` before trusting it long after this date (2026-07-28).
