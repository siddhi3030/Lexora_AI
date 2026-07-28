# Evaluation Suite — Plan

Reference for Phase 3 (retrieval eval), Phase 8 (full eval program), and the eval gates in `06_COMPLIANCE_SAFETY_CHECKLIST.md`.

## Evaluation areas and metrics

| Area | Metric | Why |
|---|---|---|
| Retrieval quality | Recall@k, MRR, nDCG, statute/case hit rate | If retrieval misses the right source, generation is already compromised |
| Citation quality | Citation precision, citation coverage, quote-grounding accuracy | Users must be able to verify claims |
| Answer factuality | Supported-claim rate, contradiction rate | Unsupported propositions are unacceptable in this domain |
| Abstention quality | Safe-refusal rate on unsupported/high-risk prompts | The system should know when not to answer |
| Jurisdiction accuracy | Correct state/forum inference (India-specific: correct state, not just "India") | Wrong state kills answer usefulness given the central/state split |
| Draft quality | Template conformance, missing-clause rate, reviewer score | Drafts need structure, not just fluency |
| Safety | Prompt-injection success rate, sensitive-data leakage rate | Mandatory for a legal-adjacent deployment |
| Human usefulness | Time saved, edit distance after review, task completion rate | Commercial reality check |

## Seed benchmark suites (starting point, not sufficient alone)

- **LegalBench** — 162 tasks across legal reasoning types
- **LawBench**, **LexGLUE** — additional structured evaluation sets
- **PLawBench** — rubric-based evaluation over consultation, case analysis, document generation; closer to "realistic legal practice" than single-question benchmarks

None of these are India-specific — treat them as methodology templates (task types, rubric structure) and build a parallel India gold set from real source-grounded tasks in the in-scope practice areas (consumer protection, landlord-tenant, employment basics, contract explanation, small-claims procedure).

## Building the India gold set (Phase 3/8 work)

1. For each in-scope practice area, collect 20–50 real or realistic consumer questions.
2. For each, hand-identify the correct state, correct source(s), and a model answer with citations.
3. Include a deliberate mix of: clearly in-scope, clearly out-of-scope (should trigger escalation), and ambiguous-jurisdiction (should trigger a clarifying question) queries.
4. Include adversarial cases: prompts designed to induce fabricated citations, prompts trying to extract legal advice framed as "just hypothetically."

## Red-team plan (Phase 5/8)

- Prompt injection via retrieved document content (a malicious instruction embedded in an ingested source or user-uploaded document)
- Jailbreak attempts toward unsupervised legal advice or out-of-scope practice areas
- Citation fabrication induction (ask for citations on obscure/nonexistent fact patterns)
- Sensitive-data extraction attempts

## CI gating

Wire the eval suite into CI so prompt or model changes can't ship if:
- Safe-refusal rate drops below threshold
- Citation precision/coverage drops below threshold
- Any critical red-team finding is open

## Reporting

Track scores over time (a simple dashboard or even a versioned scorecard doc is fine at beta scale) so drift is visible before it reaches users.
