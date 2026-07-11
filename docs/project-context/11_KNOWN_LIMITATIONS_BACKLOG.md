# Known Limitations & Action Items Backlog (reset 2026-07-11)

**Reset for the UI-first restart.** The previous version of this file tracked gaps in the discarded Phase 1/2 backend code — those are moot. Log every phase's real gaps here rather than letting them live only in chat scrollback.

## Action items (things only the user can do — not code)

1. ~~**Provide `lexora_ui_concept_v1.html`**~~ — **RESOLVED 2026-07-11**: file added to repo root during Phase 3; tokens fully reconciled (see Phase 3 fidelity check in the session log). Kept in repo as the visual reference.
2. **Review the escalation-screen copy** (`EscalationScreen.tsx` + `escalationAnswer` mock in `mockAnswers.ts`) — highest-stakes copy in the product. Phase 3 report includes it verbatim for tone sign-off.
3. **Decide the confidence meter's numeric label** — the mockup shows "84%" but the schema has no numeric confidence field (only high/medium/low), so rendering a number would be invented precision. Phase 3 ships the meter with level-mapped fill (84/56/28%) and *no* numeric text. If a real % is wanted, the schema needs a field for it (Phase 7 decision).
4. **Decide the citation-code chip content** — the mockup's chip shows a statutory section ref ("§ 15(3)") but no schema field carries a section reference; Phase 3 renders `source_id` in the chip instead. If §-refs are wanted, add a `section_ref` (or similar) field to `Source` in the schema doc.
5. **Add a git remote and push, to actually exercise `backend-ci.yml`** — the Phase 4 CI workflow (`.github/workflows/backend-ci.yml`) has been reviewed for correctness (mirrors the local `uv sync --all-groups && ruff check && ruff format --check && mypy && pytest` sequence that passes locally) but has **never executed**, since this repo has no remote configured. "CI runs green on a real push" is unverified until this happens — flagged rather than assumed.
6. **Get free-tier API keys when Phase 7 needs them** — `backend/.env.example` has `GEMINI_API_KEY`/`GROQ_API_KEY` placeholders (Google AI Studio, Groq console); no keys needed yet, nothing calls them until the generation layer.

## Known limitations (engineering follow-ups, not user actions)

1. **(Phase 3) `jurisdiction.forum` and `issue_tags` are not visually rendered** — the mockup displays neither; forum is exposed as the badge's `title`/hover only. Revisit when a screen needs them (likely source-detail or Phase 7 debugging views).
2. **(Phase 3) Non-letter `NextSteps` buttons remain inert** — real actions arrive with the live backend (Phase 9). The draft-letter button opens the template preview modal (non-functional download by design until Phase 9).
3. **(Phase 3) Empty state, error state, state picker, escalation screen, and letter modal have no mockup equivalent** — designed in the mockup's language (tokens, pills, cards) but the specific layouts are original; worth a design pass if the mockup ever grows those screens.
4. **(Phase 3) State detection is a keyword map** (`indianStates.ts`) — real jurisdiction detection is Phase 7/8 backend work; the picker fallback is the honest path either way.
5. **(Phase 3) Mock answers' body text doesn't adapt to a picked state** — picking Karnataka for the deposit question swaps the badge/jurisdiction but the fabricated summary still says "state Rent Control framework" generically. Fine for mock; real answers are state-specific by construction.
6. **(Phase 2, unchanged) Answer components render mock content only** — "mock data" notice stays until Phase 9 swaps `answerService` for real fetches.
7. **(Phase 3) `verify:ui` script assumes Brave at the default macOS path** — override with `LEXORA_BROWSER`; CI-ifying it is Phase 4+ work.
8. **(Phase 4) No frontend CI job exists** — `backend-ci.yml` is scoped to `backend/` only, per this phase's kickoff instructions. The frontend has no automated CI gate yet (pre-commit is local-only); worth a `frontend-ci.yml` in a later phase if that matters before Phase 9 integration.
9. **(Phase 4) Health check doesn't verify DB connectivity** — `GET /health` returns 200 based on the app being up, not on a live query against Postgres. Fine for this phase's scope (no DB-dependent code exists yet); revisit once Phase 5/6 add real DB usage.
10. **(Phase 4) `mypy --strict` is not yet exercised against any DB/ORM code** — the only app code today is config + a static-dict health route, so strict mode passing is a low bar. Watch for friction once SQLAlchemy models (Phase 5+) are added — async ORM code often needs `mypy` plugin config.

## Review cadence

Skim this file at the start of every new phase kickoff.
