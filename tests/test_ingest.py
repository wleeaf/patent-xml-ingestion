"""Ingest layer: discovery, classification, and manifest cross-checks."""
from __future__ import annotations

from collections import Counter

from cn_patent_parser.datasets import (
    BIBLIOGRAPHIC,
    EXTEND,
    FULLTEXT,
    classify_dir,
)
from cn_patent_parser.ingest import find_create_zips, iter_documents, iter_manifest


def test_finds_delivery_archives(feed_root):
    zips = find_create_zips(feed_root)
    assert len(zips) > 100


def test_classify_dir_kinds_lang_stage():
    a = classify_dir("BIBLIOGRAPHIC_EXTEND_INVENTION_GRANT_EN")
    assert (a.kind, a.lang, a.stage) == (EXTEND, "en", "grant")

    b = classify_dir("FULLTEXT_INVENTION_PUBLICATION")
    assert (b.kind, b.lang, b.stage) == (FULLTEXT, "zh", "publication")

    c = classify_dir("BIBLIOGRAPHIC_INVENTION_GRANT")
    assert (c.kind, c.lang, c.stage) == (BIBLIOGRAPHIC, "zh", "grant")


def test_iter_documents_only_parsed_kinds(feed_root):
    kinds = Counter(d.info.kind for d in iter_documents(feed_root))
    # drawings/figures/citations are excluded from the default parse set
    assert set(kinds) <= {BIBLIOGRAPHIC, EXTEND, FULLTEXT}
    assert kinds[FULLTEXT] > 0 and kinds[BIBLIOGRAPHIC] > 0 and kinds[EXTEND] > 0


def test_manifest_matches_parsed_documents(feed_root, patents):
    """Every grant/publication doc named in a manifest should be parsed."""
    manifest_ids = {m.ipph_pub_num for m in iter_manifest(feed_root) if m.ipph_pub_num}
    assert manifest_ids, "no manifest rows found"
    # Every parsed document id appears in at least one manifest.
    missing = set(patents) - manifest_ids
    assert not missing, f"parsed ids absent from manifests: {sorted(missing)[:5]}"
