"""
POST /api/auth/register, /login, /logout, GET /api/auth/me — Feature #5's
authentication surface. Server-side sessions (accounts/repository.py),
not JWT: an opaque token delivered as an httpOnly, SameSite=Lax cookie,
only its sha256 ever persisted. `secure=False` on the cookie is a real,
permanent characteristic of this project (ADR-004: local Docker Compose
only, never deployed over https anywhere), not a shortcut to fix later.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, HTTPException, Response
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session

from accounts import repository as accounts_repository
from accounts.consent import is_document_consent_current
from accounts.db_models import User
from app.deps import SESSION_COOKIE_NAME, get_current_user, get_db

router = APIRouter(prefix="/api/auth", tags=["auth"])

SESSION_MAX_AGE_SECONDS = 14 * 24 * 60 * 60


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=200)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=200)


class UserResponse(BaseModel):
    user_id: str
    email: str
    document_llm_consent_given: bool


def _user_response(user: User) -> UserResponse:
    return UserResponse(
        user_id=user.user_id,
        email=user.email,
        # Part A: "given" means "given AND current version" — a stale
        # pre-Feature-#3 consent must not read as satisfied just because
        # document_llm_consent_at is non-NULL. See accounts/consent.py.
        document_llm_consent_given=is_document_consent_current(user),
    )


def _set_session_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        secure=False,
        max_age=SESSION_MAX_AGE_SECONDS,
        path="/",
    )


@router.post("/register", response_model=UserResponse, status_code=201)
def register(
    request: RegisterRequest, response: Response, db: Annotated[Session, Depends(get_db)]
) -> UserResponse:
    if accounts_repository.get_user_by_email(db, request.email) is not None:
        raise HTTPException(status_code=409, detail="An account with this email already exists.")
    user = accounts_repository.create_user(db, email=request.email, password=request.password)
    token = accounts_repository.create_session(db, user_id=user.user_id)
    _set_session_cookie(response, token)
    return _user_response(user)


@router.post("/login", response_model=UserResponse)
def login(
    request: LoginRequest, response: Response, db: Annotated[Session, Depends(get_db)]
) -> UserResponse:
    user = accounts_repository.authenticate(db, email=request.email, password=request.password)
    if user is None:
        raise HTTPException(status_code=401, detail="Incorrect email or password.")
    token = accounts_repository.create_session(db, user_id=user.user_id)
    _set_session_cookie(response, token)
    return _user_response(user)


@router.post("/logout", status_code=204)
def logout(
    response: Response,
    db: Annotated[Session, Depends(get_db)],
    lexora_session: Annotated[str | None, Cookie()] = None,
) -> None:
    if lexora_session is not None:
        accounts_repository.delete_session_by_token(db, lexora_session)
    response.delete_cookie(key=SESSION_COOKIE_NAME, path="/")


@router.get("/me", response_model=UserResponse)
def me(user: Annotated[User, Depends(get_current_user)]) -> UserResponse:
    return _user_response(user)
