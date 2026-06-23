"""Parser for the ``BIBLIOGRAPHIC_*`` datasets.

Extracts publication/application identifiers, title, abstract, IPC
classifications, parties (applicants + inventors), cited references, and the
grant<->publication linkage. The Chinese dataset is authoritative for parties
and classifications; the English dataset supplies the translated title/abstract.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from lxml import etree

from .model import Citation, Classification, Party
from .partyutil import party_from
from .xmlutil import el_text, first, first_text, parse_bytes


@dataclass
class BibParse:
    scalars: Dict[str, Optional[str]] = field(default_factory=dict)
    title: Optional[str] = None
    abstract: Optional[str] = None
    parties: List[Party] = field(default_factory=list)
    classifications: List[Classification] = field(default_factory=list)
    citations: List[Citation] = field(default_factory=list)


def _dnum(node: Optional[etree._Element]) -> Optional[str]:
    return node.get("dnum") if node is not None else None


def parse_bibliographic(data: bytes, ipph_pub_num: str, lang: str) -> BibParse:
    root = parse_bytes(data)
    bib = first(root, ".//BibliographicData")
    pd = first(root, ".//PatentDocument")
    if pd is None:
        pd = root
    if bib is None:
        return BibParse()

    s: Dict[str, Optional[str]] = {}

    # --- identifiers -------------------------------------------------------
    pub = first(bib, './PublicationInfo[@dataFormat="original"]/DocumentID')
    if pub is not None:
        s["pub_country"] = first_text(pub, "./Country")
        s["pub_number"] = first_text(pub, "./Number")
        s["pub_kind"] = first_text(pub, "./Kind")
        s["pub_date"] = first_text(pub, "./Date")
        s["pub_num_original"] = _dnum(pub)
    s["pub_num_docdb"] = _dnum(first(bib, './PublicationInfo[@dataFormat="docdb"]/DocumentID'))
    s["pub_num_epodoc"] = _dnum(first(bib, './PublicationInfo[@dataFormat="epodoc"]/DocumentID'))

    app = first(bib, './ApplicationInfo[@dataFormat="original"]/DocumentID')
    if app is not None:
        s["app_country"] = first_text(app, "./Country")
        s["app_number"] = first_text(app, "./Number")
        s["app_date"] = first_text(app, "./Date")
    s["app_num_ipph"] = _dnum(first(bib, './ApplicationInfo[@dataFormat="ipph"]/DocumentID'))

    s["original_language"] = first_text(bib, "./OriginalApplicationLanguage")
    s["patent_type"] = first_text(bib, ".//PatentType")
    s["simple_patent_type"] = first_text(bib, ".//SimplePatentType")
    s["gazette_number"] = first_text(bib, ".//GazetteReference/GazetteNumber")

    # grant <-> publication linkage (the counterpart A/B document)
    s["related_pub_num"] = _dnum(
        first(bib, './/RelatedPublicationDoc//DocumentInfo[@dataFormat="original"]/DocumentID')
    )

    # --- title / abstract (language-specific) ------------------------------
    title = first_text(bib, ".//Title")
    abstract = el_text(first(pd, ".//Abstract"))

    # --- IPC classifications ----------------------------------------------
    classifications: List[Classification] = []
    symbols: List[str] = []
    ipc_main: Optional[str] = None
    for c in bib.xpath(".//ClassificationsIPCR/ClassificationIPCR"):
        seq = int(c.get("sequence") or len(classifications) + 1)
        symbol = first_text(c, "./Text")
        is_main = seq == 1
        if symbol:
            symbols.append(symbol)
            if is_main:
                ipc_main = symbol
        classifications.append(
            Classification(
                ipph_pub_num=ipph_pub_num,
                scheme="IPCR",
                seq=seq,
                symbol=symbol,
                section=first_text(c, "./Section"),
                main_class=first_text(c, "./MainClass"),
                sub_class=first_text(c, "./SubClass"),
                main_group=first_text(c, "./MainGroup"),
                sub_group=first_text(c, "./SubGroup"),
                is_main=is_main,
            )
        )
    s["ipc_main"] = ipc_main or (symbols[0] if symbols else None)
    s["ipc_all"] = ";".join(symbols) if symbols else None

    # --- parties: applicants + inventors ----------------------------------
    parties: List[Party] = []
    for i, ap in enumerate(bib.xpath(".//Applicants/Applicant"), 1):
        parties.append(party_from(ap, ipph_pub_num, "applicant", i, lang))
    inventors = bib.xpath(".//Inventors/Inventor") or bib.xpath(".//Parties//Inventor")
    for i, inv in enumerate(inventors, 1):
        parties.append(party_from(inv, ipph_pub_num, "inventor", i, lang))

    # --- cited references --------------------------------------------------
    citations: List[Citation] = []
    for i, cit in enumerate(bib.xpath(".//ReferencesCited/Citation"), 1):
        doc = first(cit, './/PatentCitation//DocumentInfo[@dataFormat="original"]/DocumentID')
        if doc is None:
            doc = first(cit, ".//DocumentID")
        citations.append(
            Citation(
                ipph_pub_num=ipph_pub_num,
                seq=i,
                cited_pub_num=_dnum(doc),
                cited_country=first_text(doc, "./Country") if doc is not None else None,
                cited_number=first_text(doc, "./Number") if doc is not None else None,
                cited_kind=first_text(doc, "./Kind") if doc is not None else None,
                cited_date=first_text(doc, "./Date") if doc is not None else None,
                cited_name=first_text(doc, "./Name") if doc is not None else None,
                category=first_text(cit, ".//ReferenceDocCategory"),
                relevant_claims=first_text(cit, ".//RelevantClaims"),
                phase=cit.get("srepPhase"),
            )
        )

    return BibParse(
        scalars=s,
        title=title,
        abstract=abstract,
        parties=parties,
        classifications=classifications,
        citations=citations,
    )
