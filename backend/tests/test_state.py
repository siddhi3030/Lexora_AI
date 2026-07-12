from generation.state import detect_state


def test_detects_state_named_directly() -> None:
    assert detect_state("What are my rights under Maharashtra tenancy law?") == "Maharashtra"


def test_detects_state_via_known_city() -> None:
    assert detect_state("My employer in Mumbai deducted my wages") == "Maharashtra"
    assert detect_state("I bought a defective product in Bengaluru") == "Karnataka"


def test_returns_none_when_no_state_or_city_present() -> None:
    assert detect_state("Can my employer deduct my wages for damaged goods?") is None


def test_case_insensitive() -> None:
    assert detect_state("something happened in DELHI") == "Delhi"
