import pytest

from accounts.consent import DocumentConsentRequiredError, require_document_consent


def test_require_document_consent_raises_when_not_given() -> None:
    with pytest.raises(DocumentConsentRequiredError):
        require_document_consent(False)


def test_require_document_consent_passes_when_given() -> None:
    require_document_consent(True)  # must not raise
