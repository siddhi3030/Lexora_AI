# ADR-008: User accounts, session auth, and personal-document isolation

**Status:** Resolved — documents Feature #5 as actually implemented
**Date:** 2026-07-28 (written retroactively; Feature #5 itself shipped 2026-07-14)

## Context

This ADR was referenced by `accounts/db_models.py`'s own module docstring
(`backend/docs/adr/0008-user-accounts-document-isolation.md`) from the day
Feature #5 shipped, but the file itself was never actually written — a
dangling reference, found during a 2026-07-28 doc-vs-code reconciliation
pass (`00_FEATURE_INVENTORY.md`/`DRIFT_REPORT.md`). Every other ADR
reference in the codebase (ADR-003, 004, 005, 006, 007) points to a real
file; this was the one exception.

Feature #5 added three things on top of the completed Phase 1–9
prototype: real authentication (register/login/logout/sessions),
encrypted personal-document upload, and opt-in personal-document
retrieval feeding the same citation-gate/injection-defense pipeline
public search already used. This ADR documents what was actually built,
per the real code in `accounts/`, `app/deps.py`, and `app/routers/auth.py`
— not a pre-build design spec, since no separate one exists; the
"original design" this ADR checks against is the intent recorded in
`CLAUDE.md`'s own Feature #5 narrative at the time, which is largely
consistent with what shipped, with the specific divergences called out
below rather than smoothed over.

## Decision

**Authentication.** `accounts/security.py`: passwords hashed with
Argon2id via `argon2-cffi`'s `PasswordHasher()`, using the library's
current default cost parameters (not independently tuned/benchmarked for
this deployment). Sessions are server-side and opaque, not JWT: a 32-byte
random token (`secrets.token_urlsafe(32)`) is generated per login, and
only its `sha256` hex digest is ever persisted (`UserSession.token_hash`)
— a stated, deliberate choice (see the function's own docstring) that a
fast hash is correct here because the token is already high-entropy
random data, not a low-entropy secret needing a slow password-hashing
algorithm. The raw token is set as an `httpOnly`, `SameSite=Lax` cookie
(`app/routers/auth.py`), `secure=False` (a permanent characteristic of
this project per ADR-004 — local Docker Compose only, never served over
HTTPS anywhere), with a fixed 14-day expiry (`SESSION_LIFETIME =
timedelta(days=14)`, `accounts/repository.py`).

**Isolation — two independent layers, both mandatory, not either/or.**
Layer 1 (`accounts/repository.py`, `retrieval/personal.py`): every
function touching `user_documents`/`user_document_chunks` takes `user_id`
as a mandatory keyword-only argument, and calls
`accounts/rls.py::set_current_user()` as its first action — so Layer 2 is
engaged automatically by calling these functions correctly, never a
separate step a caller has to remember. Layer 2 is real Postgres
row-level security (`ENABLE ROW LEVEL SECURITY` + `FORCE ROW LEVEL
SECURITY` on `user_documents`, `user_document_chunks`, and — extended for
Feature #4 — `conversations`/`conversation_messages`). **A real, necessary
pivot mid-build, not part of any prior plan:** the only Postgres role that
existed before Feature #5 (`lexora`, the Docker image's bootstrap
`POSTGRES_USER`) is an unstrippable superuser, and Postgres superusers
unconditionally bypass RLS regardless of `FORCE` — RLS was completely
inert until a second, genuinely non-superuser role (`lexora_app`,
`NOSUPERUSER NOBYPASSRLS`) was created for the application to actually
connect as. This was confirmed with the user before making the change
(via `AskUserQuestion`, per `CLAUDE.md`'s own account of Feature #5), not
assumed.

**Personal-document encryption.** `accounts/security.py`: AES-256-GCM via
the `cryptography` library, one fresh random 12-byte nonce (`os.urandom`)
generated per encryption call — required for AES-GCM's security
guarantee, since reusing a nonce under the same key breaks it. The key
(`DOCUMENT_ENCRYPTION_KEY`, base64-encoded 32 bytes) lives only in the
gitignored `backend/.env`. Only the original uploaded file bytes are
encrypted this way; the extracted, chunked `chunk_text` used for
retrieval is stored in plaintext (Postgres can't full-text-search or
embed encrypted bytes) — an accepted tradeoff, already tracked as backlog
L17, protected only by the two isolation layers above, not by encryption.

**Consent.** A separate, itemized, upload-time DPDP consent
(`accounts/consent.py`, `User.document_llm_consent_at` +
`document_llm_consent_version`) distinct from the general per-query
consent (`generation/consent.py`) — captured once per account at first
upload, not re-asked per request.

## Consequences

- Isolation is defense-in-depth: a bug in application code (a repository
  function called wrong, a future endpoint that bypasses the repository
  layer entirely) still cannot leak one user's documents to another,
  because the database itself refuses via RLS — verified directly, not
  just unit-tested, by a raw-SQL test that sets `app.current_user_id` and
  skips the repository layer on purpose (`test_document_isolation.py`).
- `hybrid_search()` (public retrieval) required zero changes and is
  provably unaffected — personal-document search is a fully separate
  function (`retrieval/personal.py::personal_document_search`) rather than
  a parameter added to the existing one.
- **Divergence from the original design, found while writing this ADR —
  none of these are new bugs introduced today, but none were previously
  written down anywhere either:**
  1. `User.document_llm_consent_version` did not exist in the initial
     Feature #5 build. It was added later, when Feature #3
     (summarization) broadened what "using your documents" actually means
     enough that the original consent copy needed to change — a stored
     consent whose version is behind the current one no longer satisfies
     `require_document_consent`, even though
     `document_llm_consent_at` is non-NULL. This is a real, sensible
     evolution, not a mistake, but it means the *original* Feature #5
     consent model (one boolean-ish "has this user ever consented" fact)
     was insufficient by design almost immediately, once a second
     document-processing feature existed.
  2. Expired `sessions` rows are checked at read time
     (`get_user_by_session_token` compares `expires_at`) but are **never
     deleted**. There is no cleanup job anywhere in this codebase. This
     doesn't allow an expired session to authenticate anything, but the
     table grows unboundedly forever — a real gap against
     `05_TECH_ARCHITECTURE.md`'s "configurable retention/deletion" security
     baseline that was never called out until now.
  3. `authenticate()` (`accounts/repository.py`) has no failed-login
     rate limiting or account lockout of any kind — this predates, and is
     unrelated to, `app/ratelimit.py` (which only covers
     `/api/scan-document`, see backlog L31). A credential-stuffing attempt
     against `/api/auth/login` is currently unthrottled.
  4. Argon2id's cost parameters are whatever `argon2-cffi`'s
     `PasswordHasher()` defaults to for the installed library version —
     never independently benchmarked or tuned against this deployment's
     actual hardware, unlike, say, the empirically-derived reranker
     abstention threshold in ADR-006. Reasonable for a local prototype;
     worth revisiting if this were ever to run somewhere with real
     adversarial load.
- None of the four items above are severe enough to justify blocking
  anything already shipped — they're recorded here so a future session
  doesn't have to rediscover them from scratch, per this project's own
  documentation convention.

## Alternatives considered

- **JWT instead of server-side sessions** — rejected; server-side
  sessions make revocation (logout, and any future "sign out all
  devices") a simple `DELETE`, whereas a JWT would need a separate
  revocation-list mechanism to get the same property, for no benefit at
  this project's scale (one process, one database, no distributed
  auth-verification need).
- **Reusing the existing `lexora` Postgres role for the app connection**
  — rejected once discovered that superusers unconditionally bypass RLS;
  this was the actual, real mid-build correction described above, not a
  hypothetical.
- **Encrypting `chunk_text` too, not just the original file** — rejected
  for this phase: full-text search and embedding both need to operate on
  plaintext, and decrypt-then-index-then-discard on every ingestion would
  add real complexity for a local, single-operator prototype. Tracked as
  an accepted tradeoff (backlog L17), not silently dropped.
