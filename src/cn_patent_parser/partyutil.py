"""Helpers for parties (applicants, inventors, owners), which share a layout.

Each party element carries one or two ``<Name>`` children (``original`` and a
normalised ``standard`` form) plus an ``<AddressBook>`` with a flattened
``<Text>`` address.
"""
from __future__ import annotations

from typing import Optional, Tuple

from lxml import etree

from .model import Party
from .xmlutil import first, first_text


def name_pair(el: etree._Element) -> Tuple[Optional[str], Optional[str]]:
    """Return (original_name, standard_name). Falls back to the first Name."""
    orig = first_text(el, './Name[@dataFormat="original"]')
    std = first_text(el, './Name[@dataFormat="standard"]')
    if orig is None:
        orig = first_text(el, "./Name")
    return orig, std


def address_text(el: etree._Element) -> Optional[str]:
    """The flattened address string, if present."""
    return first_text(el, ".//Address/Text")


def country(el: etree._Element) -> Optional[str]:
    return first_text(el, ".//Address/Country")


def party_from(
    el: etree._Element,
    ipph_pub_num: str,
    role: str,
    seq: int,
    lang: str,
) -> Party:
    """Build a :class:`Party` from an applicant/inventor/owner element."""
    orig, std = name_pair(el)
    return Party(
        ipph_pub_num=ipph_pub_num,
        role=role,
        seq=seq,
        lang=lang,
        name_original=orig,
        name_standard=std,
        org_type=el.get("organizationType"),
        country=country(el),
        address_text=address_text(el),
    )
