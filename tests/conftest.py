"""Shared pytest fixtures.

Tests run against the provided sample feed extracted to ``./data`` (see
``scripts/extract_sample.sh``). If the feed is absent, the whole suite is
skipped with a clear message rather than failing.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from cn_patent_parser.ingest import find_create_zips
from cn_patent_parser.merge import build_patents

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"

# A document we hand-verified against the raw XML; used for exact-value checks.
KNOWN = "CN2026116039598B"
KNOWN_MULTIDEP = "CN2026116348376B"


@pytest.fixture(scope="session")
def feed_root() -> Path:
    if not DATA_DIR.exists() or not find_create_zips(DATA_DIR):
        pytest.skip(
            f"Sample feed not found under {DATA_DIR}. "
            f"Run: bash scripts/extract_sample.sh"
        )
    return DATA_DIR


@pytest.fixture(scope="session")
def patents(feed_root):
    return build_patents(feed_root)


@pytest.fixture(scope="session")
def known(patents):
    assert KNOWN in patents, f"expected sample document {KNOWN} missing"
    return patents[KNOWN]
