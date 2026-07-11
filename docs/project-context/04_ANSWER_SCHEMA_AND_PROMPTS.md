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

## Source kind enum (resolved 2026-07-11, was undefined during Phase 2)

Matches the source hierarchy tiers already established in `03_INDIA_SOURCE_MAP.md`:

```typescript
type SourceKind =
  | "statute"                // India Code central Act or state Act section — tier 1
  | "case_law"                // SC/HC judgment from an official portal — tier 1
  | "gazette_notification"    // state/central gazette amendment — tier 1
  | "agency_guidance"         // official ministry/agency FAQ or circular — tier 2
  | "secondary_commentary";   // Indian Kanoon or other secondary aggregator — tier 3, must be visibly labeled as secondary in the UI, never presented as equivalent to tiers 1-2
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
