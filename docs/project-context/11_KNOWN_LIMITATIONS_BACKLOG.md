# Known Limitations & Action Items Backlog (reset 2026-07-11)

**Reset for the UI-first restart.** The previous version of this file tracked gaps in the discarded Phase 1/2 backend code (Docker verification, Contract Act ingestion gaps, etc.) — those are moot now that code is archived, not being built on. Starting fresh. Same format as before: log every phase's real gaps here rather than letting them live only in chat scrollback.

## Action items (things only the user can do — not code)

1. **Provide `lexora_ui_concept_v1.html` (blocking for final Phase 1 sign-off).** The approved mockup was not on disk, in Google Drive, or in published artifacts when Phase 1 ran (2026-07-11) — likely it lives in a claude.ai chat and was never downloaded. Save it into the repo (e.g. `docs/`), then reconcile `frontend/src/styles/tokens.css` values (and masthead details: exact tagline text, build-note text, rule style, seal shape) against its `<style>` block. Until then all token VALUES are provisional; the token system/structure is final. The "side-by-side masthead match" exit criterion is unverifiable without it.

## Known limitations (engineering follow-ups, not user actions)

1. **Design token values are provisional** (see action item 1) — derived from the documented palette description ("cool paper, deep indigo ink, turmeric gold, teal seal"), not extracted from the mockup. Swap-in is a values-only edit to `frontend/src/styles/tokens.css`; components reference tokens exclusively.
2. **Font loading assumed to be Google Fonts `<link>`** — the mockup's actual font-import mechanism is unknown (file missing); `index.html` uses the standard Google Fonts v2 `<link>`. Verify against the mockup when available. Runtime network dependency on fonts.googleapis.com (free, fits $0 budget; local fallback stacks defined in tokens.css).
3. **Masthead copy invented as placeholder** — tagline "Jurisdiction-aware legal information · India" and build note "Phase 1 · Foundation / Build v0.1" need confirmation against the mockup's actual copy.

## Review cadence

Skim this file at the start of every new phase kickoff.
