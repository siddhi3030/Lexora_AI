"""
Local embedding + reranker model loading. See
backend/docs/adr/0005-embedding-reranker-models.md for why these two
specific models were chosen and benchmarked on this machine.

HF_HUB_DISABLE_XET=1 is set before the sentence_transformers import: the
default hf_xet fast-download backend caused a hard SIGKILL on first model
load during Phase 6 benchmarking on this machine. Disabling it fixed the
problem immediately with no other change — worth keeping set everywhere
this module loads a model, not just in the one script that hit it.
"""

from __future__ import annotations

import os

os.environ.setdefault("HF_HUB_DISABLE_XET", "1")

from functools import lru_cache  # noqa: E402

from sentence_transformers import CrossEncoder, SentenceTransformer  # noqa: E402

EMBEDDING_MODEL_NAME = "BAAI/bge-small-en-v1.5"
RERANKER_MODEL_NAME = "cross-encoder/ms-marco-MiniLM-L-6-v2"

# BGE models are asymmetric: queries need this instruction prefix, passages
# (chunk text) don't. Skipping it doesn't error, it just quietly degrades
# retrieval quality — so it's centralized here rather than left as a
# convention every caller has to remember.
_BGE_QUERY_PREFIX = "Represent this sentence for searching relevant passages: "


@lru_cache
def get_embedding_model() -> SentenceTransformer:
    return SentenceTransformer(EMBEDDING_MODEL_NAME)  # type: ignore[no-any-return]


@lru_cache
def get_reranker() -> CrossEncoder:
    return CrossEncoder(RERANKER_MODEL_NAME)  # type: ignore[no-any-return]


def embed_passages(texts: list[str]) -> list[list[float]]:
    """Encodes chunk/document text — no query instruction prefix."""
    model = get_embedding_model()
    vectors = model.encode(texts, batch_size=32, show_progress_bar=False, normalize_embeddings=True)
    return [v.tolist() for v in vectors]


def embed_query(text: str) -> list[float]:
    """Encodes a user query — with the BGE query instruction prefix."""
    model = get_embedding_model()
    vector = model.encode(
        _BGE_QUERY_PREFIX + text, show_progress_bar=False, normalize_embeddings=True
    )
    return vector.tolist()


def rerank(query: str, candidates: list[str]) -> list[float]:
    """Returns a raw cross-encoder relevance score per candidate, same order as input."""
    if not candidates:
        return []
    ce = get_reranker()
    pairs = [(query, c) for c in candidates]
    scores = ce.predict(pairs, show_progress_bar=False)  # type: ignore[arg-type]
    return [float(s) for s in scores]
