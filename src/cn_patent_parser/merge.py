"""Merge per-dataset parses into canonical :class:`Patent` records.

For each ``ipph_pub_num`` we collect whichever dataset/language payloads exist
and fold them into one record. The Chinese bibliographic dataset is the
backbone; English datasets add translated title/abstract/claims; the EXTEND
dataset adds legal-status/owner; FULLTEXT adds claims and description.
"""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from typing import Dict, Sequence

from .datasets import BIBLIOGRAPHIC, EXTEND, FULLTEXT, PARSED_KINDS
from .ingest import iter_documents
from .model import Patent
from .parse_bibliographic import parse_bibliographic
from .parse_extend import parse_extend
from .parse_fulltext import parse_fulltext


def _derive_kind(p: Patent) -> None:
    if p.pub_kind:
        p.kind = p.pub_kind
    elif p.pub_num_original and p.pub_num_original[-1].isalpha():
        p.kind = p.pub_num_original[-1]


def build_patents(root: Path, kinds: Sequence[str] = PARSED_KINDS) -> Dict[str, Patent]:
    """Parse the feed under ``root`` and return ``{ipph_pub_num: Patent}``."""
    groups: Dict[str, Dict[tuple, "object"]] = defaultdict(dict)
    for doc in iter_documents(root, kinds):
        groups[doc.ipph_pub_num][(doc.info.kind, doc.info.lang)] = doc

    patents: Dict[str, Patent] = {}
    for ipph, slot in groups.items():
        p = Patent(ipph_pub_num=ipph)
        source_paths: Dict[str, str] = {}

        def stage_of(*keys):
            for k in keys:
                if k in slot:
                    return slot[k].info.stage
            return None

        p.record_stage = stage_of(
            (BIBLIOGRAPHIC, "zh"), (FULLTEXT, "zh"), (EXTEND, "zh"),
            (BIBLIOGRAPHIC, "en"), (FULLTEXT, "en"), (EXTEND, "en"),
        )

        # --- bibliographic (zh = backbone) ---------------------------------
        bib_zh = slot.get((BIBLIOGRAPHIC, "zh"))
        if bib_zh is not None:
            b = parse_bibliographic(bib_zh.data, ipph, "zh")
            for k, v in b.scalars.items():
                setattr(p, k, v)
            p.title_zh = b.title
            p.abstract_zh = b.abstract
            p.parties.extend(b.parties)
            p.classifications.extend(b.classifications)
            p.citations.extend(b.citations)
            source_paths["bibliographic"] = bib_zh.source

        bib_en = slot.get((BIBLIOGRAPHIC, "en"))
        if bib_en is not None:
            be = parse_bibliographic(bib_en.data, ipph, "en")
            p.title_en = be.title
            p.abstract_en = be.abstract
            # fill identifiers from EN if zh was absent
            if bib_zh is None:
                for k, v in be.scalars.items():
                    setattr(p, k, v)
            source_paths["bibliographic_en"] = bib_en.source

        # --- extend (legal status + current owner) -------------------------
        ext_zh = slot.get((EXTEND, "zh"))
        if ext_zh is not None:
            e = parse_extend(ext_zh.data, ipph, "zh")
            p.current_legal_status_code = e.current_legal_status_code
            p.current_legal_status_label = e.current_legal_status_label
            p.simple_legal_status = e.simple_legal_status
            p.grant_length = e.grant_length
            p.authorized_claims_quantity = e.authorized_claims_quantity
            p.current_owner_name = e.owner_name
            p.current_owner_name_standard = e.owner_name_standard
            p.parties.extend(e.owners)
            source_paths["extend"] = ext_zh.source

        ext_en = slot.get((EXTEND, "en"))
        if ext_en is not None:
            ee = parse_extend(ext_en.data, ipph, "en")
            p.current_owner_name_en = ee.owner_name
            source_paths["extend_en"] = ext_en.source

        # --- fulltext (claims + description) -------------------------------
        ft_zh = slot.get((FULLTEXT, "zh"))
        if ft_zh is not None:
            f = parse_fulltext(ft_zh.data, ipph, "zh")
            p.claims.extend(f.claims)
            p.description_sections.extend(f.description_sections)
            p.claims_quantity = f.claims_quantity
            p.independent_quantity = f.independent_quantity
            source_paths["fulltext"] = ft_zh.source

        ft_en = slot.get((FULLTEXT, "en"))
        if ft_en is not None:
            fe = parse_fulltext(ft_en.data, ipph, "en")
            p.claims.extend(fe.claims)
            p.description_sections.extend(fe.description_sections)
            if p.claims_quantity is None:
                p.claims_quantity = fe.claims_quantity
                p.independent_quantity = fe.independent_quantity
            source_paths["fulltext_en"] = ft_en.source

        _derive_kind(p)
        p.source_paths = json.dumps(source_paths, ensure_ascii=False)
        patents[ipph] = p

    return patents
