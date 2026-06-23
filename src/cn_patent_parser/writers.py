"""Serialize canonical :class:`Patent` records to PostgreSQL-ready outputs.

Two formats:
* **CSV** (one file per table) - load with ``\\copy``/``COPY ... FORMAT csv``.
  Booleans are written as ``true``/``false`` and ``None`` as an empty field
  (treated as SQL NULL by ``COPY ... WITH (NULL '')``).
* **JSONL** - one nested JSON object per patent, handy for review/debugging and
  for loading into a ``jsonb`` staging column.

Column order matches ``sql/schema.sql`` and ``docs/field_mapping.md``.
"""
from __future__ import annotations

import csv
import dataclasses
import json
from pathlib import Path
from typing import Dict, Iterable, List

from .ingest import iter_manifest
from .model import (
    Citation,
    Claim,
    Classification,
    DescriptionSection,
    Party,
    Patent,
    patent_scalar_fields,
)

# child table name -> (dataclass, attribute on Patent holding the list)
CHILD_TABLES = {
    "claims": (Claim, "claims"),
    "description_sections": (DescriptionSection, "description_sections"),
    "parties": (Party, "parties"),
    "classifications": (Classification, "classifications"),
    "citations": (Citation, "citations"),
}


def _cell(value) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def _write_table(path: Path, header: List[str], rows: Iterable[List]) -> int:
    n = 0
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        for row in rows:
            w.writerow([_cell(v) for v in row])
            n += 1
    return n


def write_csv(patents: Dict[str, Patent], outdir: Path) -> Dict[str, int]:
    """Write ``patents.csv`` plus one CSV per child table. Returns row counts."""
    outdir.mkdir(parents=True, exist_ok=True)
    counts: Dict[str, int] = {}

    scalar_cols = patent_scalar_fields()
    counts["patents"] = _write_table(
        outdir / "patents.csv",
        scalar_cols,
        ([getattr(p, c) for c in scalar_cols] for p in patents.values()),
    )

    for table, (klass, attr) in CHILD_TABLES.items():
        cols = [f.name for f in dataclasses.fields(klass)]
        rows = (
            [getattr(item, c) for c in cols]
            for p in patents.values()
            for item in getattr(p, attr)
        )
        counts[table] = _write_table(outdir / f"{table}.csv", cols, rows)

    return counts


def write_jsonl(patents: Dict[str, Patent], outdir: Path) -> int:
    """Write one nested JSON object per patent to ``patents.jsonl``."""
    outdir.mkdir(parents=True, exist_ok=True)
    path = outdir / "patents.jsonl"
    n = 0
    with path.open("w", encoding="utf-8") as fh:
        for p in patents.values():
            fh.write(json.dumps(dataclasses.asdict(p), ensure_ascii=False))
            fh.write("\n")
            n += 1
    return n


def write_manifest_csv(root: Path, outdir: Path) -> int:
    """Dump the delivery manifests (``DOCUMENTS_LIST.XML``) for cross-checking."""
    outdir.mkdir(parents=True, exist_ok=True)
    cols = ["dataset_dir", "date", "ipph_pub_num", "app_num", "app_date", "pub_num", "pub_date", "path_name"]
    rows = (
        [m.dataset_dir, m.date, m.ipph_pub_num, m.app_num, m.app_date, m.pub_num, m.pub_date, m.path_name]
        for m in iter_manifest(root)
    )
    return _write_table(outdir / "manifest.csv", cols, rows)
