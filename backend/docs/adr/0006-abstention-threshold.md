# ADR-006: Retrieval abstention threshold

**Status:** Resolved
**Date:** 2026-07-13

## Context

`05_TECH_ARCHITECTURE.md`'s hybrid retrieval design requires a hard
abstention threshold: if the top-reranked result doesn't clear a minimum
relevance bar, the system must signal "insufficient retrieval confidence"
rather than let Phase 7 generate an answer from weak evidence. This phase
needed a concrete numeric threshold against the real
`cross-encoder/ms-marco-MiniLM-L-6-v2` reranker's score distribution — not
a value copied from a blog post or the model card, since raw cross-encoder
logits aren't calibrated/comparable across models or domains.

## Decision

**Threshold: `-8.0`** (raw cross-encoder logit; below this, `hybrid_search`
returns `abstain=True`).

Set empirically from real query/passage pairs scored on this corpus (see
`retrieval/pipeline.py`'s `ABSTENTION_THRESHOLD` constant):

| Query/passage relationship | Real scores observed |
|---|---|
| Clearly relevant (in-corpus, on-topic) | -5.666 to +4.475 |
| Clearly irrelevant (topic genuinely absent from the corpus — e.g. landlord-tenant queries against Contract Act agency/surety text, since no landlord-tenant Act is ingested per Phase 5's known gap) | -11.247 to -11.221 (tight cluster) |

-8.0 sits with real margin on both sides of that gap: 2.3+ above the worst
observed relevant score, 3.2+ below the best observed irrelevant score. The
relevant-pair range is wide (a meta-query like "what does section 10 say"
scored -5.666 even against its own correct answer — the cross-encoder was
trained on natural search queries, not citation-lookup phrasing, so it
under-scores this query *shape* specifically) which is exactly why hybrid
retrieval's citation-exact-match lexical path matters: it recovers the
right chunk via RRF fusion even when the reranker itself is lukewarm on it.

## Consequences

- Abstention is a real, demonstrated behavior (see the Phase 6 report),
  not just logic that exists untested: a deliberately out-of-scope query
  against this corpus (e.g. asking about a topic no ingested Act covers)
  triggers `abstain=True` with `abstain_reason="insufficient_retrieval_confidence"`.
- This threshold is tuned to *this* corpus (572 chunks, 3 Acts) and *this*
  reranker model. It is not a universal constant — if Phase 5's corpus
  grows (e.g. landlord-tenant sources get ingested later) or the reranker
  model changes (ADR-005), this threshold should be re-derived from fresh
  score samples, not assumed to still be correct.
- A single global threshold is a simplification: it doesn't yet
  distinguish "genuinely out-of-scope topic" from "in-scope topic the
  retrieval pipeline just did a bad job on this particular phrasing of."
  Both currently abstain the same way. Revisit if Phase 7/8 needs to
  route these two cases differently (e.g. escalation vs. a clarifying
  question).

## Alternatives considered

- **A percentile/relative threshold** (e.g. abstain if the top score is
  more than N standard deviations below some running average) — rejected
  as unnecessary complexity for a 572-chunk corpus with a stable, cheap
  reranker; a fixed empirical threshold is simpler and the real score gap
  observed is wide enough not to need adaptive tuning yet.
- **Sigmoid-normalizing the raw logit into a [0,1] "confidence" before
  thresholding** — considered for a more interpretable number, but adds a
  transform with its own calibration assumptions without changing the
  actual decision boundary; deferred as unneeded polish.
