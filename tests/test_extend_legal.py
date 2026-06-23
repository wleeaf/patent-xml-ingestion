"""Legal-status and current-owner fields from the EXTEND dataset."""
from __future__ import annotations


def test_legal_status(known):
    assert known.current_legal_status_code == "10"
    assert known.current_legal_status_label == "Granted"
    assert known.simple_legal_status == "10"


def test_current_owner(known):
    assert known.current_owner_name == "浙江万安科技股份有限公司"
    owners = [p for p in known.parties if p.role == "current_owner"]
    assert owners and owners[0].name_original == "浙江万安科技股份有限公司"


def test_grant_term_and_authorized_claims(known):
    assert known.grant_length == "20"
    assert known.authorized_claims_quantity == 6


def test_every_granted_patent_has_legal_status(patents):
    grants = [p for p in patents.values() if p.record_stage == "grant"]
    assert grants
    with_status = [p for p in grants if p.current_legal_status_code]
    # The EXTEND dataset covers the granted documents in the sample.
    assert len(with_status) == len(grants)
