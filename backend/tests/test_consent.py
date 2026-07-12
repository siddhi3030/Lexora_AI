import pytest

from generation.consent import ConsentRequiredError, require_consent


def test_require_consent_raises_when_not_confirmed() -> None:
    with pytest.raises(ConsentRequiredError):
        require_consent(False)


def test_require_consent_passes_when_confirmed() -> None:
    require_consent(True)  # must not raise
