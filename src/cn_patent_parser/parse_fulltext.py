"""Parser for the ``FULLTEXT_*`` datasets: claims and description.

Claims carry the fields the milestone cares about most:
* ``number``        -> claim number
* ``subordination`` -> independent / dependent indicator
* ``idRef``         -> the claim this one depends on (resolved to a claim number)

Description sections (TechnicalField, BackgroundArt, Disclosure, ...) are
emitted generically so new section types survive without code changes.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from .model import Claim, DescriptionSection
from .xmlutil import el_text, first, parse_bytes, to_int


@dataclass
class FullTextParse:
    claims_quantity: Optional[int] = None
    independent_quantity: Optional[int] = None
    claims: List[Claim] = field(default_factory=list)
    description_sections: List[DescriptionSection] = field(default_factory=list)


def _parse_claims(root, ipph_pub_num: str, lang: str) -> "FullTextParse":
    out = FullTextParse()
    claims_el = first(root, ".//Claims")
    if claims_el is not None:
        out.claims_quantity = to_int(claims_el.get("claimsQuantity"))
        out.independent_quantity = to_int(claims_el.get("independentQuantity"))
        claim_type = claims_el.get("claimType")

        id_to_no: Dict[str, Optional[int]] = {}
        raw: List[tuple] = []
        for c in claims_el.xpath("./Claim"):
            claim_id = c.get("id")
            no = to_int(c.get("number"))
            if claim_id:
                id_to_no[claim_id] = no
            texts = [el_text(ct) for ct in c.xpath("./ClaimText")]
            text = "\n".join(t for t in texts if t) or el_text(c)
            raw.append((c, claim_id, no, text))

        for c, claim_id, no, text in raw:
            sub = c.get("subordination")
            id_ref = c.get("idRef")
            # idRef may reference several claims (multi-dependent), e.g.
            # idRef="cl0001;cl0002;cl0003". Resolve each to a claim number.
            parents = []
            if id_ref:
                for ref in id_ref.replace(",", ";").split(";"):
                    ref = ref.strip()
                    if ref and id_to_no.get(ref) is not None:
                        parents.append(id_to_no[ref])
            out.claims.append(
                Claim(
                    ipph_pub_num=ipph_pub_num,
                    lang=lang,
                    claim_no=no,
                    claim_id=claim_id,
                    subordination=sub,
                    is_independent=(sub == "independent") if sub else None,
                    parent_claim_no=parents[0] if parents else None,
                    depends_on_claims=",".join(str(x) for x in parents) if parents else None,
                    claim_type=claim_type,
                    claim_text=text,
                )
            )
    return out


def _parse_description(root, ipph_pub_num: str, lang: str) -> List[DescriptionSection]:
    desc = first(root, ".//Description")
    if desc is None:
        return []
    sections: List[DescriptionSection] = []
    seq = 0
    for child in desc:
        tag = child.tag
        if not isinstance(tag, str):  # skip comments / PIs
            continue
        paras = child.xpath(".//Paragraph")
        if paras:
            text = "\n\n".join(t for t in (el_text(p) for p in paras) if t)
        else:
            text = el_text(child)
        if text is None and not paras:
            continue
        seq += 1
        sections.append(
            DescriptionSection(
                ipph_pub_num=ipph_pub_num,
                lang=lang,
                section_type=tag,
                seq=seq,
                paragraph_count=len(paras),
                text=text,
            )
        )
    return sections


def parse_fulltext(data: bytes, ipph_pub_num: str, lang: str) -> FullTextParse:
    root = parse_bytes(data)
    out = _parse_claims(root, ipph_pub_num, lang)
    out.description_sections = _parse_description(root, ipph_pub_num, lang)
    return out
