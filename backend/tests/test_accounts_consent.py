import datetime as dt

import pytest

from accounts.consent import (
    CURRENT_DOCUMENT_CONSENT_VERSION,
    DocumentConsentRequiredError,
    is_document_consent_current,
    require_document_consent,
)
from accounts.db_models import User


def _user(*, consent_at: dt.datetime | None, consent_version: int | None) -> User:
    return User(
        user_id="user_test",
        email="test@example.com",
        password_hash="irrelevant",
        is_active=True,
        document_llm_consent_at=consent_at,
        document_llm_consent_version=consent_version,
        created_at=dt.datetime.now(dt.UTC),
    )


def test_require_document_consent_raises_when_none_given() -> None:
    user = _user(consent_at=None, consent_version=None)
    with pytest.raises(DocumentConsentRequiredError):
        require_document_consent(user)


def test_require_document_consent_raises_when_user_is_none() -> None:
    with pytest.raises(DocumentConsentRequiredError):
        require_document_consent(None)


def test_require_document_consent_raises_when_version_is_stale() -> None:
    """Part A: a user who confirmed an OLDER consent copy (version behind
    CURRENT_DOCUMENT_CONSENT_VERSION) must not be silently treated as having
    agreed to the current, broader disclosure."""
    user = _user(
        consent_at=dt.datetime.now(dt.UTC), consent_version=CURRENT_DOCUMENT_CONSENT_VERSION - 1
    )
    with pytest.raises(DocumentConsentRequiredError):
        require_document_consent(user)


def test_require_document_consent_passes_when_current() -> None:
    user = _user(
        consent_at=dt.datetime.now(dt.UTC), consent_version=CURRENT_DOCUMENT_CONSENT_VERSION
    )
    require_document_consent(user)  # must not raise


def test_is_document_consent_current_matches_require_document_consent() -> None:
    stale = _user(consent_at=dt.datetime.now(dt.UTC), consent_version=1)
    current = _user(
        consent_at=dt.datetime.now(dt.UTC), consent_version=CURRENT_DOCUMENT_CONSENT_VERSION
    )
    assert is_document_consent_current(stale) is False
    assert is_document_consent_current(current) is True
