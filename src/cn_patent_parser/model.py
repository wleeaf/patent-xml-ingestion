"""Canonical data model for parsed CN patent records.

These dataclasses are the *target* schema. Every parser produces (parts of)
these objects, the merge step assembles them per ``ipph_pub_num``, and the
writers serialize them to CSV / JSONL for PostgreSQL loading.

See ``docs/field_mapping.md`` for the source-XML -> target-field mapping and
``sql/schema.sql`` for the matching PostgreSQL DDL.
"""
from __future__ import annotations

from dataclasses import dataclass, field, fields
from typing import List, Optional

# Child-table column order is derived from dataclass field order, so keep the
# fields in the order you want them to appear in the CSV header.


@dataclass
class Claim:
    """One claim, in one language. ``parent_claim_no`` is resolved from the
    XML ``idRef`` attribute (the claim this one depends on)."""

    ipph_pub_num: str
    lang: str                       # zh | en
    claim_no: Optional[int]         # 1-based; parsed from number="0001"
    claim_id: Optional[str]         # raw XML id, e.g. cl0001
    subordination: Optional[str]    # independent | sub
    is_independent: Optional[bool]
    parent_claim_no: Optional[int]  # first resolved parent; None for independent
    depends_on_claims: Optional[str]  # all parents, comma-joined (multi-dependent)
    claim_type: Optional[str]       # product | method | product-method ...
    claim_text: Optional[str]


@dataclass
class DescriptionSection:
    """A named section of the description (full text), in one language."""

    ipph_pub_num: str
    lang: str
    section_type: str               # TechnicalField | BackgroundArt | Disclosure | ...
    seq: int
    paragraph_count: int
    text: Optional[str]


@dataclass
class Party:
    """An applicant, inventor, or current owner."""

    ipph_pub_num: str
    role: str                       # applicant | inventor | current_owner
    seq: int
    lang: str
    name_original: Optional[str]
    name_standard: Optional[str]
    org_type: Optional[str]         # IME (organisation) | INDI (individual) ...
    country: Optional[str]
    address_text: Optional[str]


@dataclass
class Classification:
    """An IPC classification symbol."""

    ipph_pub_num: str
    scheme: str                     # IPCR
    seq: int
    symbol: Optional[str]           # e.g. B60T15/02
    section: Optional[str]
    main_class: Optional[str]
    sub_class: Optional[str]
    main_group: Optional[str]
    sub_group: Optional[str]
    is_main: bool


@dataclass
class Citation:
    """A cited patent reference from the search report."""

    ipph_pub_num: str
    seq: int
    cited_pub_num: Optional[str]    # original dnum, e.g. CN219565059U
    cited_country: Optional[str]
    cited_number: Optional[str]
    cited_kind: Optional[str]
    cited_date: Optional[str]
    cited_name: Optional[str]
    category: Optional[str]         # X | Y | A | L ...
    relevant_claims: Optional[str]
    phase: Optional[str]            # search-report phase, e.g. SEA


@dataclass
class Patent:
    """The canonical, merged record for one patent document.

    Scalar fields map 1:1 to columns of the ``patents`` table; the trailing
    list fields are the child tables (one CSV each)."""

    ipph_pub_num: str
    record_stage: Optional[str] = None        # grant | publication
    kind: Optional[str] = None                 # B | A | U ...
    patent_type: Optional[str] = None
    simple_patent_type: Optional[str] = None
    original_language: Optional[str] = None

    pub_country: Optional[str] = None
    pub_number: Optional[str] = None
    pub_kind: Optional[str] = None
    pub_date: Optional[str] = None
    pub_num_original: Optional[str] = None     # e.g. CN116039598B
    pub_num_docdb: Optional[str] = None
    pub_num_epodoc: Optional[str] = None

    app_country: Optional[str] = None
    app_number: Optional[str] = None           # e.g. 202211523472.6
    app_date: Optional[str] = None
    app_num_ipph: Optional[str] = None

    title_zh: Optional[str] = None
    title_en: Optional[str] = None
    abstract_zh: Optional[str] = None
    abstract_en: Optional[str] = None

    ipc_main: Optional[str] = None
    ipc_all: Optional[str] = None
    gazette_number: Optional[str] = None

    claims_quantity: Optional[int] = None
    independent_quantity: Optional[int] = None
    authorized_claims_quantity: Optional[int] = None

    current_legal_status_code: Optional[str] = None
    current_legal_status_label: Optional[str] = None
    simple_legal_status: Optional[str] = None
    current_owner_name: Optional[str] = None
    current_owner_name_standard: Optional[str] = None
    current_owner_name_en: Optional[str] = None
    grant_length: Optional[str] = None

    related_pub_num: Optional[str] = None      # linked A<->B counterpart

    source_paths: Optional[str] = None         # JSON: dataset -> source file path

    # --- child collections (not columns of the patents table) ---
    claims: List[Claim] = field(default_factory=list)
    description_sections: List[DescriptionSection] = field(default_factory=list)
    parties: List[Party] = field(default_factory=list)
    classifications: List[Classification] = field(default_factory=list)
    citations: List[Citation] = field(default_factory=list)


# Names of the list fields above, used by the writers to separate scalar
# columns from child tables.
CHILD_FIELDS = ("claims", "description_sections", "parties", "classifications", "citations")


def patent_scalar_fields() -> List[str]:
    """Column names of the ``patents`` table, in declaration order."""
    return [f.name for f in fields(Patent) if f.name not in CHILD_FIELDS]
