"""Parser for the ``BIBLIOGRAPHIC_EXTEND_*`` datasets.

This dataset carries the legal-status and current-owner information that the
plain bibliographic dataset omits: ``CurrentLegalStatus``, ``SimpleLegalStatus``,
``CurrentOwners`` / ``FirstCurrentOwner``, grant term and authorized claim count.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional

from .model import Party
from .partyutil import name_pair, party_from
from .xmlutil import first, first_text, parse_bytes, to_int


@dataclass
class ExtendParse:
    current_legal_status_code: Optional[str] = None
    current_legal_status_label: Optional[str] = None
    simple_legal_status: Optional[str] = None
    grant_length: Optional[str] = None
    authorized_claims_quantity: Optional[int] = None
    owner_name: Optional[str] = None
    owner_name_standard: Optional[str] = None
    owners: List[Party] = field(default_factory=list)


def parse_extend(data: bytes, ipph_pub_num: str, lang: str) -> ExtendParse:
    root = parse_bytes(data)
    out = ExtendParse()

    cls = first(root, ".//CurrentLegalStatus")
    if cls is not None:
        out.current_legal_status_code = first_text(root, ".//CurrentLegalStatus")
        out.current_legal_status_label = cls.get("legalStatus")
    out.simple_legal_status = first_text(root, ".//SimpleLegalStatus")
    out.grant_length = first_text(root, ".//GrantTerm/GrantLength")
    out.authorized_claims_quantity = to_int(first_text(root, ".//AuthorizedClaimsQuantity"))

    # Owners: prefer the explicit FirstCurrentOwner for the headline name,
    # but capture every owner as a party row.
    owner_els = root.xpath(".//CurrentOwners/Owner")
    for i, o in enumerate(owner_els, 1):
        out.owners.append(party_from(o, ipph_pub_num, "current_owner", i, lang))

    headline = first(root, ".//FirstCurrentOwner")
    if headline is None and owner_els:
        headline = owner_els[0]
    if headline is not None:
        out.owner_name, out.owner_name_standard = name_pair(headline)

    return out
