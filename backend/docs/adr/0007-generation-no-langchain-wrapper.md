# ADR-007: Generation layer uses direct provider calls, not LangChain/LangGraph

**Status:** Resolved — refines ADR-002
**Date:** 2026-07-14

## Context

ADR-002 locked LangChain/LangGraph specifically for the agent/generation
layer, reasoning that "explicit graph-based tool-calling gives an
auditable, inspectable execution path... which the citation-validation
gate depends on." That ADR's own scope note said neither library's actual
usage was implemented yet, deferring the real build to this phase.

Phase 7's kickoff explicitly instructed: "prefer explicit structured-
output/tool-calling over a heavy LangChain agent wrapper on this path
specifically, because audit-reproducibility on the citation-validation
code matters more here than agent convenience." This is a direct,
explicit instruction from the phase that actually builds this code,
refining ADR-002's specific library pick while keeping its underlying
reasoning (auditability, explicit multi-step tool-calling, no black-box
agent loop) fully intact.

## Decision

`backend/generation/` is a plain Python module — no LangChain, no
LangGraph. The pipeline (`pipeline.py`) is an explicit, linear function
call chain: state check → scope classification → retrieval →
abstention check → LLM call (native structured output, see ADR-003) →
Pydantic validation → citation gate → bounded retry. Every step is a
plain function with a typed return value, directly testable and
directly traceable in logs — there is no agent framework between the
retrieved sources and the structured answer object.

## Consequences

- Every step in `generate()` is independently unit-testable without
  mocking a framework's execution graph (see `tests/test_scope.py`,
  `tests/test_citation_gate.py`, `tests/test_state.py`,
  `tests/test_escalation.py` — all real, fast, no network).
- One fewer heavy dependency in the tree; `pyproject.toml` never gained a
  `langchain`/`langgraph` entry.
- The citation-validation gate is a plain function call
  (`generation/citation_gate.py`) that pipeline.py calls directly and can
  branch on synchronously — not a node in someone else's graph execution
  model.
- If a future phase genuinely needs multi-step autonomous tool use (e.g.
  a drafting feature that has to call several tools in a
  data-dependent order), LangChain/LangGraph remains available and
  ADR-002's ingestion/retrieval half is untouched — this ADR only
  narrows the generation-layer half of that split.

## Alternatives considered

- **Build the originally-planned LangGraph state machine anyway** —
  rejected per the Phase 7 kickoff's explicit instruction; would have
  added framework overhead without a concrete benefit over direct calls,
  for a generation flow that is in practice linear (no branching agent
  behavior, no dynamic tool selection) once the rule-based scope
  classifier removes the model from the escalation decision entirely.
