"""
Regression test: every real Python package this backend ships (any
top-level directory with an __init__.py, excluding tests/) must have a
`COPY <name> ./<name>` line in the Dockerfile.

Found twice in the same session, not hypothetical: Phase 9's original
Dockerfile never copied generation/retrieval/ingestion (backlog, fixed
long ago); this session independently re-hit the identical bug class
twice more — once for scan/ (Document Scan & Risk Flagging) and once for
services/ (Phase A, Hindi translation) — both only discovered by actually
running the container and watching it crash with ModuleNotFoundError.
A structural test catches this at review time instead of at
`docker compose up` time.
"""

from __future__ import annotations

from pathlib import Path

_BACKEND_ROOT = Path(__file__).parent.parent


def _real_packages() -> set[str]:
    packages = set()
    for entry in _BACKEND_ROOT.iterdir():
        if entry.is_dir() and entry.name != "tests" and (entry / "__init__.py").exists():
            packages.add(entry.name)
    return packages


def test_every_backend_package_is_copied_into_the_docker_image() -> None:
    dockerfile = (_BACKEND_ROOT / "Dockerfile").read_text(encoding="utf-8")
    packages = _real_packages()
    assert packages, "sanity check: expected to find at least one real package"

    missing = sorted(pkg for pkg in packages if f"COPY {pkg} ./{pkg}" not in dockerfile)
    assert missing == [], (
        f"Dockerfile is missing 'COPY <name> ./<name>' for: {missing} — the container will "
        "fail with ModuleNotFoundError at import time, not at build time, so this has to be "
        "caught here instead."
    )
