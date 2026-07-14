"""
GET/POST /api/documents, DELETE /api/documents/{id}, GET /api/documents/{id}
— Feature #5's document-storage surface. Every handler depends on
`get_current_user` (hard-requires a valid session, also sets the RLS
session variable) and calls only accounts.repository's mandatory-user_id
functions — never queries user_documents/user_document_chunks directly.

Upload does the full ingest-equivalent pipeline for a personal document:
extract text -> chunk -> embed -> encrypt the original bytes -> store all
of it, so a document is immediately searchable by
retrieval.personal.personal_document_search the next time its owner asks
a question with `include_personal_documents=True`.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Form, HTTPException, Response, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session

from accounts import repository as accounts_repository
from accounts.chunker import (
    ALLOWED_CONTENT_TYPES,
    UnsupportedDocumentTypeError,
    chunk_text,
    extract_text,
)
from accounts.db_models import User, UserDocument
from accounts.security import decrypt_document, encrypt_document
from app.deps import get_current_user, get_db
from retrieval.embeddings import embed_passages

router = APIRouter(prefix="/api/documents", tags=["documents"])

MAX_UPLOAD_BYTES = 10 * 1024 * 1024
"""10MB — a prototype-reasonable cap, not a hard product decision."""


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
    if not user.document_llm_consent_at and not document_consent_confirmed:
        raise HTTPException(
            status_code=403,
            detail=(
                "document_consent_confirmed must be true on a first upload — confirming that "
                "documents you upload may be sent to a third-party LLM provider (Gemini/Groq) "
                "when relevant to a question you ask."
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
    if not user.document_llm_consent_at:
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
