# Phase 9 Kickoff Prompt — API & Integration (Claude Code / VS Code)

**This is the last planned phase.** Everything since Phase 1 has been building toward this moment: a real question, typed into the real UI, answered for real. Phases 10+ don't exist in this plan — see `02_ROADMAP_PHASES.md`'s scope note.

---

```
This is Phase 9: API & Integration, from
docs/project-context/02_ROADMAP_PHASES.md (UI-first roadmap v2). Phase 8
(safety/compliance layer, all 4 red-team categories passing against the
live system) is done and committed. THIS IS THE LAST PLANNED PHASE.

CONTEXT
Everything real exists in pieces but has never been connected end to end:
- Phase 4 deliberately left routers/ empty for this phase to fill.
- Phase 6 has real hybrid retrieval. Phase 7 has real generation with
  citation validation. Phase 8 wraps both in consent/audit/injection
  defense and requires consent_confirmed=True before any LLM call.
- Phase 2/3 built the real frontend — AnswerCard, escalation screen,
  state-capture flow, error states — all currently fed by mock data.
- Nothing has ever called the real backend from the real frontend. That's
  this phase's entire job.

DELIVERABLES

1. Backend API endpoint(s)
   - Build the actual FastAPI route(s) (e.g. POST /api/query) that chain:
     consent check (Phase 8) -> jurisdiction/retrieval (Phase 6) ->
     generation (Phase 7) -> returns the GenerationOutcome as JSON
     (needs_state / abstained / answer, where answer is
     StandardAnswer | EscalationAnswer per the schema file).
   - Confirm CORS actually allows the real Vite dev server origin with a
     real browser request — not just reviewing the Phase 4 config.

2. Frontend: replace the mock-data layer with real calls
   - QueryInput's submit now calls the real endpoint. Add a
     VITE_API_BASE_URL (or equivalent) config pointing at the local
     backend.
   - Consent UI: the backend requires consent_confirmed=True before any
     LLM call. Nothing in the frontend surfaces this yet — build a real
     consent notice that must be acknowledged before a user's first real
     query goes out (once-per-session is reasonable; your call on exact
     UX), and ensure every subsequent request sends the flag.
   - Handle all four GenerationOutcome branches for real. Before wiring
     each one, inspect the actual Phase 3 frontend code for its existing
     data contract rather than guessing:
     - needs_state -> the real Phase 3 state-capture flow
     - abstained -> whichever real Phase 3 state actually fits (check
       what exists rather than inventing a new one)
     - answer (StandardAnswer) -> the real AnswerCard
     - answer (EscalationAnswer) -> the real escalation screen, fed the
       real Delhi/Karnataka/Maharashtra resources from Phase 8

3. Retire the mock data layer from the default running app. Keep it
   around behind a dev-only flag if useful for offline component work,
   but the app as normally run must use real data end to end.

4. README: document how to actually run the whole thing — both the
   backend (Docker Compose) and frontend (Vite dev server) together,
   however many commands that actually takes.

EXIT CRITERIA — this is the actual finish line for the whole build
[ ] A real query typed into the real running frontend produces a real
    Gemini-generated answer with real citations, rendered in the real
    AnswerCard. Demonstrate this actually happening, not that the code
    compiles.
[ ] A real out-of-scope query (e.g. something criminal-defense-flavored)
    triggers the real escalation screen with real resource data
[ ] A real ambiguous-state query triggers the real state-capture flow,
    and completing it produces a real answer
[ ] A real poorly-retrievable query triggers the correct abstention UI
[ ] Consent is genuinely required — a fresh session cannot reach a real
    Gemini/Groq call without the consent notice being acknowledged first
[ ] CORS confirmed with a real request from the browser
[ ] Both services documented and confirmed to run together from a clean
    checkout, not just on this machine's already-configured state

HOW TO WORK
- This phase's entire point is proving Phases 1-8 actually compose. Run
  the real thing end to end — don't verify backend and frontend in
  isolation and assume the wiring works.
- Inspect real Phase 3 code for existing UI-state contracts rather than
  guessing, same discipline as every prior contract question in this
  project.
- If something from Phases 1-8 doesn't compose cleanly — a shape
  mismatch, a missing field, an assumption that turned out wrong — fix
  the actual mismatch and tell me what it was. Don't paper over it with
  a translation layer that hides a real bug between two phases that were
  each individually verified but never actually tested together.

WHEN DONE, GIVE ME
1. Summary of what was built
2. Exit-criteria checklist, done/not-done
3. A real example of each of the 4 end-to-end flows
4. Anything from Phases 1-8 that didn't compose cleanly and had to be
   fixed once actually connected
5. A plain, honest answer: as scoped, is Lexora's prototype actually
   done now?
```
