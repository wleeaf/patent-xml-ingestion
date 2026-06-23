"""Classify a feed path into a dataset kind, language, and stage.

The feed lays out every delivery as::

    <root>/<DATASET_DIR>/<YYYYMMDD>/CREATE_*.ZIP
                                    /DOCUMENTS_LIST.XML
                                    /PACKAGES_LIST.XML

so for any ``CREATE_*.ZIP`` the dataset directory is the grandparent folder and
the delivery date is the parent folder. That makes classification a pure
filename operation, no XML peeking required.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

# dataset "kind" values used by the pipeline to pick a parser
BIBLIOGRAPHIC = "bibliographic"
EXTEND = "extend"
FULLTEXT = "fulltext"
DRAWING = "drawing"
FIGURE = "figure"
CITATION = "citation"
UNKNOWN = "unknown"

# kinds that the milestone parser turns into tables
PARSED_KINDS = (BIBLIOGRAPHIC, EXTEND, FULLTEXT)


@dataclass(frozen=True)
class DatasetInfo:
    dir_name: str            # e.g. BIBLIOGRAPHIC_EXTEND_INVENTION_GRANT_EN
    kind: str                # bibliographic | extend | fulltext | drawing | ...
    lang: str                # zh | en
    stage: Optional[str]     # grant | publication | None


def classify_dir(dir_name: str) -> DatasetInfo:
    """Classify a dataset directory name (case-insensitive)."""
    name = dir_name.upper()

    lang = "en" if name.endswith("_EN") else "zh"
    base = name[:-3] if lang == "en" else name

    if "GRANT" in base:
        stage: Optional[str] = "grant"
    elif "PUBLICATION" in base:
        stage = "publication"
    else:
        stage = None

    # Order matters: EXTEND and FIGURE are more specific than BIBLIOGRAPHIC.
    if base.startswith("RICH_CITATION") or "CITATION" in base:
        kind = CITATION
    elif base.startswith("DRAWING"):
        kind = DRAWING
    elif base.startswith("BIBLIOGRAPHIC_FIGURE"):
        kind = FIGURE
    elif base.startswith("BIBLIOGRAPHIC_EXTEND"):
        kind = EXTEND
    elif base.startswith("FULLTEXT"):
        kind = FULLTEXT
    elif base.startswith("BIBLIOGRAPHIC"):
        kind = BIBLIOGRAPHIC
    else:
        kind = UNKNOWN

    return DatasetInfo(dir_name=dir_name, kind=kind, lang=lang, stage=stage)


def classify_zip(zip_path: Path) -> DatasetInfo:
    """Classify a ``CREATE_*.ZIP`` from its location in the feed tree."""
    return classify_dir(zip_path.parent.parent.name)
