"""
GET/POST /api/documents, DELETE /api/documents/{id}, GET /api/documents/{id},
POST /api/documents/{id}/summarize, POST /api/documents/summarize (Feature #7,
multi-document), POST /api/documents/compare (Feature #6) — Feature #5's
document-storage surface, plus Features #3/#6/#7 (plain-language
summarization, comparison) added on top of it. Every handler depends on
`get_current_user` (hard-requires a valid session, also sets the RLS
session variable) and calls only accounts.repository's mandatory-user_id
functions — never queries user_documents/user_document_chunks directly.

Upload does the full ingest-equivalent pipeline for a personal document:
extract text -> chunk -> embed -> encrypt the original bytes -> store all
of it, so a document is immediately searchable by
retrieval.personal.personal_document_search the next time its owner asks
a question with `include_personal_documents=True`.

_get_document_or_404 / _extract_document_text_or_422 are the one shared
decrypt+extract+ownership path summarize/summarize-batch/compare all
route through. Feature #7 (batch summarize) reuses Feature #3's
generation.summarize.summarize_document() directly, once per document.
Feature #6 (compare) does NOT — it was rewritten 2026-07-28 to diff the
two documents' own extracted text deterministically
(generation.clause_diff), after a debug session found that diffing two
independently-generated DocumentSummary objects fabricated differences
on unchanged clauses due to summarize_document()'s own non-determinism.
See generation/compare.py's module docstring for the full root cause.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Form, HTTPException, Response, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from accounts import repository as accounts_repository
from accounts.chunker import (
    ALLOWED_CONTENT_TYPES,
    UnsupportedDocumentTypeError,
    chunk_text,
    extract_text,
)
from accounts.consent import (
    CURRENT_CONSENT_COPY,
    CURRENT_DOCUMENT_CONSENT_VERSION,
    DocumentConsentRequiredError,
    is_document_consent_current,
    require_document_consent,
)
from accounts.db_models import User, UserDocument
from accounts.security import decrypt_document, encrypt_document
from app.deps import get_current_user, get_db
from app.errors import generate_or_503
from generation.compare import DocumentComparison, compare_documents
from generation.summarize import DocumentSummary, summarize_document
from retrieval.embeddings import embed_passages

router = APIRouter(prefix="/api/documents", tags=["documents"])

MAX_UPLOAD_BYTES = 10 * 1024 * 1024
"""10MB — a prototype-reasonable cap, not a hard product decision."""

MAX_SUMMARIZE_BATCH = 5
"""
Feature #7's practical limit on N. Chosen for two concrete reasons, not
arbitrarily: (1) each document is summarized with its own full-document
LLM call (not one giant combined prompt), so N documents means N
sequential calls — Gemini/Groq's free tiers ($0 budget, ADR-003) rate-limit
per-minute requests, and 5 sequential calls comfortably stays under that
in practice; (2) beyond ~5 documents a single "summarize together" result
stops being something a user can actually act on in one sitting anyway.
"""


class DocumentResponse(BaseModel):
    document_id: str
    filename: str
    content_type: str
    size_bytes: int
    is_parse_complete: bool
    uploaded_at: str


def _document_response(doc: UserDocument) -> DocumentResponse:
    return DocumentResponse(
        document_id=doc.document_id,
        filename=doc.filename,
        content_type=doc.content_type,
        size_bytes=doc.size_bytes,
        is_parse_complete=doc.is_parse_complete,
        uploaded_at=doc.uploaded_at.isoformat(),
    )


class ConsentStatusResponse(BaseModel):
    consent_current: bool
    consent_copy: str
    consent_version: int


@router.get("/consent", response_model=ConsentStatusResponse)
def get_consent_status(user: Annotated[User, Depends(get_current_user)]) -> ConsentStatusResponse:
    """Lets the frontend ask "does this account need to (re-)confirm consent right now" without
    guessing from whatever DocumentResponse fields it happens to have cached — also the one
    place CURRENT_CONSENT_COPY's literal text reaches the client, so the frontend never keeps
    its own copy of consent wording that could drift from what accounts/consent.py enforces."""
    return ConsentStatusResponse(
        consent_current=is_document_consent_current(user),
        consent_copy=CURRENT_CONSENT_COPY,
        consent_version=CURRENT_DOCUMENT_CONSENT_VERSION,
    )


class ConfirmConsentRequest(BaseModel):
    consent_confirmed: bool = False


@router.post("/consent", response_model=ConsentStatusResponse)
def confirm_consent(
    request: ConfirmConsentRequest,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ConsentStatusResponse:
    """Separate from upload's inline checkbox path (which still works standalone for a
    first-ever upload) — needed so a user whose consent has gone stale (a version bump) can
    re-confirm before summarizing/comparing an ALREADY-uploaded document, without being forced
    to upload something new just to see the checkbox again."""
    if not request.consent_confirmed:
        raise HTTPException(status_code=403, detail="consent_confirmed must be true.")
    accounts_repository.record_document_llm_consent(db, user_id=user.user_id)
    return ConsentStatusResponse(
        consent_current=True,
        consent_copy=CURRENT_CONSENT_COPY,
        consent_version=CURRENT_DOCUMENT_CONSENT_VERSION,
    )


@router.get("", response_model=list[DocumentResponse])
def list_documents(
    user: Annotated[User, Depends(get_current_user)], db: Annotated[Session, Depends(get_db)]
) -> list[DocumentResponse]:
    docs = accounts_repository.list_documents(db, user_id=user.user_id)
    return [_document_response(d) for d in docs]


@router.post("", response_model=DocumentResponse, status_code=201)
def upload_document(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    file: UploadFile,
    document_consent_confirmed: Annotated[bool, Form()] = False,
) -> DocumentResponse:
    if not is_document_consent_current(user) and not document_consent_confirmed:
        raise HTTPException(
            status_code=403,
            detail=(
                "document_consent_confirmed must be true — confirming the current "
                "document-upload consent notice (accounts.consent.CURRENT_CONSENT_COPY). "
                "Required on a first upload, and again if the consent copy has changed since "
                "this account last confirmed it."
            ),
        )

    content_type = file.content_type or ""
    if content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=415,
            detail=f"{content_type!r} is not supported — only PDF and plain text are accepted.",
        )

    raw = file.file.read()
    if len(raw) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File exceeds the 10MB upload limit.")

    try:
        text = extract_text(raw, content_type)
    except UnsupportedDocumentTypeError as e:
        raise HTTPException(status_code=415, detail=str(e)) from e

    pieces = chunk_text(text)
    embeddings = embed_passages(pieces) if pieces else []

    ciphertext, nonce = encrypt_document(raw)
    doc = accounts_repository.create_document(
        db,
        user_id=user.user_id,
        filename=file.filename or "untitled",
        content_type=content_type,
        size_bytes=len(raw),
        encrypted_content=ciphertext,
        encryption_nonce=nonce,
    )
    if pieces:
        accounts_repository.add_document_chunks(
            db,
            user_id=user.user_id,
            document_id=doc.document_id,
            chunks=[
                (idx, piece, embedding)
                for idx, (piece, embedding) in enumerate(
                    zip(pieces, embeddings, strict=True), start=1
                )
            ],
        )
    accounts_repository.mark_parse_complete(db, user_id=user.user_id, document_id=doc.document_id)
    if not is_document_consent_current(user):
        accounts_repository.record_document_llm_consent(db, user_id=user.user_id)

    return _document_response(doc)


@router.delete("/{document_id}", status_code=204)
def delete_document(
    document_id: str,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> None:
    deleted = accounts_repository.delete_document(db, user_id=user.user_id, document_id=document_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Document not found.")


@router.get("/{document_id}")
def download_document(
    document_id: str,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> Response:
    doc = accounts_repository.get_document(db, user_id=user.user_id, document_id=document_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="Document not found.")
    plaintext = decrypt_document(doc.content, doc.encryption_nonce)
    return Response(content=plaintext, media_type=doc.content_type)


def _get_document_or_404(db: Session, user: User, document_id: str) -> UserDocument:
    """Same isolation check as every other document route here
    (get_current_user + accounts_repository.get_document's mandatory
    user_id, itself RLS-backed) — a user can only ever reach their own
    document through this route, never by document_id alone."""
    doc = accounts_repository.get_document(db, user_id=user.user_id, document_id=document_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="Document not found.")
    return doc


def _extract_document_text_or_422(doc: UserDocument) -> str:
    plaintext = decrypt_document(doc.content, doc.encryption_nonce)
    text = extract_text(plaintext, doc.content_type)
    if not text.strip():
        raise HTTPException(
            status_code=422, detail=f"{doc.filename!r} has no extractable text to summarize."
        )
    return text


def _require_consent_or_403(user: User) -> None:
    try:
        require_document_consent(user)
    except DocumentConsentRequiredError as e:
        raise HTTPException(status_code=403, detail=str(e)) from e


@router.post("/{document_id}/summarize", response_model=DocumentSummary)
def summarize_document_route(
    document_id: str,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> DocumentSummary:
    """Feature #3."""
    doc = _get_document_or_404(db, user, document_id)
    _require_consent_or_403(user)
    text = _extract_document_text_or_422(doc)
    return generate_or_503(
        summarize_document, document_id=doc.document_id, filename=doc.filename, document_text=text
    )


class SummarizeBatchRequest(BaseModel):
    document_ids: list[str] = Field(min_length=1, max_length=MAX_SUMMARIZE_BATCH)


class SummarizeBatchResponse(BaseModel):
    summaries: list[DocumentSummary]


@router.post("/summarize", response_model=SummarizeBatchResponse)
def summarize_documents_batch(
    request: SummarizeBatchRequest,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> SummarizeBatchResponse:
    """Feature #7 (multi-document summarization). Reuses
    generation.summarize.summarize_document() once per document — the
    exact same function Feature #3's single-document route above calls,
    not a new code path. Every document_id is ownership-checked
    (_get_document_or_404) for ALL requested ids before any LLM call
    runs at all, so naming even one document the caller doesn't own
    fails the whole batch closed with 404, rather than silently omitting
    it or returning a partial result that would leak which ids exist.
    Ownership is checked before consent (same order as the single-document
    route above) so a cross-user attempt 404s regardless of the caller's
    own consent status, rather than 403ing first and never reaching the
    ownership check at all."""
    docs = [_get_document_or_404(db, user, doc_id) for doc_id in request.document_ids]
    _require_consent_or_403(user)
    summaries = [
        generate_or_503(
            summarize_document,
            document_id=doc.document_id,
            filename=doc.filename,
            document_text=_extract_document_text_or_422(doc),
        )
        for doc in docs
    ]
    return SummarizeBatchResponse(summaries=summaries)


class CompareRequest(BaseModel):
    document_id_a: str
    document_id_b: str


@router.post("/compare", response_model=DocumentComparison)
def compare_documents_route(
    request: CompareRequest,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> DocumentComparison:
    """Feature #6 (side-by-side comparison). Exactly two documents — enforced by the request
    schema having exactly two named fields, not a list a caller could pass any length into. Both
    are ownership-checked before any LLM call, same as the batch route: comparing your own
    document against one you don't own fails closed with 404, not a partial result. Ownership
    is checked before consent, same reasoning as the batch route above."""
    doc_a = _get_document_or_404(db, user, request.document_id_a)
    doc_b = _get_document_or_404(db, user, request.document_id_b)
    _require_consent_or_403(user)

    return generate_or_503(
        compare_documents,
        document_a_id=doc_a.document_id,
        document_a_filename=doc_a.filename,
        document_b_id=doc_b.document_id,
        document_b_filename=doc_b.filename,
        text_a=_extract_document_text_or_422(doc_a),
        text_b=_extract_document_text_or_422(doc_b),
    )
