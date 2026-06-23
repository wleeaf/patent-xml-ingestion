# CN Patent Feed Parser (fixed-scope milestone)

A clean, testable ingestion pipeline that parses a Chinese-patent XML delivery
feed (bibliographic, legal/owner, and full-text datasets) into structured,
PostgreSQL-ready tables.

This is **milestone 1**: parse the provided sample and emit structured outputs +
a documented field mapping + tests. It is intentionally bounded (no dashboard,
no deployment, no translation work).

## What it extracts

Per patent document:

- **Identifiers** - publication & application numbers (original / ipph / docdb /
  epodoc forms), kind, dates, gazette number.
- **Claims** - full text, claim number, `independent`/`dependent` indicator, and
  the resolved dependency graph **including multi-dependent claims** (`idRef`
  like `cl0001;cl0002` -> `depends_on_claims = "1,2"`). Chinese and English.
- **Description sections** - TechnicalField, BackgroundArt, Disclosure,
  DrawingsDescription, InventionMode (zh + en).
- **Bibliographic metadata** - title (zh/en), abstract (zh/en), IPC
  classifications, applicants, inventors, addresses.
- **Legal / current-owner metadata** - current legal status, simple legal
  status, current owner, grant term, authorized claim count.
- **Citations** - cited patent references from the search report.
- **Grant <-> publication linkage** via `related_pub_num`.

Output: one CSV per table (`patents`, `claims`, `description_sections`,
`parties`, `classifications`, `citations`), a nested `patents.jsonl`, and a
`manifest.csv` cross-check. See [`docs/field_mapping.md`](docs/field_mapping.md)
for the source-to-target mapping and [`sql/schema.sql`](sql/schema.sql) for the
PostgreSQL DDL + `\copy` commands.

## The feed layout

```
<root>/<DATASET>/<YYYYMMDD>/CREATE_*.ZIP        <- per-document XML, zipped
                           /DOCUMENTS_LIST.XML   <- manifest (ids, counts)
                           /PACKAGES_LIST.XML     <- md5 + volume
```

Datasets come in `GRANT` / `PUBLICATION` and `zh` / `_EN` variants. The parser
keys everything on `ipph_pub_num` (the per-document folder/file name) and merges
the variants into one record.

## Setup

Requires Python 3.9+.

```bash
# 1. install (editable) + dependencies
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"          # or: pip install -r requirements.txt

# 2. extract the provided sample into ./data
bash scripts/extract_sample.sh   # needs unrar, 7z, or bsdtar
```

## Run

```bash
# summarise what datasets are present
cn-patent-parser inspect --input data

# parse the feed -> ./output (CSV + JSONL)
cn-patent-parser parse --input data --out output
```

Without installing, run the module directly:

```bash
PYTHONPATH=src python3 -m cn_patent_parser parse --input data --out output
```

Expected on the provided sample: **100 patent documents** ->
`patents` 100, `claims` ~2014 (zh+en), `description_sections` ~1202,
`parties` ~659, `classifications` ~444, `citations` ~100.

## Load into PostgreSQL

```bash
psql -d patents -f sql/schema.sql
cd output
psql -d patents -c "\copy patents FROM 'patents.csv' WITH (FORMAT csv, HEADER true, NULL '')"
# ...remaining \copy commands are listed at the bottom of sql/schema.sql
```

## Tests

```bash
pytest -q
```

The suite parses the real sample and asserts exact, hand-verified values
(identifiers, bilingual titles, IPC, claim dependency chains incl.
multi-dependent claims, legal status, owner) plus structural invariants
(manifest cross-check, CSV headers match the model, referential integrity,
JSONL round-trip). If `./data` is missing, tests skip with instructions.

## Project layout

```
src/cn_patent_parser/
  ingest.py            walk the feed tree, read manifests, stream zipped XML
  datasets.py          classify a path -> (kind, lang, stage)
  parse_bibliographic.py   identifiers, title, abstract, IPC, parties, citations
  parse_extend.py          legal status, current owner, grant term
  parse_fulltext.py        claims (+ dependency graph) and description sections
  partyutil.py         shared applicant/inventor/owner extraction
  model.py             canonical dataclasses == target tables
  merge.py             assemble one Patent per ipph_pub_num
  writers.py           CSV + JSONL output
  pipeline.py          end-to-end orchestration
  cli.py               `parse` / `inspect` commands
docs/field_mapping.md  source-to-target mapping
sql/schema.sql         PostgreSQL DDL + load commands
tests/                 pytest suite (runs against the sample)
```

## Scope notes / possible follow-ons

- Drawings (`DRAWING_*`, GIF), figure-bibliographic, and the bulk
  `RICH_CITATION` file are present in the feed but out of scope for this
  milestone (cited refs are still captured from the bibliographic data).
- Dates are emitted as raw `YYYYMMDD` text for safe loading; a typed view is
  sketched in `sql/schema.sql`.
- Designed to extend to the mentioned follow-ons (Korean PDF, Japanese bulk XML,
  direct PostgreSQL writes, translation pipeline) without reworking the core.
