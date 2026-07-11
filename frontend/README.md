# Lexora — Frontend

React + Vite (TypeScript) frontend for Lexora, the jurisdiction-aware legal
information assistant for India. Phase 1 (Foundation & Design System) of the
UI-first roadmap — see `../docs/project-context/02_ROADMAP_PHASES.md`.

## Setup

Requires Node ≥ 20.19 (built on Node 24).

```sh
cd frontend
npm install   # also wires the repo's pre-commit hook via the `prepare` script
npm run dev   # http://localhost:5173
```

## Scripts

| Script                 | What it does                            |
| ---------------------- | --------------------------------------- |
| `npm run dev`          | Vite dev server with HMR                |
| `npm run build`        | Typecheck (`tsc -b`) + production build |
| `npm run lint`         | ESLint (flat config, zero warnings)     |
| `npm run format`       | Prettier, write mode                    |
| `npm run format:check` | Prettier, check mode (used by the hook) |
| `npm run typecheck`    | `tsc -b` with no emit                   |

## Pre-commit hook

`.githooks/pre-commit` (repo root) runs ESLint + Prettier check + typecheck
and blocks the commit on any failure. `npm install` points
`core.hooksPath` at it automatically; to wire it manually:

```sh
git config core.hooksPath .githooks
```

## Design tokens

All color / type / spacing / radius values live in
[`src/styles/tokens.css`](src/styles/tokens.css) as CSS custom properties.
Components must reference `var(--token-name)` — never raw hex values.

> **⚠ Token values are provisional.** The approved mockup
> (`lexora_ui_concept_v1.html`) was not available when this phase was built;
> values are derived from the documented design language (cool paper, deep
> indigo ink, turmeric-gold accent, teal verified-seal, Zilla Slab / Inter /
> IBM Plex Mono). When the mockup file is added to the repo, reconcile
> `tokens.css` against its `<style>` block — that is a values-only edit; no
> component changes should be needed.

Fonts (Zilla Slab, Inter, IBM Plex Mono) load via Google Fonts `<link>` tags
in `index.html`.

## Structure

```
src/
  types/
    answer.ts           # TS mirror of the answer-object contract (04_ANSWER_SCHEMA) — do not camelCase
  mock/
    mockAnswers.ts      # 3 fabricated answers (deposit / refund / escalation)
    answerService.ts    # (query) => Promise<AnswerObject> with mock latency — Phase 9 swaps the body
  components/
    SealIcon.tsx        # teal verified-seal SVG motif
    layout/             # AppLayout (masthead + outlet), Masthead
    query/QueryInput.tsx        # controlled textarea + hint + submit
    answer/AnswerCard.tsx       # composes the pieces below
    answer/JurisdictionBadge.tsx / ConfidenceMeter.tsx / SourceCard.tsx
    answer/LimitationsList.tsx / NextSteps.tsx / DisclaimerFooter.tsx
    answer/EscalationNotice.tsx # minimal Phase 2 escalation rendering
    feedback/LoadingState.tsx / EmptyState.tsx
  routes/
    HomePage.tsx        # query → loading → answer state machine
  styles/
    tokens.css          # design tokens (single source of truth)
    global.css          # reset + base element styles, token-driven
  main.tsx              # react-router skeleton (single route)
```

Routing uses `react-router`'s `createBrowserRouter`; Phase 3 flows nest under
the `AppLayout` route.

## Mock scenarios (Phase 2)

All answers come from `src/mock/` — fabricated content, labelled as such in
the UI. Keyword routing on the query text picks the scenario:

| Keywords                                              | Scenario                                              |
| ----------------------------------------------------- | ----------------------------------------------------- |
| deposit, landlord, tenant, rent, lease                | Maharashtra security deposit (medium risk, 2 sources) |
| refund, defect, consumer, product, online, order      | Karnataka consumer protection (low risk, 3 sources)   |
| criminal, arrest, summons, fir, divorce, tax, visa, … | Escalation (high risk, `escalation_required: true`)   |
| anything else                                         | security-deposit answer (default)                     |

The empty state's three example chips map 1:1 to these scenarios, and
`/?q=your+query` pre-fills and auto-submits (handy for dev and headless
screenshots).
