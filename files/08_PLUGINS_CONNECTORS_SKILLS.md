# Plugins, Connectors & Skills — Full Reference

Companion to `02_ROADMAP_PHASES.md`, which maps a subset of these to each phase. This file is the complete list with what each one is for.

## A. Plugins (Claude Code / Cowork skill-plugins, usable directly in this chat too)

| Plugin | Use for | Primary phase(s) |
|---|---|---|
| `engineering:architecture` | Writing ADRs for stack/retrieval-store/hosting decisions | 1 |
| `engineering:system-design` | API design, data modeling, service boundaries | 1, 2, 6 |
| `engineering:testing-strategy` | Designing the retrieval and generation eval harnesses | 3, 8 |
| `engineering:code-review` | Reviewing citation-validation and safety-gate code specifically | 4, 5 |
| `engineering:debug` | Structured debugging when something breaks post-integration | any |
| `engineering:incident-response` | Building the escalation/incident playbook; running postmortems | 5, 9 |
| `engineering:deploy-checklist` | Pre-deployment verification, rollback triggers | 9 |
| `engineering:tech-debt` | Periodic audits once the codebase has grown past MVP | 9, 10 |
| `engineering:documentation` | READMEs, runbooks, API docs | 1, 6, 9 |
| `product-management:write-spec` | Turning each phase's deliverables into a formal spec/PRD before building | 1, 6 |
| `product-management:roadmap-update` | Reprioritizing `02_ROADMAP_PHASES.md` as reality diverges from plan | any |
| `product-management:sprint-planning` | If working in sprints rather than pure phase-gates | any |
| `product-management:metrics-review` | Beta metrics review once live | 10 |
| `product-management:stakeholder-update` | If reporting to investors/co-founders/advisors | 10 |
| `product-management:competitive-brief` | Refreshing the competitor landscape (CoCounsel, Lexis+, Vincent, Harvey, Spellbook) as they evolve | 10 (periodic) |
| `design:ux-copy` | Disclaimer, limitation, and escalation wording — high-stakes copy in this product | 4, 7 |
| `design:accessibility-review` | WCAG audit on the consumer web flow | 7 |
| `design:design-critique` | Structured feedback on UI mockups | 7 |
| `design:user-research` | Planning interviews/usability tests with real Indian consumer users before/during beta | 7, 10 |
| `design:research-synthesis` | Synthesizing beta user feedback into themes | 10 |
| `skill-creator` | If you want to turn this project's own conventions (e.g., "how Lexora writes ADRs") into a reusable custom skill | optional, any time |

Not currently needed but worth knowing about: `design:design-system`, `design:design-handoff` (once there's an actual design system to audit/hand off — likely post-beta).

## B. Built-in Claude skills

| Skill | Use for | Primary phase(s) |
|---|---|---|
| `docx` | Turning phase deliverables into a polished Word doc for legal-lead/investor review (e.g., the compliance checklist as a formal memo) | 5, 10 |
| `pdf` / `pdf-reading` | If ingesting scanned court orders or PDF-only state gazette notifications during Phase 2 | 2 |
| `pptx` | Investor/stakeholder pitch decks summarizing progress | 10 |
| `xlsx` | Cost-tracking (the $11.5k–$78k/month range from the report), eval score tracking, source-map spreadsheets | 2, 8, 10 |
| `frontend-design` | Mandatory read before any consumer UI work — design tokens, styling constraints | 7 |
| `file-reading` | Reading any uploaded reference files not already in context | any |
| `data-analysis` (if present in your environment) | Cleaning scraped/tabular metadata from eCourts-derived sources | 2 |

## C. Connectors

Already connected and available in this chat/Project (no setup needed, just ask):

| Connector | Suggested use | Primary phase(s) |
|---|---|---|
| **Notion** | Living project brief, roadmap tracker, source-map database — a much better continuity mechanism than static files for anything that changes often. Recommend migrating `02_ROADMAP_PHASES.md`'s phase-tracker into a real Notion database once Phase 1 starts, so "continue" can pull live state instead of a static file. | all, esp. continuity tracking |
| **Google Drive** | Staging raw ingested source documents before pipeline processing; storing large eval datasets | 2, 8 |
| **Slack** | Deploy/incident notifications once there's a team; beta feedback triage | 6, 9, 10 |
| **Linear** | Issue tracking per phase deliverable — turn each phase's deliverable list into epics/issues | 1, 6, 9 |
| **Atlassian Rovo (Jira/Confluence)** | Alternative to Linear/Notion if the team already standardizes on Atlassian | any (pick one PM tool, don't run three in parallel) |

Available but not connected, needs opt-in (ask me and I'll pull up the connector picker):

| Connector | Suggested use |
|---|---|
| **alphaXiv** | Fast search over arXiv preprints — useful when designing Phase 8 evals against the LegalBench/RAG-evaluation literature, or tracking new RAG/legal-AI papers as they publish |

Not available as a first-party connector: **GitHub**. For source control, use Claude Code's native git integration (it works with your local/remote git setup directly) rather than an MCP connector — there isn't one in the registry as of this setup.

## D. Recommended Claude apps by phase

- **Phases 1–6, 8, 9:** Claude Code (desktop, terminal, or IDE extension) — this is genuinely hands-on implementation work.
- **Phase 7:** Claude Design for prototypes/mockups, then Claude Code for the real build.
- **Phase 10 and ongoing:** Cowork — the operational, multi-tool, multi-step nature of running beta (metrics, stakeholder updates, research synthesis, source-freshness monitoring) fits Cowork's model better than a single chat thread.
