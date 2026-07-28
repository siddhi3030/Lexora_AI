# Feature Inventory — derived strictly from code (2026-07-28)

**Methodology note:** this file was produced by reading `backend/` and `frontend/` directly — every FastAPI router file, every frontend component that makes a network call, `app/main.py`'s router registration, `app/config.py`, `.env.example`, and targeted greps for language/translation/summarization/upload patterns (exact commands and matches are reproduced below). No file under `docs/project-context/` was read or used as a source for this document — where this document's claims differ from those docs, that is intentional and is exactly what `DRIFT_REPORT.md` (Stage 2) analyzes. "Tests covering it" lists a file only when it imports/exercises the module in question by name, verified via `grep`, not assumed from the module's existence.

---

## 1. Feature table

| Feature | Entry point | Files | Tests covering it | Status |
|---|---|---|---|---|
| Ask a legal question (single-shot Q&A) | `POST /api/query`, `HomePage.tsx` + `QueryInput.tsx` | `app/routers/query.py`, `generation/pipeline.py`, `generation/{scope,state,escalation,prompts,citation_gate,consent,providers,schema_models,model_content}.py`, `retrieval/pipeline.py` | `test_query_router.py`, `test_pipeline.py`, `test_pipeline_language.py`, `test_scope.py`, `test_state.py`, `test_escalation.py`, `test_citation_gate.py`, `test_prompts.py`, `test_injection_defense.py` | shipped |
| State-ambiguity capture (asks which state before answering) | `GenerationOutcome.kind == "needs_state"`, `StatePicker.tsx` | `generation/state.py`, `generation/pipeline.py` | `test_state.py`, `test_pipeline.py` | shipped |
| Out-of-scope escalation (family/immigration/tax/bankruptcy/criminal + rule-based) | deterministic branch inside `generate()` | `generation/scope.py`, `generation/escalation.py`, `EscalationScreen.tsx` | `test_scope.py`, `test_escalation.py` | shipped |
| Retrieval abstention ("insufficient confidence") | `GenerationOutcome.kind == "abstained"` | `retrieval/pipeline.py` (`ABSTENTION_THRESHOLD`), `ErrorState.tsx` (`variant="abstained"`) | `test_pipeline.py` (indirectly, via `_generate_standard_answer`); no dedicated `retrieval/pipeline.py` unit test | shipped |
| Hybrid retrieval (dense + lexical + citation-exact + rerank) | internal to `generate()`/`scan_document()` | `retrieval/pipeline.py`, `retrieval/dense.py`, `retrieval/lexical.py`, `retrieval/fusion.py`, `retrieval/embeddings.py` | `test_retrieval_state_filter.py` (via `hybrid_search` only); **`dense.py`/`lexical.py`/`fusion.py`/`embeddings.py` have no direct unit test** — only exercised indirectly | shipped, partially untested at the unit level |
| Retrieval eval harness (Recall@k/MRR/nDCG against a gold query set) | `python -m retrieval.eval` (manual, not a route) | `retrieval/eval.py`, `retrieval/gold_queries.py` | **none** — no test file imports either module | shipped as an offline tool, zero automated test coverage |
| State-jurisdiction retrieval filter (state-scoped Acts only surface for a matching state) | internal, `hybrid_search(..., state=...)` | `retrieval/pipeline.py`, `retrieval/dense.py`, `retrieval/lexical.py` | `test_retrieval_state_filter.py` | shipped |
| Citation-verification gate (quoted_passage must be a real substring of retrieved text) | internal to `generate()`/`scan_document()` | `generation/citation_gate.py` | `test_citation_gate.py` | shipped |
| Prompt-injection defense (structural delimiting + audit-only heuristic detector) | internal | `generation/injection_defense.py` | `test_injection_defense.py`, `test_scan_injection.py` | shipped |
| DPDP query-time consent gate | `consent_confirmed` field on `/api/query` | `generation/consent.py`, `ConsentNotice.tsx` | `test_consent.py` | shipped |
| Multi-turn conversation / follow-up questions (**Feature #4**) | `POST /api/conversations`, `POST /api/conversations/{id}/messages`, `GET /api/conversations/{id}/messages`, `FollowupThread.tsx` | `app/routers/conversations.py`, `conversations/{repository,context,db_models}.py` | `test_conversation_context.py`, `test_conversation_isolation.py` | shipped, login-required |
| Coverage sidebar (live "what's actually ingested") | `GET /api/coverage`, `CoverageSidebar.tsx` | `app/routers/coverage.py`, `coverageService.ts` | **none** — no test file references this router at all | shipped, zero test coverage |
| User accounts: register/login/logout/session (**Feature #5**) | `POST /api/auth/{register,login,logout}`, `GET /api/auth/me`, `AuthModal.tsx` | `app/routers/auth.py`, `accounts/{repository,security,db_models}.py` | `test_auth_router.py`, `test_accounts_repository.py`, `test_accounts_security.py` | shipped |
| Whole-app login wall | `AppLayout.tsx` | `frontend/src/components/layout/AppLayout.tsx` | none (frontend has no unit test framework at all — see §4) | shipped, **contradicts Feature #5's original "public search stays open" design per the component's own comment** — see DRIFT_REPORT.md |
| Personal document upload + storage (**Feature #5**) | `POST /api/documents`, `GET /api/documents`, `GET/DELETE /api/documents/{id}`, `DocumentsModal.tsx` | `app/routers/documents.py`, `accounts/{chunker,security,consent}.py` | `test_accounts_chunker.py`, `test_document_isolation.py` | shipped |
| Personal-document opt-in retrieval (per-query toggle) | `include_personal_documents` field on `/api/query`, `QueryInput.tsx` toggle | `retrieval/personal.py`, `generation/pipeline.py` | `test_document_isolation.py` | shipped |
| Document-upload DPDP consent (separate from query-time consent) | `GET/POST /api/documents/consent` | `accounts/consent.py` | `test_accounts_consent.py` | shipped |
| Single-document plain-language summarization (**Feature #3**) | `POST /api/documents/{id}/summarize`, `DocumentSummaryModal.tsx` | `generation/summarize.py` | `test_summarize.py` | shipped |
| Multi-document batch summarization (**Feature #7**) | `POST /api/documents/summarize`, `MultiSummaryModal.tsx` | `app/routers/documents.py::summarize_documents_batch`, reuses `generation/summarize.py` | `test_batch_summarize_and_compare.py` | shipped |
| Document comparison (**Feature #6**) | `POST /api/documents/compare`, `ComparisonModal.tsx` | `generation/compare.py`, `generation/clause_diff.py` | `test_compare.py`, `test_clause_diff.py`, `test_batch_summarize_and_compare.py` | shipped |
| Document Scan & Risk Flagging (anonymous, ephemeral) | `POST /api/scan-document`, `/scan` route, `DocumentScanPage.tsx` | `app/routers/scan.py`, `scan/{extraction,risk_flagging,pipeline,scope_guard,model_content,prompts}.py` | `test_scan_extraction.py` (3 cases skip on this host, no `tesseract` binary), `test_scan_pipeline.py`, `test_scan_risk_flagging.py`, `test_scan_injection.py`, `test_scan_scope_guard.py`, `test_scan_router.py`, `test_scan_language.py` | shipped |
| Scan-document rate limiting | `dependencies=[Depends(rate_limit_scan_document)]` on `/api/scan-document` | `app/ratelimit.py` | `test_scan_router.py` | shipped |
| **Hindi / multilingual UI + query/answer translation** — CONFIRMED REAL, see §5 for full detail | `preferred_language` field on `/api/query`, `LanguageSwitcher.tsx`, all `t()` calls | `services/translation.py`, `frontend/src/i18n/`, `frontend/src/locales/{en,hi}.json` | `test_translation_service.py`, `test_pipeline_language.py`, `test_hindi_locale_completeness.py` | shipped |
| **Multilingual Document Scan (Hindi OCR)** — CONFIRMED REAL | `preferred_language` field on `/api/scan-document` | `scan/extraction.py` (`lang="eng+hin"`), `scan/pipeline.py` | `test_scan_language.py`; 3 real-OCR cases in `test_scan_extraction.py` skip on this host | shipped |
| Draft-letter template preview | `NextSteps.tsx` → `DraftLetterModal.tsx` (only when a `next_steps` string matches `/\b(letter|draft)\b/`) | `frontend/src/components/answer/{NextSteps,DraftLetterModal}.tsx` | none (no frontend test framework) | **partial / deliberately non-functional** — download button has `disabled`, hardcoded landlord-tenant/deposit-refund template text, no backend generation behind it at all |
| Every other `next_steps` pill button | `NextSteps.tsx` | same file | none | **dead UI** — renders a `<button>` with no `onClick` handler; clicking does nothing |
| Corpus expansion (Sale of Goods Act, E-Commerce Rules, Small Cause Courts Act, CPC Order XXXVII, Code on Wages, Delhi Shops Act) | `GET /api/coverage` reflects it live; retrieved via `/api/query` | `ingestion/sources.py`, `ingestion/rules_parser.py`, `ingestion/special_sources.py` | **none** directly — `ingestion.pipeline`/`ingestion.sources`/`ingestion.rules_parser`/`ingestion.special_sources` have zero pytest coverage; verified only via manually running `python -m ingestion.cli` and `python -m retrieval.eval` against the real DB | shipped, zero automated test coverage on the ingestion machinery itself |
| Code on Wages ↔ Payment of Wages Act rollout-status limitation | internal, `generation/pipeline.py::_generate_standard_answer` | `generation/pipeline.py` (`_CODE_ON_WAGES_ROLLOUT_LIMITATION`) | `test_pipeline.py` | shipped |
| Ingestion CLI (`ingest`/`status`/`refresh`) | `python -m ingestion.cli` (not a route) | `ingestion/cli.py` | none | shipped as an offline tool, zero test coverage |
| Ingestion source-freshness refresh | `python -m ingestion.cli refresh` | `ingestion/cli.py::refresh` | none | shipped, zero test coverage, and not wired to any cron/scheduler in this repo (a comment in the old CLI docstring says "the command a cron entry should call" — no such cron entry exists anywhere in this repo) |
| Schema migrations (hand-written, idempotent) | runs on every app startup | `accounts/migrations.py` | none | shipped, zero test coverage |
| Row-Level Security (Postgres, Layer 2 isolation) | applied on every app startup | `accounts/rls.py` | `test_document_isolation.py`, `test_conversation_isolation.py` (exercise it indirectly via real DB isolation checks) | shipped |
| Personal-document encryption at rest (AES-256-GCM) | internal to document upload/download | `accounts/security.py` | `test_accounts_security.py` | shipped |
| Audit logging (structured JSONL, PII-redacted) | internal to `generate()` | `generation/audit.py` | `test_audit.py` | shipped |
| Mock-data dev path (`VITE_USE_MOCK_DATA=true`) | `HomePage.tsx` | `frontend/src/mock/{answerService,mockAnswers,indianStates}.ts` | none (frontend has no test framework) | shipped, dev-only, flagged-on by an env var that defaults off |

---

## 2. Every FastAPI route (method + path)

All confirmed registered via `app/main.py::create_app()`'s `app.include_router(...)` calls — no orphaned/unregistered router modules exist.

| Method | Path | File:line | What it does |
|---|---|---|---|
| GET | `/health` | `app/routers/health.py:6` | Liveness check, static `{"status": "ok"}` |
| POST | `/api/query` | `app/routers/query.py:60` | The main Q&A endpoint — runs `generate()` |
| POST | `/api/auth/register` | `app/routers/auth.py:67` | Create account, sets session cookie |
| POST | `/api/auth/login` | `app/routers/auth.py:79` | Authenticate, sets session cookie |
| POST | `/api/auth/logout` | `app/routers/auth.py:91` | Deletes session, clears cookie |
| GET | `/api/auth/me` | `app/routers/auth.py:102` | Current user info (requires session) |
| GET | `/api/documents/consent` | `app/routers/documents.py:102` | Whether document-upload consent is current |
| POST | `/api/documents/consent` | `app/routers/documents.py:119` | Re-confirm document-upload consent |
| GET | `/api/documents` | `app/routers/documents.py:139` | List the caller's own documents |
| POST | `/api/documents` | `app/routers/documents.py:147` | Upload a document (extract, chunk, embed, encrypt, store) |
| DELETE | `/api/documents/{document_id}` | `app/routers/documents.py:213` | Delete an owned document |
| GET | `/api/documents/{document_id}` | `app/routers/documents.py:224` | Download the decrypted original bytes |
| POST | `/api/documents/{document_id}/summarize` | `app/routers/documents.py:265` | Single-document summary (Feature #3) |
| POST | `/api/documents/summarize` | `app/routers/documents.py:288` | Batch summary, up to 5 docs (Feature #7) |
| POST | `/api/documents/compare` | `app/routers/documents.py:325` | Two-document comparison (Feature #6) |
| POST | `/api/scan-document` | `app/routers/scan.py:43` | Anonymous, ephemeral document scan + risk flagging, rate-limited |
| GET | `/api/coverage` | `app/routers/coverage.py:48` | Live list of ingested Acts + a hardcoded "coming soon" constant |
| POST | `/api/conversations` | `app/routers/conversations.py:54` | Create a conversation, seeded with an existing Q&A exchange |
| POST | `/api/conversations/{conversation_id}/messages` | `app/routers/conversations.py:87` | Submit a follow-up turn |
| GET | `/api/conversations/{conversation_id}/messages` | `app/routers/conversations.py:157` | List a conversation's turns |

---

## 3. Every frontend view/component that calls the backend

| Component | Backend route(s) hit | Client file |
|---|---|---|
| `HomePage.tsx` | `POST /api/query` (or mock, if `VITE_USE_MOCK_DATA=true`) | `api/answerService.ts` |
| `FollowupThread.tsx` | `POST /api/conversations`, `POST /api/conversations/{id}/messages` | `api/conversationsService.ts` |
| `CoverageSidebar.tsx` | `GET /api/coverage` | `api/coverageService.ts` |
| `AuthModal.tsx` / `AuthContext.tsx` | `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me` | `api/authService.ts` |
| `DocumentsModal.tsx` | `GET/POST/DELETE /api/documents`, `GET/POST /api/documents/consent`, `POST /api/documents/{id}/summarize`, `POST /api/documents/summarize`, `POST /api/documents/compare` | `api/documentsService.ts` |
| `DocumentScanPage.tsx` / `DocumentScanUpload.tsx` | `POST /api/scan-document` | `api/scanService.ts` |
| `QueryInput.tsx` | none directly — reports state up to `HomePage.tsx`, which calls the API | — |
| `StatePicker.tsx` | none directly — reports the picked state up to its parent (`HomePage.tsx` or `FollowupThread.tsx`), which re-calls the API with `state_override` | — |

Routes/views with **no** backend call at all: `DraftLetterModal.tsx` (static template, disabled download button), every non-letter `NextSteps` pill button (no handler), `SealIcon.tsx` (pure decorative SVG), `ConfidenceMeter.tsx`/`JurisdictionBadge.tsx`/`LimitationsList.tsx`/`SourceCard.tsx`/`DisclaimerFooter.tsx` (pure display components, rendered from data already fetched by their parent).

---

## 4. Every env var / feature flag

**Backend** (`app/config.py` + direct `os.environ`/`getenv` reads, confirmed via grep — `backend/.env.example` documents all of these):

| Var | File:line | Gates |
|---|---|---|
| `DATABASE_URL` | `app/config.py:15`, `ingestion/db.py:63` | Postgres connection (app role) |
| `ADMIN_DATABASE_URL` | `ingestion/db.py:69` | Postgres connection (superuser role, for `CREATE TABLE`/RLS setup) |
| `LEXORA_APP_PASSWORD` | `docker-compose.yml`, `db/init.sh` | The non-superuser `lexora_app` role's password (RLS depends on connecting as this role, not the superuser) |
| `GEMINI_API_KEY` | `app/config.py:19`, `generation/providers.py:87` | Gemini provider — generation fails loudly at startup if unset |
| `GROQ_API_KEY` | `app/config.py:20`, `generation/providers.py:117` | Groq provider (fallback + translation engine) |
| `DOCUMENT_ENCRYPTION_KEY` | `app/config.py:21`, `accounts/security.py:85` | AES-256-GCM key for personal-document encryption |
| `CORS_ALLOWED_ORIGINS` | `app/config.py:29` | Which frontend origins may call the API |
| `AUDIT_LOG_RETENTION_DAYS` | `generation/audit.py:72` | How long audit-log lines are kept (default 30) |

**Frontend** (`import.meta.env`, confirmed via grep — no `.env.example` exists for the frontend):

| Var | File:line | Gates |
|---|---|---|
| `VITE_API_BASE_URL` | `frontend/src/api/http.ts:8` | Backend base URL (defaults to `http://localhost:8000`) |
| `VITE_USE_MOCK_DATA` | `frontend/src/routes/HomePage.tsx:26` | Switches `HomePage` between the real backend and `frontend/src/mock/`'s canned answers — the only real feature flag in this codebase; defaults off (real backend) |

No other feature-flag-shaped conditionals (no LaunchDarkly/GrowthBook/config-service pattern, no `if FEATURE_X_ENABLED` style constants) exist anywhere in either tree.

---

## 5. i18n / locale / language / translation — exact matches

**Verdict up front: Hindi/multilingual support is real, extensively implemented, and shipped — it is not a stub, mock, or partial feature.** Full grep output (already run and reviewed in full during this audit):

- `grep -rniE "hindi" backend frontend/src` — 60+ matches across `services/translation.py`, `generation/pipeline.py`, `scan/pipeline.py`, `scan/extraction.py`, 5 backend test files, and 10 frontend components/comments. None are dead code or comments-only — every backend hit is inside a function that's actually called from `/api/query` or `/api/scan-document`'s real request path.
- `services/translation.py:49` — `LanguageCode = Literal["en", "hi"]`
- `services/translation.py:66` — `detect_language()`: Devanagari-Unicode-range regex, returns `"hi"`/`"en"`
- `services/translation.py:69` — `_LANGUAGE_NAME = {"en": "English", "hi": "Hindi"}`
- `generation/pipeline.py:332` — `_translate_standard_answer_for_display()`: translates `summary`/`limitations`/`next_steps` only
- `app/routers/query.py:54` — `QueryRequest.preferred_language: LanguageCode = "en"`, forwarded to `generate()`
- `app/routers/scan.py:34,53` — same field on `/api/scan-document`
- `scan/extraction.py:55` — `TESSERACT_LANGUAGES = "eng+hin"`
- `frontend/src/i18n/config.ts`, `frontend/src/i18n/languagePreference.ts` — i18next setup, `LanguageCode = 'en' | 'hi'`
- `frontend/src/locales/en.json`, `frontend/src/locales/hi.json` — exist, referenced by `i18n/config.ts:10`
- `frontend/src/components/layout/LanguageSwitcher.tsx` — the UI control, wired into `Masthead.tsx:54`

**Real, safety-relevant fact confirmed by reading the code directly (not assumed):** `sources[].quoted_passage`/`title` are structurally never translated — `_translate_standard_answer_for_display()` (`generation/pipeline.py:332`) only ever copies `summary`/`limitations`/`next_steps` onto the existing answer via `model_copy(update={...})`; there is no code path in this function that touches `sources`. The citation gate (`generation/citation_gate.py`) verifies quotes before this translation step ever runs, and always against the English-translated query/English source corpus — it never sees non-English text in any code path, by construction, not by convention.

**Real, safety-relevant gap confirmed by reading the code directly:** escalation copy (`generation/escalation.py`'s `_MESSAGES`, `_STATE_SLSA` resource names/contact info) is **never translated**. `build_escalation_answer()`'s output is returned directly from `generate()`'s escalation branch (`generation/pipeline.py`), which does not call `_translate_standard_answer_for_display()` at all — that function is only reached on the standard-answer path. A Hindi-preferring user who gets escalated sees the entire escalation message, resource names, and SLSA contact notes in English, with no indication in the response that this is untranslated. See DRIFT_REPORT.md for the safety-relevance analysis this feeds into.

**Documented, known gap (from the code's own comments, not inferred):** `services/translation.py`'s `detect_language()` is a Devanagari-Unicode-range check only — it does not detect "Hinglish" (Hindi transliterated into Latin script), confirmed by `test_translation_service.py:30`'s test name (`test_detect_language_romanized_hindi_is_not_detected_as_hindi`), which asserts this is current, intended behavior.

---

## 6. Document upload / parsing / summarization — exact matches

**Verdict up front: document summarization (single + multi-document) and document comparison are real, shipped, fully wired features — not stubs.**

- `generation/summarize.py:111` — `summarize_document(document_id, filename, document_text)`, real LLM call, returns `DocumentSummary`
- `app/routers/documents.py:265` — `POST /api/documents/{document_id}/summarize` (Feature #3, single document)
- `app/routers/documents.py:288` — `POST /api/documents/summarize` (Feature #7, batch, max 5)
- `app/routers/documents.py:325` — `POST /api/documents/compare` (Feature #6), calls `generation/compare.py::compare_documents`
- `generation/compare.py` + `generation/clause_diff.py` — deterministic clause-diffing (stdlib `difflib`), not LLM-based diffing (rewritten after a real bug — see the module's own docstring and `test_clause_diff.py`)
- `accounts/chunker.py:26` — `extract_text(content, content_type)`: pypdf for PDF, plain decode for text — used by both upload (`app/routers/documents.py:177`) and the summarize/compare text-extraction path (`app/routers/documents.py:250`)
- `scan/extraction.py:108` — `extract_scan_text(raw, content_type)`: pypdf direct-text path, falls back to PyMuPDF rasterization + Tesseract OCR (`eng+hin`) for scanned/image documents — used only by `/api/scan-document`, structurally separate from `accounts/chunker.py`'s path
- `frontend/src/components/documents/DocumentsModal.tsx` — upload form, list, delete, single-summarize button, multi-select batch-summarize button, compare trigger — all wired to real fetch calls in `api/documentsService.ts`

---

## 7. Anything reachable from the UI with no backend implementation behind it

1. **`DraftLetterModal.tsx`** — reachable by clicking any `next_steps` pill whose text matches `/\b(letter|draft)\b/` (or the Hindi equivalents). Opens a fully static template with placeholder chips (`[landlord's full name]`, etc.) and a `disabled` "Download PDF" button. No backend endpoint exists to actually populate or generate this letter. The component's own comment says this outright: "Deliberately non-functional: generation arrives with the live backend (Phase 9)" — but Phase 9 (per `CLAUDE.md`) is described as complete, and this still hasn't been connected.
2. **Every other `next_steps` pill button** (`NextSteps.tsx:37`) — renders `<button type="button">` with no `onClick` prop at all. Clicking it does nothing, silently. This is not a loading/disabled state — there is no handler to wire up in the first place.
3. **`AppLayout.tsx`'s login wall reaching a user who might expect anonymous access** — the backend (`app/deps.py:64`'s own docstring) explicitly still supports `/api/query` for anonymous callers, and `App Layout` blocks the entire UI behind login regardless. Not "missing" backend implementation exactly, but the UI no longer exposes a real, still-functional backend capability at all (see DRIFT_REPORT.md).

## 8. Anything implemented that no test exercises

Confirmed via `grep -rl "<module.path>" tests/*.py` for each candidate (not assumed from absence of an obviously-named test file):

- `retrieval/eval.py`, `retrieval/gold_queries.py` — the entire retrieval eval harness; verified only by manually running `python -m retrieval.eval`
- `retrieval/dense.py`, `retrieval/lexical.py`, `retrieval/fusion.py`, `retrieval/embeddings.py` — no dedicated unit test; only exercised indirectly through `retrieval/pipeline.py::hybrid_search` in `test_retrieval_state_filter.py`/`test_pipeline_language.py`
- `ingestion/pipeline.py`, `ingestion/sources.py`, `ingestion/rules_parser.py`, `ingestion/special_sources.py`, `ingestion/cli.py` — zero pytest coverage; verified only by manually running `python -m ingestion.cli` and inspecting the real database
- `app/routers/coverage.py` — zero test coverage of any kind
- `accounts/migrations.py` — zero test coverage
- Entire frontend (`frontend/src/`) — no unit test framework exists at all (`package.json` has no `test` script; only `lint`/`typecheck`/`build`/`verify:ui`, the last being a headless-Puppeteer script, not a unit test suite)

---

## 9. Summary answers to the two explicit "verify, don't assume" questions

- **Does Hindi/multilingual support exist in code?** Yes — confirmed extensively in §5. Real backend translation service, real frontend i18n, real per-request `preferred_language` field on both `/api/query` and `/api/scan-document`, real tests including one that round-trips a real Hindi query against the real database and asserts identical citations to the English equivalent.
- **Does document summarization exist in code?** Yes — confirmed in §6. Single-document (Feature #3), batch multi-document (Feature #7), and document comparison (Feature #6) are all real, LLM-backed (or, for comparison, deterministically diffed), fully wired from a real frontend modal through to a real backend endpoint, with passing tests for each.
