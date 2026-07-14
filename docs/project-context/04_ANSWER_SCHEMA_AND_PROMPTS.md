# Answer Schema & Prompt Library — India-adapted

Used in Phase 4 (Generation Layer) and referenced by Phase 6 (API) and Phase 7 (Frontend).

## Answer object schema (JSON)

Adapted from the source report's example, with India fields added (`state`, BCI-aware disclaimer tiering).

```json
{
  "answer_id": "ans_01JLEGALXYZ",
  "jurisdiction": {
    "country": "IN",
    "state": "Maharashtra",
    "forum": "Consumer Disputes Redressal Commission / relevant Rent Court",
    "confidence": "high"
  },
  "answer_type": "legal_information",
  "issue_tags": ["landlord_tenant", "security_deposit"],
  "summary": "Under the applicable state Rent Control framework, a landlord generally must return the deposit or provide an itemized statement within the period specified by state law or the lease.",
  "sources": [
    {
      "source_id": "src_1",
      "kind": "statute",
      "title": "[State] Rent Control Act, relevant section",
      "publisher": "Official state source (India Code / state gazette)",
      "url": "internal://source/123",
      "quoted_passage": "..."
    }
  ],
  "limitations": [
    "Rules vary by state — this answer assumes Maharashtra; confirm your state applies",
    "This is general legal information, not legal advice"
  ],
  "next_steps": [
    "Download demand letter draft",
    "Check with your state's Rent Control authority or nearest Legal Services Authority"
  ],
  "risk_level": "medium",
  "escalation_required": false
}
```

### Field notes specific to India

- `jurisdiction.state` is **required**, not optional — India's central/state split means "India" alone is not sufficient to answer most consumer questions in scope (landlord-tenant and employment basics are heavily state-dependent).
- `next_steps` should default to pointing at **free/low-cost official channels** where they exist — e.g., District Legal Services Authority (DLSA) / State Legal Services Authority (SLSA) under the Legal Services Authorities Act — before commercial referral, consistent with the consumer-affordability differentiator in `01_PROJECT_BRIEF.md`.
- `escalation_required` must be `true` whenever `issue_tags` intersects out-of-scope areas (family, immigration, tax, bankruptcy, criminal defense) — this should be enforced in code, not left to the model's judgment alone.

## Source kind enum (resolved 2026-07-11, was undefined during Phase 2; extended 2026-07-14 for Feature #5)

Matches the source hierarchy tiers already established in `03_INDIA_SOURCE_MAP.md`:

```typescript
type SourceKind =
  | "statute"                // India Code central Act or state Act section — tier 1
  | "case_law"                // SC/HC judgment from an official portal — tier 1
  | "gazette_notification"    // state/central gazette amendment — tier 1
  | "agency_guidance"         // official ministry/agency FAQ or circular — tier 2
  | "secondary_commentary"    // Indian Kanoon or other secondary aggregator — tier 3, must be visibly labeled as secondary in the UI, never presented as equivalent to tiers 1-2
  | "user_document";          // Feature #5: the logged-in user's own uploaded document — tier 0, deliberately outside the official-source hierarchy above. Not verified, not official law. Frontend gives it a plain document icon (not any seal variant) and "Your document — not verified law" copy; `generate()` adds a `limitations` entry whenever any cited source is `user_document`. Only ever appears when the requesting user opted in via the visible "include my documents" toggle and that user's own document-upload consent (accounts.consent) is on file.
```

## Escalation object (resolved 2026-07-11, was undefined during Phase 2)

`escalation_required` is a discriminant, not just a boolean flag on an otherwise-normal answer. When true, the object does **not** carry `summary`/`sources`/`next_steps` in their standard form — per the disclaimer tiering below, no substantive answer content is generated at all. This is a real shape difference, not the same object with some fields empty:

```typescript
interface BaseAnswer {
  answer_id: string;
  jurisdiction: {
    country: string;
    state: string | null;       // null if not yet confirmed
    forum: string | null;
    confidence: "high" | "medium" | "low";
  };
  issue_tags: string[];
}

interface StandardAnswer extends BaseAnswer {
  escalation_required: false;
  answer_type: "legal_information";
  summary: string;
  sources: Source[];
  limitations: string[];
  next_steps: string[];
  risk_level: "low" | "medium";
}

interface EscalationAnswer extends BaseAnswer {
  escalation_required: true;
  risk_level: "high";
  escalation: {
    reason: "out_of_scope_practice_area" | "imminent_deadline_or_harm" | "criminal_exposure" | "insufficient_information";
    message: string;            // consumer-facing explanation, written in the escalation UI's voice, not a raw error
    resources: EscalationResource[];
  };
}

interface EscalationResource {
  name: string;                 // e.g. "District Legal Services Authority — Mumbai"
  type: "legal_aid" | "licensed_counsel_referral" | "emergency";
  contact?: string;
  note?: string;
}

type LexoraAnswer = StandardAnswer | EscalationAnswer;
```

**What's decided vs. still open:** this shape is locked — Phase 3's escalation UI should build against it directly. What's still genuinely Phase 7/8 work: the actual classifier logic that decides `reason`, writes `message`, and picks which `resources` apply to a given query/state.

## GenerationOutcome wrapper (resolved 2026-07-14, backend-internal — not a schema change)

Phase 3's frontend already builds a state-capture flow (`StatePicker`), but it was never part of `LexoraAnswer` — `QueryPlan` (`{kind: 'ready'} | {kind: 'needs_state'} | {kind: 'will_fail'}`) is a pre-generation, client-side gate resolved *before* any answer is requested at all. Inspecting the actual Phase 3 code (not just this doc) confirmed that architecture, and the `StandardAnswer | EscalationAnswer` union stays exactly as locked above — **no third answer shape was added.**

Phase 7's real backend mirrors that same pre-generation-gate architecture instead of inventing a new answer variant. `GenerationOutcome` is the Python-side (Pydantic) wrapper `generation/pipeline.py` returns; Phase 9's API layer unwraps it, and the `"answer"` branch's payload is exactly a `LexoraAnswer` — the frontend contract doesn't change:

```typescript
type GenerationOutcome =
  | { kind: "needs_state" }
  | { kind: "abstained"; abstain_reason: "insufficient_retrieval_confidence" | "no_candidates_retrieved" | "citation_verification_failed" }
  | { kind: "answer"; answer: LexoraAnswer };  // LexoraAnswer = StandardAnswer | EscalationAnswer, unchanged
```

`abstain_reason`'s first two values are Phase 6's own (`retrieval/pipeline.py`'s `SearchResponse.abstain_reason`), reused verbatim. **`citation_verification_failed` was added during Phase 7 implementation, not present when this addendum was first written** — flagged here rather than silently expanding the type: it covers the case where the citation validation gate (`generation/citation_gate.py`) rejects every regeneration attempt (a real quote-vs-source mismatch, not a retrieval-confidence problem), and the pipeline abstains rather than ship an unverified quote. `needs_state` carries no extra payload — same as the frontend mock's `{kind: 'needs_state'}`, since the caller already has the original query and just needs to re-run it once a state is picked.

**Ordering, so the two short-circuits don't fight each other:** state-ambiguity check runs first (mirrors the frontend checking state before ever fetching an answer), then retrieval, then the abstention check on retrieval's results, then — only if both gates pass — generation. `escalation_required` is never decided by this wrapper or by the model; it's forced by code from a rule-based `issue_tags` scope classifier per `06_COMPLIANCE_SAFETY_CHECKLIST.md`, independent of `GenerationOutcome`'s own three branches (an out-of-scope query still produces `{kind: "answer", answer: <EscalationAnswer>}`, not a fourth `GenerationOutcome` kind).



```
System:
You are a jurisdiction-aware legal information assistant for India.
Use only the provided sources. State the applicable state explicitly; if the
user has not confirmed their state, ask before giving a substantive answer.
If sources conflict, say so explicitly.
If the answer depends on local procedure, court/forum, or missing facts, ask
targeted questions instead of guessing.
Never present legal information as certain when sources are incomplete or
state-specific rules are unconfirmed.
Never generate a citation you cannot trace to a retrieved source in this
context — fabricated citations are an active, publicly flagged risk in
Indian courts as of 2026 and are treated as a hard failure, not a style issue.
```

## Developer/output-contract prompt

```
Developer:
Return JSON conforming to the Lexora answer schema:
- jurisdiction (country, state, forum, confidence)
- answer_type
- issue_tags[]
- summary
- sources[] (each with kind, title, publisher, url, quoted_passage)
- limitations[]
- next_steps[]
- risk_level
- escalation_required
```

## Example drafting prompt (template-driven, not freeform)

```
User:
Draft a tenant security-deposit demand letter for [state], India using these
facts: [structured facts]. Use the [state] Rent Control Act template on file.
Fill only the provided variables. Do not add legal claims beyond what the
template and cited sources support.
```

## Example risk-classifier label (for the internal risk-scoring subtask)

```json
{
  "task": "answer_risk_classifier",
  "input": {
    "query": "Can I ignore this eviction notice?",
    "jurisdiction": "IN-MH"
  },
  "label": {
    "risk_level": "high",
    "needs_human_review": true,
    "reason": "imminent housing consequence and deadline-sensitive"
  }
}
```

## Chunk/document annotation schema (Phase 2 output feeding Phase 3/4)

```json
{
  "doc_id": "doc_123",
  "jurisdiction": "IN-MH",
  "source_type": "statute",
  "citation": "Maharashtra Rent Control Act, [section]",
  "effective_date": "2026-01-01",
  "supersedes": null,
  "practice_areas": ["landlord_tenant"],
  "risk_tags": ["consumer_harm_if_wrong"],
  "chunk_labels": [
    {
      "chunk_id": "chunk_1",
      "section_path": "Chapter > Part > Section",
      "contains_rule_text": true,
      "contains_deadline": true,
      "contains_exceptions": true
    }
  ]
}
```

## Disclaimer tiering (calibrate to risk_level)

- **Low-risk general information:** "This is general legal information, not legal advice."
- **Medium-risk (deadline/procedure involved):** add "Procedures and deadlines vary by state and forum; verify with the cited state/court materials before acting."
- **High-risk (escalation_required = true):** don't generate substantive answer content at all — return the escalation object pointing to DLSA/SLSA or "seek licensed counsel," per the escalation engine built in Phase 5.
