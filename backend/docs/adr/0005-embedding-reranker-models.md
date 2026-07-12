# ADR-005: Embedding and reranker model choice — BGE-small + MS MARCO MiniLM cross-encoder

**Status:** Resolved
**Date:** 2026-07-13

## Context

ADR-003 locked the *category* (local, open-source, CPU-friendly, no paid
embedding/rerank API) but deferred the specific model choice to Phase 6,
the retrieval layer, where it's actually used. This phase needed to embed
572 real chunks and rerank retrieval candidates on a local machine (Apple
Silicon MacBook Air, 16GB RAM, 10 CPU cores, no GPU) within the $0 budget.

The kickoff suggested two candidate pairs: `BAAI/bge-small-en-v1.5` or
`all-MiniLM-L6-v2` for embeddings, `cross-encoder/ms-marco-MiniLM-L-6-v2`
or `BAAI/bge-reranker-base` for reranking — with explicit permission to
swap if either underperformed on this machine.

## Decision

- **Embeddings:** `BAAI/bge-small-en-v1.5` (384 dimensions).
- **Reranker:** `cross-encoder/ms-marco-MiniLM-L-6-v2`.

Both loaded and benchmarked for real on this machine before being locked
in: embedding load ~6s (one-time, cached after first run), encoding
~4.5ms/text (572 chunks embeds in a few seconds); cross-encoder load
~15s, reranking ~9ms/pair (well under 200ms even for a 20-candidate
rerank set per query). Neither needed to be swapped out — no speed
problem materialized, so the kickoff's suggested primaries were kept
rather than falling back to the smaller `all-MiniLM-L6-v2`.

One real gotcha found during benchmarking, not a model-choice issue but
worth recording: the first load attempt was killed (SIGKILL) using
`sentence-transformers`' default `hf_xet` fast-download backend for
Hugging Face Hub. Setting `HF_HUB_DISABLE_XET=1` fixed it immediately —
this is now set wherever `retrieval/` loads a model.

BGE models are asymmetric: they expect a query-side instruction prefix
(`"Represent this sentence for searching relevant passages: "`) that
document/passage text should *not* get. `retrieval/embeddings.py` applies
this only when encoding queries, not when encoding chunks.

## Consequences

- 384-dimension embedding vectors (not the Phase 5 placeholder of 768) —
  `ingestion/db_models.py`'s `EMBEDDING_DIM` and the real `chunks.embedding`
  column were both updated; safe because the column was 100% NULL going
  into this phase (verified before altering).
- Both models are small enough (embedding model ~130MB, cross-encoder
  ~90MB) that first-run download is fast and re-runs use the local
  Hugging Face cache — no repeated download cost.
- Query-side BGE instruction prefix is a real correctness detail: skipping
  it doesn't crash anything, it just quietly degrades retrieval quality,
  so it's centralized in one function (`embed_query`) rather than left as
  a convention callers have to remember.

## Alternatives considered

- **`all-MiniLM-L6-v2`** (the kickoff's fallback suggestion) — not needed;
  BGE-small hit acceptable speed on the first try. Would revisit only if a
  future, much larger corpus made embedding throughput a bottleneck.
- **`BAAI/bge-reranker-base`** — a larger, likely more accurate
  cross-encoder, but heavier; deferred in favor of the smaller MS MARCO
  MiniLM reranker given this phase's corpus size (572 chunks, single-digit
  candidate-set reranking per query) doesn't need the extra capacity to
  hit good eval numbers. Worth revisiting if a future eval pass shows
  reranking quality, not retrieval recall, is the bottleneck.
- **A hosted/paid embedding or rerank API** — excluded outright by ADR-003;
  not evaluated.
