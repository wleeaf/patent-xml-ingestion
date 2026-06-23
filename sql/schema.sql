-- PostgreSQL schema for the CN patent parser outputs.
-- One table per output CSV. Child tables use a surrogate key and reference
-- patents(ipph_pub_num). Date fields are kept as TEXT (raw YYYYMMDD from the
-- feed) to stay robust to partial/again malformed dates; cast in a view if you
-- need real DATEs (example at the bottom).
--
-- Load order matters (patents first, because of the foreign keys).

BEGIN;

DROP TABLE IF EXISTS citations, classifications, parties,
    description_sections, claims, patents CASCADE;

-- ---------------------------------------------------------------------------
CREATE TABLE patents (
    ipph_pub_num                TEXT PRIMARY KEY,   -- canonical id (CN2026116039598B)
    record_stage                TEXT,               -- grant | publication
    kind                        TEXT,               -- B | A | U ...
    patent_type                 TEXT,
    simple_patent_type          TEXT,
    original_language           TEXT,
    pub_country                 TEXT,
    pub_number                  TEXT,
    pub_kind                    TEXT,
    pub_date                    TEXT,               -- YYYYMMDD
    pub_num_original            TEXT,               -- CN116039598B
    pub_num_docdb               TEXT,
    pub_num_epodoc              TEXT,
    app_country                 TEXT,
    app_number                  TEXT,               -- 202211523472.6
    app_date                    TEXT,               -- YYYYMMDD
    app_num_ipph                TEXT,
    title_zh                    TEXT,
    title_en                    TEXT,
    abstract_zh                 TEXT,
    abstract_en                 TEXT,
    ipc_main                    TEXT,               -- B60T15/02
    ipc_all                     TEXT,               -- ; separated
    gazette_number              TEXT,
    claims_quantity             INTEGER,
    independent_quantity        INTEGER,
    authorized_claims_quantity  INTEGER,
    current_legal_status_code   TEXT,
    current_legal_status_label  TEXT,               -- Granted, ...
    simple_legal_status         TEXT,
    current_owner_name          TEXT,
    current_owner_name_standard TEXT,
    current_owner_name_en       TEXT,
    grant_length                TEXT,
    related_pub_num             TEXT,               -- linked A<->B counterpart
    source_paths                JSONB
);

-- ---------------------------------------------------------------------------
CREATE TABLE claims (
    id                BIGSERIAL PRIMARY KEY,
    ipph_pub_num      TEXT NOT NULL REFERENCES patents(ipph_pub_num),
    lang              TEXT NOT NULL,                -- zh | en
    claim_no          INTEGER,
    claim_id          TEXT,                         -- raw XML id (cl0001)
    subordination     TEXT,                         -- independent | sub
    is_independent    BOOLEAN,
    parent_claim_no   INTEGER,                      -- first parent
    depends_on_claims TEXT,                         -- all parents, comma-joined
    claim_type        TEXT,
    claim_text        TEXT
);
CREATE INDEX idx_claims_pub ON claims (ipph_pub_num, lang, claim_no);

-- ---------------------------------------------------------------------------
CREATE TABLE description_sections (
    id              BIGSERIAL PRIMARY KEY,
    ipph_pub_num    TEXT NOT NULL REFERENCES patents(ipph_pub_num),
    lang            TEXT NOT NULL,
    section_type    TEXT,                           -- TechnicalField, Disclosure ...
    seq             INTEGER,
    paragraph_count INTEGER,
    text            TEXT
);
CREATE INDEX idx_desc_pub ON description_sections (ipph_pub_num, lang);

-- ---------------------------------------------------------------------------
CREATE TABLE parties (
    id             BIGSERIAL PRIMARY KEY,
    ipph_pub_num   TEXT NOT NULL REFERENCES patents(ipph_pub_num),
    role           TEXT,                            -- applicant | inventor | current_owner
    seq            INTEGER,
    lang           TEXT,
    name_original  TEXT,
    name_standard  TEXT,
    org_type       TEXT,
    country        TEXT,
    address_text   TEXT
);
CREATE INDEX idx_parties_pub ON parties (ipph_pub_num, role);

-- ---------------------------------------------------------------------------
CREATE TABLE classifications (
    id           BIGSERIAL PRIMARY KEY,
    ipph_pub_num TEXT NOT NULL REFERENCES patents(ipph_pub_num),
    scheme       TEXT,                              -- IPCR
    seq          INTEGER,
    symbol       TEXT,                              -- B60T15/02
    section      TEXT,
    main_class   TEXT,
    sub_class    TEXT,
    main_group   TEXT,
    sub_group    TEXT,
    is_main      BOOLEAN
);
CREATE INDEX idx_class_pub ON classifications (ipph_pub_num);
CREATE INDEX idx_class_symbol ON classifications (symbol);

-- ---------------------------------------------------------------------------
CREATE TABLE citations (
    id              BIGSERIAL PRIMARY KEY,
    ipph_pub_num    TEXT NOT NULL REFERENCES patents(ipph_pub_num),
    seq             INTEGER,
    cited_pub_num   TEXT,
    cited_country   TEXT,
    cited_number    TEXT,
    cited_kind      TEXT,
    cited_date      TEXT,
    cited_name      TEXT,
    category        TEXT,                           -- X | Y | A | L ...
    relevant_claims TEXT,
    phase           TEXT
);
CREATE INDEX idx_cite_pub ON citations (ipph_pub_num);

COMMIT;

-- ===========================================================================
-- Bulk load (run from psql in the directory holding the CSVs).
-- \copy reads client-side files; NULL '' maps empty fields to SQL NULL.
-- Child COPYs list columns explicitly so the BIGSERIAL id is auto-generated.
-- ===========================================================================
-- \copy patents FROM 'patents.csv' WITH (FORMAT csv, HEADER true, NULL '');
-- \copy claims (ipph_pub_num,lang,claim_no,claim_id,subordination,is_independent,parent_claim_no,depends_on_claims,claim_type,claim_text) FROM 'claims.csv' WITH (FORMAT csv, HEADER true, NULL '');
-- \copy description_sections (ipph_pub_num,lang,section_type,seq,paragraph_count,text) FROM 'description_sections.csv' WITH (FORMAT csv, HEADER true, NULL '');
-- \copy parties (ipph_pub_num,role,seq,lang,name_original,name_standard,org_type,country,address_text) FROM 'parties.csv' WITH (FORMAT csv, HEADER true, NULL '');
-- \copy classifications (ipph_pub_num,scheme,seq,symbol,section,main_class,sub_class,main_group,sub_group,is_main) FROM 'classifications.csv' WITH (FORMAT csv, HEADER true, NULL '');
-- \copy citations (ipph_pub_num,seq,cited_pub_num,cited_country,cited_number,cited_kind,cited_date,cited_name,category,relevant_claims,phase) FROM 'citations.csv' WITH (FORMAT csv, HEADER true, NULL '');

-- Optional typed view: parse YYYYMMDD strings into real dates.
-- CREATE VIEW patents_typed AS
--   SELECT p.*,
--          to_date(NULLIF(pub_date,''), 'YYYYMMDD') AS pub_date_d,
--          to_date(NULLIF(app_date,''), 'YYYYMMDD') AS app_date_d
--   FROM patents p;
