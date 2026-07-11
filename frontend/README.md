# Lexora — Frontend

React + Vite (TypeScript) frontend for Lexora, the jurisdiction-aware legal
information assistant for India. Phases 1–3 of the UI-first roadmap — see
`../docs/project-context/02_ROADMAP_PHASES.md`.

## Setup

Requires Node ≥ 20.19 (built on Node 24).

```sh
cd frontend
npm install   # also wires the repo's pre-commit hook via the `prepare` script
npm run dev   # http://localhost:5173
```

## Scripts

| Script                 | What it does                                        |
| ---------------------- | --------------------------------------------------- |
| `npm run dev`          | Vite dev server with HMR                            |
| `npm run build`        | Typecheck (`tsc -b`) + production build             |
| `npm run lint`         | ESLint (flat config, zero warnings)                 |
| `npm run format`       | Prettier, write mode                                |
| `npm run format:check` | Prettier, check mode (used by the hook)             |
| `npm run typecheck`    | `tsc -b` with no emit                               |
| `npm run verify:ui`    | Headless interaction suite (see Verification below) |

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

## Structure

```
src/
  types/
    answer.ts           # TS mirror of the answer contract (04_ANSWER_SCHEMA, incl.
                        # the StandardAnswer | EscalationAnswer union) — do not camelCase
  mock/
    mockAnswers.ts      # 3 fabricated answers (deposit / refund / escalation)
    answerService.ts    # planQuery + fetchMockAnswer with mock latency — Phase 9 swaps the body
    indianStates.ts     # states/UT list + mock state detection for jurisdiction capture
  components/
    SealIcon.tsx        # verified-seal SVG motif (source-card variant per mockup)
    layout/             # AppLayout (680px page), Masthead (two-tone seal)
    query/QueryInput.tsx        # query card: label + textarea + hint + pill submit
    query/StatePicker.tsx       # jurisdiction-capture step for state-ambiguous queries
    answer/AnswerCard.tsx       # branches on the union: standard flow vs escalation screen
    answer/JurisdictionBadge.tsx / ConfidenceMeter.tsx (pill + meter) / SourceCard.tsx
    answer/LimitationsList.tsx / NextSteps.tsx / DisclaimerFooter.tsx
    answer/DraftLetterModal.tsx # template-driven letter preview (non-functional until Phase 9)
    answer/EscalationScreen.tsx # DLSA-referral screen for EscalationAnswer
    feedback/LoadingState.tsx / EmptyState.tsx / ErrorState.tsx
  routes/
    HomePage.tsx        # idle → awaiting_state → loading → answered | error machine
  styles/
    tokens.css          # design tokens (single source of truth, mirrors the mockup)
    global.css          # reset + base element styles, token-driven
  main.tsx              # react-router skeleton (single route)
scripts/
  verify-ui.mjs         # headless interaction suite (puppeteer-core)
```

## Mock scenarios & dev triggers

All answers come from `src/mock/` — fabricated content, labelled as such in
the UI. Keyword routing on the query text picks the scenario:

| Keywords                                              | Result                                                                         |
| ----------------------------------------------------- | ------------------------------------------------------------------------------ |
| deposit, landlord, tenant, rent, lease                | Maharashtra security deposit (medium risk, 2 sources)                          |
| refund, defect, consumer, product, online, order      | Karnataka consumer protection (low risk, 4 sources incl. a labelled secondary) |
| criminal, arrest, summons, fir, divorce, tax, visa, … | Escalation screen (`EscalationAnswer`, DLSA referral)                          |
| fail, offline                                         | Simulated network failure → error state with retry                             |
| anything else                                         | security-deposit answer (default)                                              |

The deposit scenario is state-dependent: if the query names no recognizable
state/city, the state picker appears before the answer (mock stand-in for
real jurisdiction detection). The empty state's example chips map to the
scenarios, and `/?q=your+query` pre-fills and auto-submits (handy for dev
and headless screenshots).

## Verification

`npm run verify:ui` drives the running dev server headlessly (Brave via
puppeteer-core; override the binary with `LEXORA_BROWSER`): walks all five
flow states, clicks source expansion and the letter modal, checks escalation
copy (must say "not legal advice", free legal aid listed before counsel),
tabs through the page asserting visible gold focus outlines, and checks
375 px for horizontal overflow. Screenshots land in `$TMPDIR/lexora-ui-verify`
(override with `LEXORA_SHOT_DIR`).
