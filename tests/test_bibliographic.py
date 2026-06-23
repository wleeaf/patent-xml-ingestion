"""Bibliographic fields and parties, checked against hand-verified values."""
from __future__ import annotations


def test_identifiers(known):
    assert known.ipph_pub_num == "CN2026116039598B"
    assert known.record_stage == "grant"
    assert known.kind == "B"
    assert known.pub_num_original == "CN116039598B"
    assert known.app_number == "202211523472.6"
    assert known.app_date == "20221130"
    assert known.pub_date == "20260102"


def test_title_zh_and_en(known):
    assert known.title_zh == "一种后桥模块总成"
    assert known.title_en == "Rear axle module assembly"


def test_ipc_classification(known):
    assert known.ipc_main == "B60T15/02"
    assert "B60T15/02" in (known.ipc_all or "")
    main = [c for c in known.classifications if c.is_main]
    assert main and main[0].symbol == "B60T15/02"


def test_applicant_and_inventor_parties(known):
    applicants = [p for p in known.parties if p.role == "applicant"]
    inventors = [p for p in known.parties if p.role == "inventor"]
    assert applicants and applicants[0].name_original == "浙江万安科技股份有限公司"
    assert applicants[0].country == "CN"
    assert len(inventors) >= 1


def test_grant_publication_linkage(known):
    # The granted B document links back to its A publication.
    assert known.related_pub_num == "CN116039598A"


def test_citation_extracted(known):
    assert known.citations
    assert known.citations[0].cited_pub_num
