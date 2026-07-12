# Known Limitations & Action Items Backlog (reset 2026-07-11)

**Reset for the UI-first restart.** The previous version of this file tracked gaps in the discarded Phase 1/2 backend code (Docker verification, Contract Act ingestion gaps, etc.) — those are moot now that code is archived, not being built on. Starting fresh. Same format as before: log every phase's real gaps here rather than letting them live only in chat scrollback.

## Action items (things only the user can do — not code)

| # | Item | Why it matters | Status |
|---|---|---|---|
| A1 | Create a git remote (GitHub or otherwise), push, and confirm CI actually runs green | Phase 4's CI workflow exists but has never executed — no remote exists yet to push to | Open |
| A2 | Get free API keys for Gemini (Google AI Studio) and Groq, add to local `.env` | Phase 7 (generation) needs real LLM access — external account signup only the user can do | Done 2026-07-12 |
| A3 | Confirm whether either real API key was ever committed to git history, and rotate if so | `.env` was NOT in `.gitignore` when real keys were pasted in — folded into Phase 7's kickoff prompt as a mandatory first step | Done 2026-07-12 — clean, never committed, no rotation needed |
| A4 | Confirm CI actually goes green on the real remote | Phase 8's report shows a merge-conflict resolution against a GitHub-created README, implying a remote now exists — but this hasn't been explicitly confirmed as working (A1's original ask) | Open — likely close, needs final confirmation |

## Known limitations (engineering follow-ups, not user actions)

| # | Item | Severity | Status |
|---|---|---|---|
| L10 | Forum is only checked for non-emptiness, not verified against a real authoritative forum list — no such dataset exists at $0 budget | Low | Open, acceptable for prototype scope |
| L11 | Prompt-injection detector is a logged heuristic, not a blocking control (structural delimiting is the actual defense) — a deliberate design choice to avoid false-positive over-escalation | Low | Open, by design |
| L12 | Retention window and PII redaction are prototype-reasonable, not legally reviewed | Medium | Open — would need real legal review before any real deployment, not relevant to local prototype use |
| L13 | Escalation resources (SLSA contacts) only cover Delhi, Karnataka, Maharashtra — not all of India. The Phase 6 gold query set is Act-scoped, not state-scoped, so the original "cover the gold-set states" instruction didn't map cleanly | Medium | Open — real gap if a query lands in an uncovered state |

## Review cadence

Skim this file at the start of every new phase kickoff.
