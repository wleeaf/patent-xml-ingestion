"""Ingestion layer: walk the feed tree and stream XML documents.

Responsibilities:
* discover every ``CREATE_*.ZIP`` under a root directory,
* classify each by dataset/language/stage,
* yield the contained per-document XML *without* extracting to disk,
* read the ``DOCUMENTS_LIST.XML`` manifests for cross-checking counts.

The outer ``SAMPLE.rar`` is expected to be already extracted (see
``scripts/extract_sample.sh``); everything below operates on the directory tree.
"""
from __future__ import annotations

import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator, List, Optional, Sequence

from .datasets import PARSED_KINDS, DatasetInfo, classify_dir, classify_zip
from .xmlutil import parse_bytes


@dataclass
class XmlDoc:
    """A single per-document XML payload pulled from a delivery zip."""

    ipph_pub_num: str        # join key, == XML filename stem
    info: DatasetInfo
    date: str                # delivery date folder, YYYYMMDD
    source: str              # "<zip name>:<entry>" for provenance
    data: bytes


@dataclass
class ManifestEntry:
    """One ``<DocList>`` row from a ``DOCUMENTS_LIST.XML`` manifest."""

    ipph_pub_num: Optional[str]
    app_num: Optional[str]
    app_date: Optional[str]
    pub_num: Optional[str]
    pub_date: Optional[str]
    path_name: Optional[str]
    dataset_dir: str
    date: str


def find_create_zips(root: Path) -> List[Path]:
    """All ``CREATE_*.ZIP`` delivery archives under ``root`` (case-insensitive)."""
    zips = set(root.rglob("CREATE_*.ZIP")) | set(root.rglob("CREATE_*.zip"))
    return sorted(zips)


def iter_documents(
    root: Path,
    kinds: Sequence[str] = PARSED_KINDS,
) -> Iterator[XmlDoc]:
    """Yield every per-document XML for the requested dataset kinds."""
    for zip_path in find_create_zips(root):
        info = classify_zip(zip_path)
        if kinds is not None and info.kind not in kinds:
            continue
        try:
            zf = zipfile.ZipFile(zip_path)
        except zipfile.BadZipFile:
            continue
        with zf:
            for name in zf.namelist():
                if not name.upper().endswith(".XML"):
                    continue
                yield XmlDoc(
                    ipph_pub_num=Path(name).stem,
                    info=info,
                    date=zip_path.parent.name,
                    source=f"{zip_path.name}:{name}",
                    data=zf.read(name),
                )


def iter_manifest(root: Path) -> Iterator[ManifestEntry]:
    """Yield manifest rows from every ``DOCUMENTS_LIST.XML`` under ``root``."""
    for ml in sorted(root.rglob("DOCUMENTS_LIST.XML")):
        info = classify_dir(ml.parent.parent.name)
        try:
            doc = parse_bytes(ml.read_bytes())
        except Exception:
            continue
        for dl in doc.xpath(".//DocList"):
            g = dl.get
            yield ManifestEntry(
                ipph_pub_num=g("ipphPubNum"),
                app_num=g("appNum"),
                app_date=g("appDate"),
                pub_num=g("pubNum"),
                pub_date=g("pubDate"),
                path_name=g("pathName"),
                dataset_dir=info.dir_name,
                date=ml.parent.name,
            )
