# Lexora — Frontend

React + Vite (TypeScript) frontend for Lexora, the jurisdiction-aware legal
information assistant for India. Phases 1–3 built the UI against mock
data; Phase 9 wires it to the real backend — see
`../docs/project-context/02_ROADMAP_PHASES.md`. See the repo-root
`README.md` for running backend + frontend together.

## Setup

Requires Node ≥ 20.19 (built on Node 24). The real backend
(`../backend/`) must be running for the default (non-mock) app to answer
anything — see the repo-root README.

```sh
cd frontend
npm install   # also wires the repo's pre-commit hook via the `prepare` script
npm run dev   # http://localhost:5173
```

## Scripts

| Script                 | What it does                                                   |
| ---------------------- | -------------------------------------------------------------- |
| `npm run dev`          | Vite dev server with HMR                                       |
| `npm run build`        | Typecheck (`tsc -b`) + production build                        |
| `npm run lint`         | ESLint (flat config, zero warnings)                            |
| `npm run format`       | Prettier, write mode                                           |
| `npm run format:check` | Prettier, check mode (used by the hook)                        |
| `npm run typecheck`    | `tsc -b` with no emit                                          |
| `npm run verify:ui`    | Headless interaction suite, mock data (see Verification below) |

## Pre-commit hook

`.githooks/pre-commit` (repo root) runs ESLint + Prettier check + typecheck
and blocks the commit on any failure. `npm install` points
`core.hooksPath` at it automatically; to wire it manually:

```sh
git config core.hooksPath .githooks
```

## Design tokens

All color / radius / font-stack values live in
[`src/styles/tokens.css`](src/styles/tokens.css) as CSS custom properties.
Components must reference `var(--token-name)` — never raw hex values.

**Reconciled 2026-07-11 against the approved mockup** (`lexora_ui_concept_v1.html`,
repo root): the core twelve custom properties carry the mockup's own names and
exact values, verbatim from its `:root` block. Font sizes/spacing are set
per-component (matching the mockup, which only tokenizes colors + radius).

Fonts (Zilla Slab 400/600/700, Inter 400/500/600, IBM Plex Mono 400/500) load
via the same Google Fonts `<link>` the mockup uses, in `index.html`.

## Backend integration (Phase 9)

`src/api/answerService.ts` is the real data source — `submitQuery()` calls
the backend's `POST /api/query` (see `../backend/README.md`) and returns
its `GenerationOutcome`. Config is `VITE_API_BASE_URL` (defaults to
`http://localhost:8000` in code if unset — see `.env.example`).

**Consent**: the backend requires `consent_confirmed: true` before a
query can reach Gemini/Groq (DPDP Act, Phase 8). `routes/HomePage.tsx`
intercepts a user's first submit in a session, shows
`components/consent/ConsentNotice.tsx` (a real modal, no Escape/overlay
dismiss — must be explicitly acknowledged), and only then sends the
query with the flag set. A `sessionStorage` key
(`lexora_consent_ack`) means it's shown once per tab session, not once
ever.

**The four real outcomes** (`GenerationOutcome.kind` in `types/answer.ts`)
map onto Phase 3's existing UI states — no new visual components were
invented for Phase 9:

| Backend outcome               | UI                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| ----------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `answer` (`StandardAnswer`)   | `AnswerCard` — the real flat answer flow                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| `answer` (`EscalationAnswer`) | `AnswerCard` → `EscalationScreen`, fed the real Phase 8 escalation resources (NALSA + Delhi/Karnataka/Maharashtra SLSA where verified)                                                                                                                                                                                                                                                                                                                                                                 |
| `needs_state`                 | `StatePicker` — unchanged from Phase 3                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| `abstained`                   | `ErrorState` with `variant="abstained"` — same card, calm gold styling and honest "not confident enough to answer" copy instead of the red "connection failed" copy, since retrieving no confident source is a correct, deliberate outcome (06_COMPLIANCE_SAFETY_CHECKLIST.md's abstention gate), not a malfunction. No Phase 3 state existed for this; `ErrorState` was extended (not replaced) since its own original purpose — "nothing was retrieved, so there's no answer to show" — already fit. |

A genuine network/backend failure (fetch throws, 5xx) still shows
`ErrorState`'s original `variant="network"` (the default) — that ambiguity
(is it a real error or a legitimate abstention?) is exactly why the two
share a component but not copy.

## Structure

```
src/
  types/
    answer.ts           # TS mirror of the answer contract (04_ANSWER_SCHEMA, incl. the
                        # StandardAnswer | EscalationAnswer union + GenerationOutcome) —
                        # do not camelCase
  api/
    answerService.ts    # real backend client (Phase 9) — submitQuery(), the default data source
  data/
    indianStates.ts     # real states/UT list for StatePicker — not mock content
  mock/                 # Phase 2/3 fabricated data — dev-only, see "Mock data" below
    mockAnswers.ts      # 3 fabricated answers (deposit / refund / escalation)
    answerService.ts    # planQuery + fetchMockAnswer with mock latency
    indianStates.ts     # re-exports data/indianStates.ts + a mock detectState heuristic
  components/
    SealIcon.tsx        # verified-seal SVG motif (source-card variant per mockup)
    layout/             # AppLayout (680px page), Masthead (two-tone seal)
    query/QueryInput.tsx        # query card: label + textarea + hint + pill submit
    query/StatePicker.tsx       # jurisdiction-capture step for state-ambiguous queries
    consent/ConsentNotice.tsx   # DPDP consent modal — gates the first real query (Phase 9)
    answer/AnswerCard.tsx       # branches on the union: standard flow vs escalation screen
    answer/JurisdictionBadge.tsx / ConfidenceMeter.tsx (pill + meter) / SourceCard.tsx
    answer/LimitationsList.tsx / NextSteps.tsx / DisclaimerFooter.tsx
    answer/DraftLetterModal.tsx # template-driven letter preview (still non-functional — drafting is out of this build's scope)
    answer/EscalationScreen.tsx # DLSA/SLSA-referral screen for EscalationAnswer
    feedback/LoadingState.tsx / EmptyState.tsx / ErrorState.tsx (network + abstained variants)
  routes/
    HomePage.tsx        # idle → awaiting_state → loading → answered | abstained | error machine
  styles/
    tokens.css          # design tokens (single source of truth, mirrors the mockup)
    global.css          # reset + base element styles, token-driven
  main.tsx              # react-router skeleton (single route)
scripts/
  verify-ui.mjs         # headless interaction suite against mock data (puppeteer-core)
```

## Mock data (dev-only)

`VITE_USE_MOCK_DATA=true` (see `.env.example`) switches `HomePage.tsx`
back to the Phase 2/3 fabricated data in `src/mock/` — no backend needed,
no consent notice (it never calls a real LLM). Useful for offline
component work; **not** what runs by default. Keyword routing on the
query text picks the scenario:

| Keywords                                              | Result                                                                         |
| ----------------------------------------------------- | ------------------------------------------------------------------------------ |
| deposit, landlord, tenant, rent, lease                | Maharashtra security deposit (medium risk, 2 sources)                          |
| refund, defect, consumer, product, online, order      | Karnataka consumer protection (low risk, 4 sources incl. a labelled secondary) |
| criminal, arrest, summons, fir, divorce, tax, visa, … | Escalation screen (`EscalationAnswer`, DLSA referral)                          |
| fail, offline                                         | Simulated network failure → error state with retry                             |
| anything else                                         | security-deposit answer (default)                                              |

The deposit scenario is state-dependent: if the query names no recognizable
state/city, the state picker appears before the answer. The empty state's
example chips map to the scenarios, and `/?q=your+query` pre-fills and
auto-submits (handy for dev and headless screenshots) in both mock and
real mode.

## Verification

`npm run verify:ui` drives the running dev server headlessly against
**mock data** (Brave via puppeteer-core; override the binary with
`LEXORA_BROWSER`; run with `VITE_USE_MOCK_DATA=true npm run dev` first):
walks all five mock flow states, clicks source expansion and the letter
modal, checks escalation copy (must say "not legal advice", free legal aid
listed before counsel), tabs through the page asserting visible gold focus
outlines, and checks 375 px for horizontal overflow. Screenshots land in
`$TMPDIR/lexora-ui-verify` (override with `LEXORA_SHOT_DIR`).

Phase 9's real end-to-end flows (real backend, real Gemini answers, real
consent gate) were verified against the live stack directly rather than
through this script — see the Phase 9 report for the real examples.
