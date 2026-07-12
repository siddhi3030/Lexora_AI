"""
The reduced schema the LLM actually fills — deliberately smaller than
StandardAnswer. Fields the model has no business inventing are supplied by
code instead:

- answer_id, jurisdiction.country/state/confidence, issue_tags,
  escalation_required, answer_type: code-supplied (see pipeline.py) —
  these are either fixed, already resolved by an earlier pipeline step, or
  explicitly required to be rule-based per the kickoff (issue_tags).
- sources[].kind/title/publisher/url: pulled directly from the real
  retrieved chunk/document metadata (ingestion/db_models.py), never
  model-generated — eliminates a whole class of citation hallucination
  before the validation gate even runs.

The model only writes prose (forum, summary, limitations, next_steps) and
picks a `quoted_passage` per source it actually used — which the citation
gate then verifies is a real substring of that source's retrieved chunk
text before the answer is allowed to ship.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel


class ModelQuote(BaseModel):
    source_id: str
    """Must match one of the source_ids provided in the prompt's retrieved-context block."""
    quoted_passage: str
    """The exact supporting text, verbatim from that source's retrieved chunk — not paraphrased."""


class ModelGeneratedContent(BaseModel):
    forum: str
    summary: str
    quotes: list[ModelQuote]
    limitations: list[str]
    next_steps: list[str]
    risk_level: Literal["low", "medium"]
