# Source-to-target field mapping

How each target column is derived from the source XML. Source paths are
relative to the document root unless noted. The feed is WIPO ST.36-style XML
(producer `ipph`, schema `V2.1.0`); elements are in no namespace.

Datasets used:

| Dataset dir | Role |
|---|---|
| `BIBLIOGRAPHIC_INVENTION_{GRANT,PUBLICATION}` | bibliographic backbone (zh) |
| `BIBLIOGRAPHIC_..._EN` | translated title / abstract |
| `BIBLIOGRAPHIC_EXTEND_...` | legal status, current owner, grant term |
| `FULLTEXT_INVENTION_...` | claims + description (zh) |
| `FULLTEXT_..._EN` | claims + description (en) |

The join key across all of them is **`ipph_pub_num`** = the per-document folder
and XML filename (e.g. `CN2026116039598B`), also present in manifests as
`DOCUMENTS_LIST.XML/@ipphPubNum`.

> Not parsed in this milestone (present in the feed, out of scope): `DRAWING_*`
> and `BIBLIOGRAPHIC_FIGURE_*` (GIF images) and `RICH_CITATION` (separate bulk
> citation file). Cited references are still captured from the bibliographic
> `ReferencesCited` block.

---

## Table: `patents`

| Column | Source (dataset / XPath) |
|---|---|
| `ipph_pub_num` | XML filename stem / `DOCUMENTS_LIST.XML/@ipphPubNum` |
| `record_stage` | dataset directory (`GRANT` -> grant, `PUBLICATION` -> publication) |
| `kind` | `pub_kind` (`PublicationInfo[@dataFormat=original]/DocumentID/Kind`) |
| `patent_type` | bib `.//PatentType` |
| `simple_patent_type` | bib `.//SimplePatentType` |
| `original_language` | bib `.//OriginalApplicationLanguage` |
| `pub_country` / `pub_number` / `pub_kind` / `pub_date` | bib `PublicationInfo[@dataFormat="original"]/DocumentID/{Country,Number,Kind,Date}` |
| `pub_num_original` | `PublicationInfo[@dataFormat="original"]/DocumentID/@dnum` |
| `pub_num_docdb` | `PublicationInfo[@dataFormat="docdb"]/DocumentID/@dnum` |
| `pub_num_epodoc` | `PublicationInfo[@dataFormat="epodoc"]/DocumentID/@dnum` |
| `app_country` / `app_number` / `app_date` | `ApplicationInfo[@dataFormat="original"]/DocumentID/{Country,Number,Date}` |
| `app_num_ipph` | `ApplicationInfo[@dataFormat="ipph"]/DocumentID/@dnum` |
| `title_zh` | bib (zh) `.//Title` |
| `title_en` | bib (en) `.//Title` |
| `abstract_zh` | bib (zh) `.//Abstract` (all paragraph text) |
| `abstract_en` | bib (en) `.//Abstract` |
| `ipc_main` | `ClassificationIPCR[@sequence="1"]/Text` |
| `ipc_all` | all `ClassificationIPCR/Text`, `;`-joined |
| `gazette_number` | bib `.//GazetteReference/GazetteNumber` |
| `claims_quantity` | fulltext `Claims/@claimsQuantity` |
| `independent_quantity` | fulltext `Claims/@independentQuantity` |
| `authorized_claims_quantity` | extend `.//AuthorizedClaimsQuantity` |
| `current_legal_status_code` | extend `.//CurrentLegalStatus` (text) |
| `current_legal_status_label` | extend `.//CurrentLegalStatus/@legalStatus` |
| `simple_legal_status` | extend `.//SimpleLegalStatus` |
| `current_owner_name` | extend `FirstCurrentOwner/Name[@dataFormat="original"]` |
| `current_owner_name_standard` | extend `FirstCurrentOwner/Name[@dataFormat="standard"]` |
| `current_owner_name_en` | extend (en) `FirstCurrentOwner/Name` |
| `grant_length` | extend `.//GrantTerm/GrantLength` |
| `related_pub_num` | bib `.//RelatedPublicationDoc//DocumentInfo[@dataFormat="original"]/DocumentID/@dnum` |
| `source_paths` | provenance: dataset -> `<zip>:<entry>` (JSON) |

## Table: `claims`  (fulltext, one row per claim per language)

| Column | Source |
|---|---|
| `ipph_pub_num` | parent document id |
| `lang` | `zh` from `FULLTEXT_*`, `en` from `FULLTEXT_*_EN` |
| `claim_no` | `Claim/@number` (`"0001"` -> 1) |
| `claim_id` | `Claim/@id` (e.g. `cl0001`) |
| `subordination` | `Claim/@subordination` (`independent` \| `sub`) |
| `is_independent` | `subordination == "independent"` |
| `parent_claim_no` | first id in `Claim/@idRef`, resolved to a claim number |
| `depends_on_claims` | **all** ids in `Claim/@idRef` (e.g. `cl0001;cl0002`) resolved and comma-joined -> `1,2` (multi-dependent claims) |
| `claim_type` | `Claims/@claimType` |
| `claim_text` | `Claim/ClaimText` (multiple paragraphs joined with `\n`) |

## Table: `description_sections`  (fulltext)

| Column | Source |
|---|---|
| `ipph_pub_num` | parent document id |
| `lang` | zh / en |
| `section_type` | element name under `Description` (`TechnicalField`, `BackgroundArt`, `Disclosure`, `DrawingsDescription`, `InventionMode`, ...) |
| `seq` | order within the description |
| `paragraph_count` | count of `.//Paragraph` |
| `text` | paragraph text joined with `\n\n` |

## Table: `parties`  (bibliographic + extend)

| Column | Source |
|---|---|
| `role` | `applicant` (`Applicants/Applicant`), `inventor` (`Inventors/Inventor`), `current_owner` (extend `CurrentOwners/Owner`) |
| `seq` | order within role |
| `name_original` | `Name[@dataFormat="original"]` (or first `Name`) |
| `name_standard` | `Name[@dataFormat="standard"]` |
| `org_type` | `@organizationType` (e.g. `IME`) |
| `country` | `.//Address/Country` |
| `address_text` | `.//Address/Text` |

## Table: `classifications`  (bibliographic)

| Column | Source |
|---|---|
| `scheme` | `IPCR` |
| `seq` | `ClassificationIPCR/@sequence` |
| `symbol` | `ClassificationIPCR/Text` |
| `section` / `main_class` / `sub_class` / `main_group` / `sub_group` | corresponding child elements |
| `is_main` | `sequence == 1` |

## Table: `citations`  (bibliographic `ReferencesCited`)

| Column | Source |
|---|---|
| `seq` | `Citation` order |
| `cited_pub_num` | `PatentCitation//DocumentInfo[@dataFormat="original"]/DocumentID/@dnum` |
| `cited_country` / `cited_number` / `cited_kind` / `cited_date` / `cited_name` | that `DocumentID`'s children |
| `category` | `.//ReferenceDocCategory` |
| `relevant_claims` | `.//RelevantClaims` |
| `phase` | `Citation/@srepPhase` |
