"""Claims and description: numbers, independent/dependent indicators,
dependency resolution (incl. multi-dependent), and bilingual coverage."""
from __future__ import annotations

from conftest import KNOWN_MULTIDEP


def _zh_claims(patent):
    return sorted(
        (c for c in patent.claims if c.lang == "zh"),
        key=lambda c: c.claim_no or 0,
    )


def test_claim_count_matches_declared_quantity(known):
    zh = _zh_claims(known)
    assert known.claims_quantity == 6
    assert len(zh) == 6


def test_independent_and_dependent_indicators(known):
    zh = _zh_claims(known)
    assert zh[0].is_independent is True
    assert zh[0].subordination == "independent"
    assert zh[0].parent_claim_no is None
    assert all(c.is_independent is False for c in zh[1:])


def test_dependency_chain_resolved(known):
    # Verified against the raw XML: 2->1, 3->2, 4->3, 5->1, 6->1
    chain = {c.claim_no: c.parent_claim_no for c in _zh_claims(known)}
    assert chain == {1: None, 2: 1, 3: 2, 4: 3, 5: 1, 6: 1}


def test_independent_count_matches_header(known):
    zh = _zh_claims(known)
    n_independent = sum(1 for c in zh if c.is_independent)
    assert n_independent == known.independent_quantity == 1


def test_multidependent_claim(patents):
    p = patents[KNOWN_MULTIDEP]
    by_no = {c.claim_no: c for c in p.claims if c.lang == "zh"}
    # claim 4 depends on claims 2 and 3
    assert by_no[4].depends_on_claims == "2,3"
    assert by_no[4].parent_claim_no == 2
    # claim 5 depends on claims 1, 2, 3
    assert by_no[5].depends_on_claims == "1,2,3"


def test_claims_are_bilingual(known):
    zh = [c for c in known.claims if c.lang == "zh"]
    en = [c for c in known.claims if c.lang == "en"]
    assert len(zh) == len(en) == 6
    assert all(c.claim_text for c in zh)
    assert all(c.claim_text for c in en)


def test_description_sections(known):
    types = {d.section_type for d in known.description_sections if d.lang == "zh"}
    # The core ST.36 description sections should all be present.
    assert {"TechnicalField", "BackgroundArt", "Disclosure", "InventionMode"} <= types
    disclosure = next(
        d for d in known.description_sections
        if d.lang == "zh" and d.section_type == "Disclosure"
    )
    assert disclosure.paragraph_count > 0
    assert disclosure.text
