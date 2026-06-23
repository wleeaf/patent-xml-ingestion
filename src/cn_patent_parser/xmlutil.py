"""Low-level XML helpers shared by all parsers.

The feed is WIPO ST.36-style XML (producer ``ipph``). Key robustness notes:

* The documents declare an *external* DTD (``\\DTDS\\ipphdb-entities.dtd``) but
  use only standard XML entities, so we parse with DTD loading and network
  access disabled. ``recover=True`` keeps a single malformed record from
  killing a whole batch.
* Elements are in **no namespace** (``xsi:noNamespaceSchemaLocation``), so plain
  tag names work in ``find``/``xpath``. MathML islands (prefix ``M:``) are left
  untouched; their text is still collected by ``itertext``.
* Files are UTF-8 with an encoding declaration, so they MUST be parsed from
  ``bytes`` (lxml rejects ``str`` carrying an encoding declaration).
"""
from __future__ import annotations

import re
from typing import List, Optional

from lxml import etree

_PARSER = etree.XMLParser(
    resolve_entities=False,
    load_dtd=False,
    no_network=True,
    recover=True,
    huge_tree=True,
)

_WS_RE = re.compile(r"[ \t\r\n\f\v　]+")


def parse_bytes(data: bytes) -> etree._Element:
    """Parse raw XML bytes into an lxml element."""
    return etree.fromstring(data, parser=_PARSER)


def norm_text(s: Optional[str]) -> Optional[str]:
    """Collapse runs of ASCII/ideographic whitespace; return None if empty.

    Safe for Chinese text: CJK characters carry no internal spaces, so
    collapsing whitespace never merges or splits words.
    """
    if s is None:
        return None
    s = _WS_RE.sub(" ", s).strip()
    return s or None


def el_text(el: Optional[etree._Element]) -> Optional[str]:
    """All descendant text of ``el``, whitespace-normalised."""
    if el is None:
        return None
    return norm_text("".join(el.itertext()))


def first(node: etree._Element, xpath: str) -> Optional[etree._Element]:
    """First element matching ``xpath`` (relative to ``node``), or None."""
    res = node.xpath(xpath)
    return res[0] if res else None


def first_text(node: etree._Element, xpath: str) -> Optional[str]:
    """Text of the first ``xpath`` match, or None."""
    return el_text(first(node, xpath))


def all_text(node: etree._Element, xpath: str) -> List[str]:
    """Whitespace-normalised text for every ``xpath`` match (empties dropped)."""
    out = []
    for el in node.xpath(xpath):
        t = el_text(el)
        if t:
            out.append(t)
    return out


def to_int(s: Optional[str]) -> Optional[int]:
    """Parse an integer like ``"0001"`` -> 1, tolerating junk/None."""
    if s is None:
        return None
    s = s.strip()
    if not s:
        return None
    try:
        return int(s)
    except ValueError:
        m = re.search(r"\d+", s)
        return int(m.group(0)) if m else None
