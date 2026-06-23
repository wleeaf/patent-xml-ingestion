"""End-to-end: run the pipeline and validate the written outputs."""
from __future__ import annotations

import csv
import json

from cn_patent_parser.model import Claim, patent_scalar_fields
from cn_patent_parser.pipeline import run
import dataclasses


def test_run_writes_all_tables(feed_root, tmp_path):
    result = run(feed_root, tmp_path, formats=("csv", "jsonl"))

    assert len(result.patents) == 100
    for table in ("patents", "claims", "description_sections", "parties", "classifications", "citations"):
        f = tmp_path / f"{table}.csv"
        assert f.exists(), f"{table}.csv not written"
        assert result.counts[table] > 0

    assert (tmp_path / "patents.jsonl").exists()
    assert (tmp_path / "manifest.csv").exists()


def test_patents_csv_header_matches_model(feed_root, tmp_path):
    run(feed_root, tmp_path, formats=("csv",))
    with (tmp_path / "patents.csv").open(encoding="utf-8") as fh:
        header = next(csv.reader(fh))
    assert header == patent_scalar_fields()


def test_claims_csv_referential_integrity(feed_root, tmp_path):
    run(feed_root, tmp_path, formats=("csv",))
    pub_nums = {
        r["ipph_pub_num"]
        for r in csv.DictReader((tmp_path / "patents.csv").open(encoding="utf-8"))
    }
    claim_cols = {f.name for f in dataclasses.fields(Claim)}
    rows = list(csv.DictReader((tmp_path / "claims.csv").open(encoding="utf-8")))
    assert rows
    # header == model fields
    assert set(rows[0].keys()) == claim_cols
    # every claim points at a known patent
    orphans = {r["ipph_pub_num"] for r in rows} - pub_nums
    assert not orphans


def test_jsonl_roundtrips_and_is_utf8(feed_root, tmp_path):
    run(feed_root, tmp_path, formats=("jsonl",))
    lines = (tmp_path / "patents.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 100
    sample = json.loads(lines[0])
    assert sample["ipph_pub_num"]
    # nested child collections survive serialization
    assert "claims" in sample and isinstance(sample["claims"], list)


def test_no_empty_primary_keys(patents):
    assert all(k and p.ipph_pub_num == k for k, p in patents.items())
