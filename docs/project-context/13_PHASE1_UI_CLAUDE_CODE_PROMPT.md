# Phase 1 Kickoff Prompt — Frontend Foundation (Claude Code / VS Code)

Use this in VS Code once the Claude Code extension is set up (see `12_VSCODE_LOCAL_SETUP.md`). Open an empty folder as your workspace root, attach/have on disk: `CLAUDE.md`, `05_TECH_ARCHITECTURE.md`, `04_ANSWER_SCHEMA_AND_PROMPTS.md`, and `lexora_ui_concept_v1.html` (the approved mockup — the single most important input for this phase, since it's the actual visual spec, not a description of one).

---

```
I'm starting Lexora's frontend from scratch. This is Phase 1: Frontend
Foundation & Design System, from docs/project-context/02_ROADMAP_PHASES.md
(the v2, UI-first roadmap — ignore any old backend-first phase numbering
if you see it referenced anywhere).

CONTEXT
- CLAUDE.md has the project non-negotiables and current state.
- lexora_ui_concept_v1.html is an approved static mockup — open it in a
  browser and treat it as the visual spec. Don't reinterpret the design;
  translate it faithfully into real components. If you think something
  in it should change, tell me and ask, don't just change it.
- 04_ANSWER_SCHEMA_AND_PROMPTS.md has the answer object JSON schema —
  this is the exact shape Phase 2's mock data (next phase, not this one)
  will need to conform to, so keep it in mind for how you structure types,
  but don't build the answer-rendering components yet — that's Phase 2.

SCOPE FOR THIS PHASE
Foundation only: tooling, design tokens, base layout. NOT the actual
query/answer UI — that's Phase 2. Don't get ahead of the phase.

DELIVERABLES

1. Scaffold
   - `npm create vite@latest` with the React + TypeScript template
   - ESLint + Prettier configured and passing
   - A pre-commit hook running lint (match the style of rigor from the
     backend phases, even though this is a different stack)
   - README with setup instructions

2. Design tokens
   - Pull every color, font, radius, and spacing value out of
     lexora_ui_concept_v1.html's <style> block and turn them into a real
     token system — CSS custom properties or a Tailwind config, your call,
     but pick one and be consistent. Don't hardcode hex values in
     components.
   - Import the three fonts (Zilla Slab, Inter, IBM Plex Mono) the same
     way the mockup does.

3. Base layout
   - A layout component matching the mockup's masthead structure
     (wordmark + seal icon + tagline, right-aligned build note)
   - Routing skeleton — a single route is fine for now, just set up
     react-router (or your recommendation) so Phase 3's multiple flows
     have somewhere to go later

EXIT CRITERIA
[ ] `npm run dev` runs with zero errors or warnings
[ ] The rendered page uses the real token system, not inline styles or
    hardcoded values copied from the mockup
[ ] Side-by-side, the rendered masthead matches lexora_ui_concept_v1.html
[ ] Lint passes clean
[ ] Pre-commit hook actually runs on a real commit — verify it, don't
    just add the config and assume

HOW TO WORK
- Actually run everything — `npm run dev`, look at the real rendered
  output, don't just write component code and assume it matches the
  mockup.
- If the mockup's CSS does something that doesn't translate cleanly to
  a component system (e.g. relies on cascade in a way that fights
  component isolation), flag it and propose the fix rather than silently
  changing the visual result.
- Stop at the foundation. Don't start building QueryInput or AnswerCard
  components even if it's tempting — that's Phase 2, and keeping phases
  clean is a project convention here.

WHEN DONE, GIVE ME
1. Summary of what was built
2. Exit-criteria checklist, done/not-done, with anything unverified
   flagged as such rather than assumed
3. Any deviations from the mockup and why
4. A one-line status update for the phase tracker
```
