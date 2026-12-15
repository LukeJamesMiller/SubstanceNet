# SubstanceNet — Parquet master, provenance companion, and snapshot release handoff

> **Current operating context — December 15, 2026:** [AGENTS.md](../AGENTS.md) is the concise current contract; [OVERRIDES.md](../OVERRIDES.md#current-owner-directions) records owner directions and the existing budget epoch. This handoff preserves substantive representation, scientific, provenance and release requirements. Its starting-state descriptions and implementation sequence predate the existing conversion output and are historical. The one-time `parquet-master-v1` initialization has already happened; preserve its spending. Use [STATUS.md](../STATUS.md) for the current checkpoint and [MASTER.md](../MASTER.md) for current operations. Retrieve relevant sections as needed rather than adding the full handoff to every model request.

Prepared December 14, 2026. This is the implementation handoff for the next stage. It records the owner’s decisions and the current evidence. The Parquet master and public release described below have not yet been built.

> **Owner clarification, December 15:** Collection and census are completed evidence. Reuse their source-document identities, file/table links, schemas and recorded lineage. The immediate product is source-native Parquet and a sibling row-to-source-document map. Unknown original/derived labels or missing upstream recipe detail remain metadata; they do not require repeating collection/census or block literal conversion of identified retained inputs. The supervisor owns shared implementation fixes, resource/model escalation, deterministic worker deployment and GitHub commits. Approximate file processing progress is sufficient. The packaging requirements below apply to the later upload-ready release, not admission of ordinary conversion work.

## 1. Objective and decisions already made

Build the primary data interface for later SubstanceNet dataset builders from the closed first-2025-12 collection. Deliver a Parquet master, an indexed provenance companion, and an upload-ready collection containing the original snapshot, master, provenance, and conversion code.

The master must preserve the information needed to choose sources, variables, observation periods, temporal resolution, geographic units and vintages, missing-value policies, and conversion methods later. A convenient common layout must not silently settle those scientific decisions.

### Owner decisions confirmed in this conversation

| Decision | Binding direction |
|---|---|
| Coverage | Include all usable structured collected data in Parquet. Implement missing readers. Document concrete exceptions; the census’s current reader support is not the final scope. |
| Direct provenance | Each directly converted record and field must remain traceable to its original artifact, native table/section, and record/field locator. |
| Existing aggregates | Exact input files/tables and the recorded transformation are sufficient. Do not build enormous raw-row contribution tables solely to satisfy provenance. |
| Companion organization | One manifest entry point may refer to a collection of indexed companion tables. A single giant provenance file is not required. |
| Release organization | Originals, master, provenance, and conversion code belong to one linked release collection. Physical division across files or repository records is acceptable. |
| Scientific decisions | Preserve source distinctions. Later builders make explicit choices about inclusion, time, geography, missingness, attribution, and conversion. |
| Efficiency | Use paid agent reasoning where it resolves concrete engineering problems. Routine parsing, copying, checksumming, packaging, and bookkeeping should be deterministic. Avoid repeated whole-source checks, byte-for-byte reconstruction campaigns, and historical-version comparisons. |
| Execution | Use parallel work under measured RAM, CPU, and disk admission. Preserve the spending ledger and current controls. |

These answers are settled. Do not ask the owner to reconfirm them.

### Meaning of “lossless”

The master preserves source values, distinctions, identifiers, qualifications, and interpretation metadata. The archive preserves the original bytes. Parquet does not need to reproduce a workbook’s formatting or a CSV file’s quoting byte for byte. A user must be able to locate the exact archived source when those original details matter.

An existing derived table is a derived product even when it was collected before this stage. Its lineage must identify the original inputs and operation; it must not be relabeled as a publisher-native observation.

## 2. Verified starting state

### Repository, collection, and cleanup

| Item | Verified value |
|---|---|
| Repository | LukeJamesMiller/SubstanceNet |
| Evidence revision for this handoff | 6dd302787fbf6995ac15d32c2b5fc8e37192d8e3 |
| Closed collection | first-2025-12 |
| Collection closeout | December 12, 2026, 16:51:43 UTC |
| Census run | 20261213T174700Z-census-936e0976 |
| Census state | complete_with_limitations; stages A–F complete |
| Cleanup task | 44f47fb56c17eb047092 |
| Cleanup result | Complete, step 5/5, at December 14, 2026, 21:36:54 UTC |
| Cleanup inventory | 179,256 files; 241,635,449,632 logical bytes |
| Verified off-host | All 179,256 inventoried files |
| Local copies deleted | 179,096 files; 241,628,981,893 logical bytes |
| Required files retained | 160 files; 6,467,739 bytes |
| Remaining / held | 0 / 0 |
| Staging alias | Accounted for as an alias of /mnt/substancenet_data/substancenet-release-staging |

The published cleanup audit now confirms completion. Earlier handoffs that describe 115 held files or an unconfirmed cleanup run are superseded. Do not restart cleanup, collection, or the completed census. Sources: [R1](https://github.com/LukeJamesMiller/SubstanceNet/blob/6dd302787fbf6995ac15d32c2b5fc8e37192d8e3/STORAGE_CLEANUP_PROGRESS.md), [R2](https://github.com/LukeJamesMiller/SubstanceNet/blob/6dd302787fbf6995ac15d32c2b5fc8e37192d8e3/collection_records/execution/collection-closeout.json), [R3](https://github.com/LukeJamesMiller/SubstanceNet/tree/6dd302787fbf6995ac15d32c2b5fc8e37192d8e3/storage/cleanup/44f47fb56c17eb047092).

The snapshot’s December 2025 label identifies its intended observation cutoff. Acquisition occurred later. Observation period, publisher release date, capture date, and retrieval date are separate facts. Retain legitimately collected predecessor/reference material and the full acquired originals; do not introduce a new date filter while building this master.

### What the census actually established

The closed source list has 55 selected sources: 15 Complete, 39 Complete with limitations, and one Excluded from first version. Row 26, NPPES, is the excluded source. Keep its disposition and evidence in the release catalog; do not imply that it contains study-period observations.

| Census quantity | Count |
|---|---:|
| Sources assessed | 55 |
| Data-bearing sources | 54 |
| Asset records | 66,605 |
| Distinct storage objects | 64,379 |
| Location records | 66,608 |
| Native table/partition records | 120,794 |
| Schemas | 6,056 |
| Source-qualified fields | 245,467 |
| Product groupings | 32,546 |
| Relationship records | 2,799 |
| Completed measurement groups | 537 |
| Key-domain records | 0 |
| Coverage-comparison records | 0 |

These are inventory counts, not a count of unique scientific observations or independent variables. Product groupings can be heuristic. Some worksheet counts include titles and headers. Generic field names, candidate headers, inferred grains, and suggested keys are not validated scientific metadata. Sources: [R2](https://github.com/LukeJamesMiller/SubstanceNet/blob/6dd302787fbf6995ac15d32c2b5fc8e37192d8e3/collection_records/execution/collection-closeout.json), [R4](https://github.com/LukeJamesMiller/SubstanceNet/blob/6dd302787fbf6995ac15d32c2b5fc8e37192d8e3/census/first-2025-12/MANIFEST.json), [R5](https://github.com/LukeJamesMiller/SubstanceNet/blob/6dd302787fbf6995ac15d32c2b5fc8e37192d8e3/census/first-2025-12/SOURCE_SUMMARY.csv), [R6](https://github.com/LukeJamesMiller/SubstanceNet/blob/6dd302787fbf6995ac15d32c2b5fc8e37192d8e3/census/first-2025-12/REPORT.md).

The census manifest’s master_constructed=false and cleanup_executed=false are historical census-time flags. The later cleanup audit governs cleanup status. The master remains unconstructed.

### Restore inputs from preservation evidence

The droplet is no longer the authoritative collection of original payload paths. Some catalog paths identify files that cleanup intentionally removed.

Use the final cleanup AUDIT.json and its listed restoration/disposition shards to resolve exact preserved content. Resolve an asset through its existing object/hash and receipt to Git, Release assets, ordered split parts, Drive objects, or an archive member. Do not assume that restoring Git HEAD recovers a different edited worktree version preserved by cleanup.

Working environment:

| Setting | Value |
|---|---|
| Droplet user / host | substancenet / substancenet-agent |
| Repository | /home/substancenet/SubstanceNet |
| Runtime | /home/substancenet/substancenet-runtime |
| Python | /home/substancenet/substancenet-runtime/.venv/bin/python |
| Production volume | /mnt/substancenet_data |
| Private runtime state | /home/substancenet/.substancenet-runtime/e9ec1268e482f85d |
| Existing Drive remote | substancenet_drive |
| Approved Drive root | 1bvZm4DISzN42ZxqBFVIiuROpzLsU6NMi |
| Available machine basis | 4 effective CPU cores; approximately 8 GB RAM, subject to current measurements |

Read existing credentials locally through the established runtime/rclone configuration. Credentials are not part of the handoff, master, companion, code, or public package.

## 3. Scope of this stage

### Build now

- An explicit manifest of the exact collected artifacts and source occurrences included in the release.
- Readers for all usable structured inputs, including formats left native-only during census.
- Source-native Parquet representations and a documented schema for every table family.
- A provenance companion with one manifest entry point and efficient table/record/field lookup.
- Source dictionaries, missing-code definitions, temporal/geographic metadata, and coverage/exception records.
- A small read-only access layer that proves later builders can select data and inspect provenance.
- A reproducible conversion/build specification and focused validation report.
- A complete, portable, upload-ready linked release package.

### Preserve for later dataset builders

The later SubstanceNet class chooses sources, measures, observation windows, output time steps, target geographic definitions, source precedence, imputation/substitution, normalization, and graph construction. This stage supplies the data and metadata those choices require.

Do not build a single county-month or county-year analytical panel as the master. Native state, ZIP, ZCTA, agency, facility, point, county-pair, rolling-window, and pooled-estimate data remain available at their native grain.

Existing approved derivatives, including LEHD county-flow tables, remain available alongside their original inputs. They do not authorize additional silent aggregation.

The present deliverable is a handoff. The implementation stage should prepare a complete package and reviewable deposit metadata. Public publication, account access, creator metadata, and the license for SubstanceNet-authored work are addressed when that concrete release is ready.

## 4. Authoritative inputs and inventory rules

### Pin and read manifests explicitly

Start from these repository files at the pinned evidence revision:

| Input | Purpose |
|---|---|
| collection_records/execution/collection-closeout.json | Closed collection dispositions |
| protocols/dataset_specification.md | Scientific requirements and fixed source identities |
| protocols/standing_rules.md | Current rules for data integrity, parameters, and ordinary validation |
| QUESTIONS.md and docs/history/pre-census-20261212/QUESTIONS.md | Existing owner rulings and source conditions |
| census/first-2025-12/MANIFEST.json | Authoritative active census catalogs |
| census/first-2025-12/SOURCE_SUMMARY.csv | Per-source structures, coverage, and limitations |
| census/first-2025-12/STORAGE.json | Storage evidence and conditional representation estimates |
| storage/cleanup/44f47fb56c17eb047092/AUDIT.json | Published restoration/disposition index |
| Source manifests, sidecars, dictionaries, and collection receipts | Exact acquisition and interpretation evidence |

Read only the catalog shards named in the pinned census manifest. Do not glob catalog/*.jsonl. The active assets catalog has nine shards; historical assets-00010 through assets-00030 are not part of its active list. Several catalogs use generation-specific directories.

The table catalog includes fragmented logical records. Resolve each fragmented_record descriptor using its ordered fragments and recorded reconstruction format. Fragment sequences are pieces of one JSON record, not additional tables. Reuse the existing fragment reader or port its small, documented behavior. This is parsing manifest structure, not a new whole-corpus comparison. Sources: [R4](https://github.com/LukeJamesMiller/SubstanceNet/blob/6dd302787fbf6995ac15d32c2b5fc8e37192d8e3/census/first-2025-12/MANIFEST.json), [R7](https://github.com/LukeJamesMiller/SubstanceNet/blob/6dd302787fbf6995ac15d32c2b5fc8e37192d8e3/runtime_updates/census_20261213_v12/substancenet_census_analysis.py).

### Classify artifacts without losing their occurrence history

Distinguish:

- Publisher original.
- Required sidecar, dictionary, codebook, layout, geographic definition, or source notice.
- Existing derived table and its transformation evidence.
- Reference-only evidence or non-tabular supporting document.
- Duplicate physical bytes with multiple acquisition/source occurrences.
- Transport part of a larger logical object.
- Member inside an original archive.
- Private or restricted preservation object.
- Unrelated operational material outside the dataset collection.

A physical hash match can justify storing bytes once. It does not establish that two source occurrences are the same scientific observation. Preserve all source, acquisition, and edition relationships.

Identical input bytes with the same reader context may share one physical Parquet encoding while retaining all logical source-occurrence links. This does not authorize merging records across distinct scientific products. Structured acquisition metadata belongs in the companion; error responses and operational logs remain evidence. Do not turn them into scientific observations merely because they are JSON or resemble tables. Usable geographic reference tables, crosswalks and existing derived data remain in scope.

Some existing object_id values were built from a valid SHA-256; others fall back to an asset identity. Carry identity_basis forward. Do not treat every object_id as a proven content hash. Where a needed object lacks a trustworthy digest, compute one during its necessary restoration or conversion read.

Existing documentation reports unresolved original/derived classifications for some objects. Resolve classification from retained evidence while processing; do not silently discard those objects or count them twice.

### Coverage accounting

Every selected source, collected artifact, logical structured table, and relevant field receives an explicit disposition.

Recommended table dispositions:

| Disposition | Meaning |
|---|---|
| converted | Usable structured data represented in the master |
| reused_parquet | Existing suitable Parquet adopted with schema and lineage evidence |
| supporting_non_tabular | Preserved original whose role is documentation or other non-tabular content |
| excluded_at_collection | A previously closed exclusion, such as NPPES |
| concrete_conversion_exception | Specific unresolved input/reader problem, with preserved original and recorded scope |
| duplicate_physical_object | Bytes stored once; all logical occurrences remain linked |
| private_or_reference_only | Public bytes unavailable under the established disposition; provenance retained appropriately |

“Reader not implemented yet” is work remaining. It is not a permanent exception. A table with unknown semantic labels can still be structurally represented with its native names and explicit unknown metadata.

## 5. Deliverable layout and version boundaries

Treat the master as one logical dataset comprising compatible table families. The exact directories are an implementation choice; these proposed names define the responsibilities.

| Proposed entry | Responsibility |
|---|---|
| release_manifest.json | Single entry point for the compatible snapshot, master, provenance, and code release |
| master/MANIFEST.json | Explicit master table/partition list, schemas, identities, hashes, counts |
| master/data/... | Source-native Parquet files |
| provenance/MANIFEST.json | Companion entry point, registry schema versions, file list, and linkage to the master |
| provenance/... | Indexed registries, direct row locators, field mappings, transformation records, status exceptions |
| snapshot/MANIFEST.json | Complete logical artifact/occurrence inventory |
| snapshot/package_members.parquet | Artifact-to-archive-member mapping |
| snapshot/packages/... | Original payloads and interpretation evidence in bounded packages |
| publication_locations.json | Package IDs mapped to exact public record versions/file keys; independent of artifact identity |
| code/... | Converter and read-only access code, source commit, dependency lock, configuration |
| reports/coverage.parquet | Machine-readable conversion/disposition coverage |
| reports/VALIDATION.md | Checks performed, results, and specific limitations |
| README.md, CITATION.cff, source notices | Human entry point, citation, and reuse conditions |

Small registries may share a file or database. Large registries may be partitioned. The companion’s public logical contract matters more than the number of physical files.

Use separate identifiers for:

- Collection snapshot: which acquired source material is included.
- Master build: which readers/configuration produced the Parquet representation.
- Provenance schema: the metadata contract.
- Release collection: the compatible published components.
- Later analytical build: a particular scientific configuration.

A corrected parser can create a new master build using the same immutable raw snapshot. Raw and master components are different research objects, not successive versions of one object. A future collection is a new snapshot. Do not collect historical revisions merely to build comparison reports.

## 6. Parquet representation contract

### Keep compatible native tables together

Group records by source, native product/table family, compatible schema, and relevant release identity. Preserve wide source tables when wide storage is appropriate. Provide an optional logical long view for later consumption; do not physically expand every source cell into a huge generic value table just to attach lineage.

Keep structure needed for interpretation: separate estimate and margin fields, origin and destination, address components, agency identifiers, categorical dimensions, table sections, and original field order. A table containing multiple native row types should have an explicit record-kind discriminator or separate compatible tables.

Avoid one output file for every small census table or every county. Avoid a universal sparse schema joining unrelated sources. Select practical partitioning after measuring the existing format families.

The master manifest lists files explicitly. File discovery order and filesystem paths are not data identities. Apache Arrow documents that directory discovery has no ordering guarantee and that its dataset API supplies no transactional publication. Write into staging and expose a committed file list only after the related data and companion files are complete. [T1](https://arrow.apache.org/docs/python/dataset.html)

### Data and schema metadata

The table contract must identify:

| Component | Required information |
|---|---|
| Identity | Master table/build ID; existing source_row, table_id, schema_id, asset_id links |
| Record identity | Stable original-record occurrence identity or transformed-output identity |
| Source structure | Artifact/member, native sheet/table/layer/section, locator convention |
| Fields | Native field_id/name/position/path and mapping to each master column |
| Native dimensions | Time, geography, category, population universe, and other source keys |
| Representation | Data types, units, scales, raw-token/status rules, reader/configuration |
| Lineage | Direct conversion locator or transformation reference |
| Physical output | File list, schema fingerprint, row counts, file sizes and hashes |

Constant metadata may live once at table level. Metadata varying by row or field must remain representable at that level. Do not duplicate large JSON provenance objects on every row.

### Values and types

- Preserve geographic and other lexical identifiers as text when their spelling matters, including leading zeros.
- Use integers for integer quantities and explicit decimal precision/scale where required. Do not coerce everything to floating point.
- Preserve original text and parsing status where numeric interpretation would be ambiguous or lossy.
- For CSV-like sources, preserve value_as_published or an equivalent recoverable lexical representation. Compression or shared dictionaries are acceptable.
- For native numeric/binary formats, preserve the available native value/type; do not fabricate a text spelling the source never supplied.
- Keep source column names, duplicate-column positions, units, labels, and dictionaries. A rename must remain reversible through field metadata.
- Preserve formulas, cached values, formatting-based meaning, and special worksheet structures as relevant metadata; never evaluate unknown formulas silently.
- Keep original geometry/boundary assets and coordinate-reference metadata. Structured geospatial tables may use a compatible Parquet representation, but conversion must not alter geometry or silently reproject it.
- Distinguish structural decoding from a semantic transformation. Preserve the original units even if a later view also exposes a converted value.

Parquet has explicit logical types for decimals, dates, and timestamps; the reader schema should use them deliberately rather than infer scientific meaning from a sampled string. [T2](https://parquet.apache.org/docs/file-format/types/logicaltypes/)


## 7. Provenance companion and stable identities

### Reuse established identifiers

Carry existing source_row, asset_id, object_id, table_id, schema_id, field_id, product_id, location_id, and relevant relationship/measurement IDs into the companion. Preserve the meaning and evidence behind them.

Add master-specific identifiers only where the existing catalogs do not reach the necessary level:

| New identity | Purpose |
|---|---|
| master_build_id | Exact conversion result and its input/configuration identity |
| master_table_id | Logical output table, independent of physical partition filenames |
| master_record_id | Stable output record occurrence |
| transformation_id | A declared operation with exact inputs, code, and parameters |
| source_locator_id | Reusable locator for a native record/section when a separate mapping is useful |
| package_id | One immutable archive/package object |
| release_collection_id | One compatible release assembly |

Define the identifier encoding and version. Record IDs must survive sorting, repartitioning, and file compaction. Do not derive them solely from a DataFrame index, Parquet row group, output filename, directory order, or an assumed business key.

For a direct conversion, identity can be derived from the immutable source artifact/table and a documented native-record locator. Include occurrence information when native keys are duplicated. For transformed data, use the declared transformation and output-key/occurrence identity. Preserve a mapping from old identifiers if a later reader correction changes the locator convention.

Do not collapse duplicate or conflicting source records as an implementation convenience. Physical deduplication and scientific deduplication are different operations.

### Companion registries

| Logical registry | Required contents |
|---|---|
| Sources and releases | Source identity, publisher, edition, release/capture/retrieval dates, provisional status, citations and notices |
| Artifacts and occurrences | Original identity, hash evidence, size, source/edition relationships, logical parent/member/part relationships |
| Physical locations and packages | Exact archive member and package identity, checksum, public version/file locator, access status |
| Tables and sections | Native table/sheet/layer/section, schema, locator convention, headers, notes, reader, coverage |
| Fields and measures | Native-to-master field map, name, position, definition evidence, unit, statistic, universe, scale, uncertainty and status dictionaries |
| Direct-record mappings | Record occurrence to native record selector, where this is not already carried compactly in the master |
| Transformations | Exact input files/tables, outputs, code commit, configuration, operations and lineage level |
| Coverage and exceptions | Converted scope, source gaps, private/reference-only material, unreadable portions and concrete reasons |
| Time and geography support | Native definitions, geographic systems/vintages, temporal semantics, crosswalk references and conversion prerequisites |

These are logical tables, not a demand for nine separate databases. Use a small index/database for compact metadata when useful and partitioned Parquet for large mappings. The entry manifest must describe how to read them without relying on a private runtime service.

Provenance concepts may align with W3C PROV’s entities, activities, and derivations. A separate RDF stack is not required. The application contract is the explicit relationship between data, source artifacts, and recorded operations. [T4](https://www.w3.org/TR/prov-dm/)

### Direct records and fields

Required path:

**master record + master field → native table/section + native record/field selector → exact original artifact/member → archive package → release location.**

Recommended native selectors:

| Native format | Locator |
|---|---|
| CSV/TSV/fixed-width text | Logical source-record ordinal, with encoding, delimiter/layout, header handling, and indexing convention |
| Workbook | Workbook artifact, sheet identity, original row, original column/header path, and section where applicable |
| JSON/API capture | Saved response artifact and JSON pointer or equivalent record/field selector |
| Database/geodatabase | Table/layer and a stable native feature/record key; disambiguating occurrence when needed |
| Existing Parquet | Input artifact/table and stable native key or documented source-record occurrence |
| Structured data extracted from a document | Page/table/section/row/column or equivalent extraction selector, plus extraction method and qualifications |

A physical text line number alone is insufficient for records containing quoted newlines. A Parquet row group is a storage section, not a native source section.

For ordinary wide tables, one record mapping plus one field mapping identifies each cell. Use compact ranges when a declared one-to-one mapping makes them exact. If a transformation reorders, filters, or expands records, update the mapping accordingly.

Capture merged headings, repeated section headers, footnote scope, and unit changes explicitly. Excluding a title row from the observation table must not discard interpretation evidence.

### Existing aggregate products

Use the owner-approved, lighter contract:

**aggregate output record → transformation → exact input files/tables and recorded operation.**

The transformation record includes:

- Exact input artifact/table IDs and hashes or immutable manifest references.
- Output table identity and the grouping keys that identify an output row.
- Input field mappings and expressions.
- Filtering/selection rules, joins, groupings, and arithmetic.
- Denominator inputs, crosswalk versions, weights, and allocation rules when used.
- Units and conversions.
- Code commit, reader/algorithm version, and configuration.
- Any inherited qualifications or known uncertainty.

One transformation record can describe many output records. A record may reference more than one transformation when the lineage requires it.

Do not enumerate every contributing raw row for a billion-row aggregation solely to satisfy provenance. Do not promise that level of materialized lineage. Label the available lineage level accurately, for example direct_record_field or input_tables_and_transformation.

If an old derivative lacks a recoverable transformation record, inspect its saved code/receipts and document the actual method. If evidence remains incomplete, flag that derivative’s provenance gap. Its existence is not permission to invent a recipe or call it a direct publisher observation.

## 8. Values, missingness, qualifiers, and uncertainty

The companion must let builders distinguish at least:

| Condition | Required treatment in the master |
|---|---|
| Observed zero | Store zero and retain its source status |
| Source blank/unspecified missing | Preserve the raw marker and its documented or unknown meaning |
| Suppressed | Keep it missing/suppressed with the original marker; never reconstruct hidden counts |
| Not applicable | Keep distinct from a missing observation |
| Not reported/not available | Retain the source-specific code and meaning |
| Parse failure | Retain the token and flag a technical interpretation problem |
| No source row for a requested output cell | Represent through coverage or the later builder’s output; do not manufacture a source observation |
| Provisional/modeled/unreliable | Preserve as qualifiers that may coexist with numeric, missing, or suppressed values |

Use separate value-status and quality/provisional/model flags when needed. The old single value_flag column must remain interpretable, but it need not force mutually incompatible meanings into one field.

A compact code column or sparse record/field exception table can preserve status and raw tokens. Normal values do not need a repeated explanatory string. The representation must remain unambiguous after projected reads of only selected fields.

Parquet nullity does not itself express why a source value is unavailable. Store source meaning explicitly in companion metadata and status fields. [T3](https://parquet.apache.org/docs/file-format/nulls/)

Keep estimates, margins of error, standard errors, confidence bounds, reliability marks, suppression thresholds, rounding information, and denominators when supplied. Do not drop these fields because they are not initially chosen as features.

Unknown metadata remains unknown. Do not infer a geographic vintage from an observation year, a unit from a column name, or a missing-value definition from a convenient parser default.

## 9. Time, geography, and conversion readiness

### Temporal metadata

Retain these separately, at the table, field, or row level where they vary:

- Native period label.
- Observation start/end or reference instant.
- Calendar/fiscal convention and interval-boundary convention.
- Native resolution.
- Value kind: flow, stock, average, rate, rolling window, pooled estimate, or an explicitly unresolved kind.
- Publisher release/edition and revision date where known.
- Retrieval time and archive capture time.
- Provisional/final status.

For compatibility with the current specification, period_start and period_end describe the first and last covered dates when those dates are actually established. Keep the native label alongside them. If an internal half-open interval is useful, declare that representation separately and convert consistently.

Unknown boundaries stay unknown. A pooled five-year estimate is not a one-year observation merely because its label ends in that year. A rolling twelve-month-ending observation is not an independent monthly count.

### Geographic metadata

A geography identity includes the native code system, level, and boundary vintage/reference date. Preserve codes as text where appropriate.

Retain:

- Original geography labels and codes.
- Geographic level and identifier namespace.
- Boundary vintage or its explicit unknown status.
- Source-specific attribution meaning, such as residence, provider location, prescriber location, or reporting agency.
- Both origin and destination for flows.
- Facility/address/point identities and coordinates where native.
- Coordinate reference systems and boundary-object references when relevant.
- Evidence for any claimed mapping to another geography.

ZIP and ZCTA are separate systems. An agency is not automatically a county. A state statistic replicated to counties remains a derived state statistic. Geographic code equality alone does not prove equivalent boundaries.

### Crosswalks and conversion prerequisites

Retain existing crosswalks as data with provenance. Record their input/output systems, vintages, reference periods, weighting basis, direction, coverage, and source artifacts.

The companion should expose conversion readiness, for example: available, requires_explicit_parameter, requires_additional_input, unresolved, or unsupported. These are capability descriptions, not default scientific choices.

| Operation | Required semantics and inputs |
|---|---|
| Sum counts across time/space | Compatible definitions and universes; disjoint intervals/areas; coverage; suppression policy |
| Combine stocks | Reference dates and a declared endpoint/average rule |
| Combine rates or proportions | Numerator, denominator, universe and scale, or a documented source-specific method |
| Combine means | The appropriate counts, exposure or other weights |
| Combine medians/quantiles | Underlying distribution or a valid source-specific estimator; ordinary averaging is insufficient |
| Combine pooled/rolling estimates | Window overlap, estimator and uncertainty meaning |
| Geographic allocation | Dated crosswalk, weight basis/direction, unmatched mass, coverage and explicit allocation assumption |
| Temporal disaggregation | A declared allocation/interpolation model and any required supporting data |
| Change units | Exact conversion rule, original units and transformed-value provenance |
| Fill or substitute missing values | Explicit policy, eligible source statuses, supporting observations/source editions and qualification flags |

Do not reconstruct annual counts by summing overlapping rolling totals or treat overlapping job categories as independent counts. Do not allocate rates as if they were counts. An absent denominator or unknown universe is a concrete reason to mark a conversion unresolved.

Future-looking leakage also requires explicit treatment. Preserve when observations were released so a later builder can distinguish retrospective availability from information available at a historical cutoff. Do not implement an implicit availability policy in this master.

The existing scientific specification prohibits normalization using statistics pooled across time steps. Preserve that constraint in the future builder contract; the master itself performs no feature normalization. [R8](https://github.com/LukeJamesMiller/SubstanceNet/blob/6dd302787fbf6995ac15d32c2b5fc8e37192d8e3/protocols/dataset_specification.md), [R9](https://github.com/LukeJamesMiller/SubstanceNet/blob/6dd302787fbf6995ac15d32c2b5fc8e37192d8e3/protocols/standing_rules.md)

## 10. Known source-specific cases that must survive the interface

These cases demonstrate required distinctions. They are not a complete new source inventory.

| Source | Constraint to retain |
|---|---|
| Row 9, CDC WONDER | Monthly and annual products remain distinct. Explicit released zeros are zeros; absent rows, blanks and suppression are not. Keep reliability and source caveats. |
| Row 10, provisional overdose | Preserve rolling twelve-month windows and period-ending labels. |
| Rows 14–15, dispensing/prescribing products | Preserve edition-specific geographic attribution and known definition changes; do not silently reinterpret state or prescriber-location values as county-residence observations. |
| Row 26, NPPES | Keep the closed exclusion and evidence; do not manufacture data coverage. |
| Row 43, CHAS | Preserve full pooled windows, estimate/margin distinctions, and native identifiers. The 2018–2022 original lacks its bundled dictionary; unknown measure definitions must stay explicit. |
| Row 45, Eviction Lab | Keep modeled estimates and the distinct proprietary product separate. |
| Row 46, FBI | Preserve agency geography, record types, native drug quantities and units. Agency records are not inherently county observations. |
| Row 47, ACS | Preserve pooled periods, table universes, estimate/margin fields and geography metadata. |
| Row 48, SVI | Retain edition-specific qualifications, national versus jurisdiction rankings, and unresolved source markers. |
| Row 50, FCC | Keep Form 477 editions and coverage units explicit. Do not silently substitute BDC coverage. |
| Row 51 | Retain accepted version 17 originals; no substitution of a later version. |
| Row 56, LEHD | Preserve JT00–JT05 separately, including overlaps, native block-vintage geography, known missing coverage, and the existing county-flow transformation. Missing pairs are not reported zeros. |
| Row 58, ACS migration | Preserve pooled county-pair coverage through the retained 2016–2020 period; no silent carry-forward or substitution of previous-state identifiers. |

Reuse the recorded collection limitations and owner rulings. Do not reopen completed source access decisions simply because building the master exposes those limitations again. Sources: [R2](https://github.com/LukeJamesMiller/SubstanceNet/blob/6dd302787fbf6995ac15d32c2b5fc8e37192d8e3/collection_records/execution/collection-closeout.json), [R5](https://github.com/LukeJamesMiller/SubstanceNet/blob/6dd302787fbf6995ac15d32c2b5fc8e37192d8e3/census/first-2025-12/SOURCE_SUMMARY.csv), [R8](https://github.com/LukeJamesMiller/SubstanceNet/blob/6dd302787fbf6995ac15d32c2b5fc8e37192d8e3/protocols/dataset_specification.md), [R10](https://github.com/LukeJamesMiller/SubstanceNet/blob/6dd302787fbf6995ac15d32c2b5fc8e37192d8e3/docs/history/pre-census-20261212/QUESTIONS.md).

## 11. Read-only interface for later builders

Implement a small access layer during this stage to exercise the contract. Preserve the planned SubstanceNet class name for later dataset construction.

The following are interface responsibilities, not claims that these functions already exist:

| Operation | Required behavior |
|---|---|
| Open a release | Read the explicit release/master/provenance manifests; identify compatible versions |
| List sources/tables/fields | Return source-qualified metadata, grain, coverage, qualifications and notices |
| Scan native data | Select tables, columns and declared native filters using bounded reads |
| Describe a measure | Explain its definition evidence, unit, universe, time/geography meaning, status codes and conversion prerequisites |
| Trace a value | Resolve record/field origin at the appropriate direct or aggregate lineage level |
| Explain coverage | Distinguish excluded source, absent release/period, source missingness, conversion exception and missing local package |
| Resolve an artifact | Identify its exact package/member and versioned storage location |
| List conversion support | Report available inputs and unresolved requirements without choosing a policy |

A public master should open using standard Parquet tools as well as the project access layer. A tabular scan must not require PyTorch or PyTorch Geometric.

Dataset construction reads the chosen snapshot/master and does not mutate it. Keep network materialization separate from the builder’s read-only operation. If a required package is absent locally, report the package identity and missing dependency; do not silently fetch another edition or fall back to a live source.

A future build manifest must identify:

- Master/release/snapshot versions and exact input files.
- Selected sources, editions, tables and variables.
- Dataset observation period and time step.
- Target geography, boundary vintage and spatial extent.
- Time/geography conversion choices.
- Missingness, suppression, provisional-value and source-precedence choices.
- Denominator sources, normalization, and graph parameters when applicable.
- Transformation code/configuration and output hashes.
- Output quality/derivation flags and inherited source notices.

No scientific base configuration has been designated. Missing required scientific parameters must remain explicit errors. Routine implementation settings such as worker count are not scientific defaults.

Deterministic behavior should be designed through stable inputs, declared ordering, identifiers, code/configuration and pinned writer dependencies. Do not turn the old byte-identical-output wording into a requirement to build and compare the entire collection repeatedly. Use focused reproducibility cases and preserve the actual hashes of each released output. [R8](https://github.com/LukeJamesMiller/SubstanceNet/blob/6dd302787fbf6995ac15d32c2b5fc8e37192d8e3/protocols/dataset_specification.md), [R9](https://github.com/LukeJamesMiller/SubstanceNet/blob/6dd302787fbf6995ac15d32c2b5fc8e37192d8e3/protocols/standing_rules.md)


## 12. Implementation sequence and parallel execution

### Step 1 — Freeze the input and release contracts

Record the pinned collection, census, cleanup audit and source-ruling revisions. Read the named catalogs, resolve fragmented records, and build the working inventory of source occurrences, logical artifacts, tables, fields and current restoration locations.

Create a new stage workspace and durable work journal. Preserve the completed cleanup ledger and its audit. Do not reuse the cleanup task ID as the identity of the master build.

Finalize the manifest/companion schemas and identifier conventions before bulk conversion. Write a small vertical slice covering one direct table and one existing aggregate, so the same data can be read and traced through the proposed interface.

### Step 2 — Map reader families and concrete gaps

Reuse existing collectors, native readers, saved transformation receipts, and census measurement code where correct. The census’s 44,320 native-only table classification and 190 unbounded conversion estimates are a planning queue, not authority to leave usable structured data out.

Build a table of format/layout families, available readers, semantic documentation, input locations, expected output shapes, and unresolved gaps. Distinguish an unreadable structure from an unknown scientific definition.

Resolve definitions from retained dictionaries and source metadata first. If a missing definition requires official documentation research, preserve that new interpretation evidence separately from the frozen original collection. Do not fetch new observations or newer editions merely to make the current build easier.

### Step 3 — Convert in bounded independent batches

A conversion task should cover a coherent source/table family or a substantial partition. Avoid model-directed work per file or per row.

During the necessary input pass:

1. Read the exact preserved input.
2. Identify observations, headers, sections and supporting metadata.
3. Generate native record locators and field mappings.
4. Preserve values, statuses, units and uncertainty fields.
5. Write Parquet and companion mappings in bounded batches.
6. Collect counts and relevant validation summaries.
7. Record outputs, hashes, schema and processing identity.
8. Mark the task complete only when its output and companion references agree.

Adopt an existing Parquet table without rewriting it when its representation and evidence satisfy the contract. Add companion mappings or metadata as needed. Re-encode only for a concrete missing requirement or compatibility issue.

Use a cache for restored inputs. Fetch an archive once for multiple needed members where practical. Retain the exact original archive in the release package even when only its tables require decoding.

### Step 4 — Reconcile coverage and metadata

Every active source/table has a declared result. Preserve source exclusions and concrete limitations. Repair missing readers rather than converting “not implemented” into “not applicable.”

Resolve registry references and provenance paths. Record unresolved field semantics explicitly. Publish coverage by source, table family, edition, period, geography and disposition without pretending that every dimension is fully known.

### Step 5 — Assemble the linked package

Reuse the same original artifact inventory for the snapshot package and the master bridge. Create archive member mappings while packaging. Assemble the master, companion, conversion code, source notices and validation report under one release entry point.

Keep incomplete output outside release manifests. A small parent manifest can identify completed component manifests once their files are stable. The parent pins the snapshot, master and provenance manifests; component manifests link by IDs rather than creating circular hashes of each other. A separate checksum inventory may cover completed manifests and payloads while excluding its own bytes.

### Step 6 — Prepare the release for review

Produce the concrete package inventory, measured sizes, citation metadata, source rights/notice report, coverage exceptions and proposed record layout. Identify the exact upload/account requirements when needed.

The implementation stage is complete when the accepted master and companion work from the packaged data and the package is ready for deposit. Public release is a separate recorded action with exact version identifiers and publication receipts.

### Resource monitoring

The existing droplet has four effective cores and approximately 8 GB RAM. Use current MemAvailable, process-tree RSS, cgroup limits, available disk, and staging backlog. File size is not a sufficient estimate of decoded memory.

Start with parallel work compatible with the machine, then adjust from measured behavior. A large workbook/archive may need a smaller admission footprint or a streaming reader. Do not let each of several workers independently claim all Arrow/BLAS threads.

Separate conversion work, transfer work, and metadata/publication coordination. One coordinator owns the work journal and final manifest writes; workers write independent staging outputs. A monitor reports active work, memory headroom, disk backlog, completed/remaining units, bytes processed, and the reason for any throttling.

Retain recoverable task state: planned, running, output_written, validated, packaged, and complete, with concrete failed/held reasons. An input/reader/configuration fingerprint determines whether prior output can be reused. Resume completed matching work. Do not restart successful sources after a failure elsewhere.

Existing model and project spending controls remain authoritative. The owner’s willingness to pay for useful work does not mean an unbounded allowance. Do not copy the cleanup’s historical one-time additional-budget command into this stage. Resolve an actual allowance issue when encountered; do not invent an unnecessary approval gate in advance.

## 13. Validation and completion criteria

### Checks required for this stage

| Area | Required evidence |
|---|---|
| Inventory | Exact active manifest membership; no accidental ingestion of stale shards; explicit artifact/table dispositions |
| Parsing | Correct data/header/section boundaries for each reader/layout family; unexpected tokens retained or explained |
| Values | Types, lexical identifiers, units, qualifiers and missing/suppression handling preserved |
| Counts | Source/output record and field counts collected during conversion, with explained structural differences |
| Identity | Stable record/field identity and duplicate-occurrence handling under the declared locator convention |
| References | Master-to-companion, transformation-to-input, and artifact-to-package references resolve |
| Direct lineage | Representative record/field traces reach the exact original native selector |
| Aggregate lineage | Exact input files/tables, operation, configuration and grouping are available |
| Time/geography | Native intervals, identifier systems/vintages and unresolved semantics are explicit |
| Reuse | Existing derivatives are adopted with correct lineage or carry a concrete gap |
| Restart | One interrupted representative job resumes without discarding completed matching work |
| Package | Included objects and members are accounted for, checksums/sizes recorded, and notices accompany required distributions |
| Access | Standard Parquet reads and the project read-only interface work without live publisher access or PyTorch |

Perform cheap metadata/reference checks across the inventory. Compute record counts, status counts and parsing diagnostics in the required conversion pass. Use representative cases to verify each distinct reader/semantic behavior.

Do not:

- Redownload source data just to verify a retained copy.
- Rehash unchanged originals repeatedly.
- Reconstruct every original file from Parquet and compare bytes.
- Build the entire master twice as a routine test.
- Compare historical dataset versions.
- Reprofile the whole collection after a source-specific repair.
- Treat sampled census statistics as complete source measurements.

A parser correction should trigger checks and reconstruction only for affected fingerprints. Broaden verification when a specific defect shows that it is necessary.

### Meaning of “complete”

The next agent must report all of the following:

1. Every usable structured collected table is represented in Parquet, or has a concrete, specifically documented exception. Merely retaining the raw artifact is not a completed reader.
2. Every master table/record/field has the promised lineage level.
3. Existing aggregates identify their exact inputs and recorded operations; expanded raw-row contribution lists are not required.
4. Missingness, suppression, provisional/model status, uncertainty, time and geography distinctions survive.
5. No source-selection, imputation, geographic attribution, temporal allocation or source precedence was silently applied.
6. The original-snapshot inventory resolves to the exact packaged artifacts and includes all required interpretation material.
7. Public, private and reference-only dispositions are explicit, with existing source conditions preserved.
8. Master, companion and code are versioned together by a compatible release manifest.
9. Focused validation and restart evidence are recorded.
10. The measured package is upload-ready; any later public deposit has its own publication receipt.

If concrete conversion exceptions remain, report complete_with_limitations and identify them. Do not report full Parquet coverage while usable structured inputs are still deferred without a concrete explanation.

## 14. Snapshot packaging and Zenodo plan

### Use measured collection bytes, not cleanup totals

The cleanup inventory included processing copies and operational material. Its 241.6 GB logical total is not the publication-size estimate.

The census storage evidence gives these planning figures:

| Quantity | Bytes | Meaning |
|---|---:|---|
| Source-assigned retained objects | 193,380,079,131 | Retained native objects, derivatives and interpretation material |
| Above plus census catalog | 195,388,721,832 | Reference native package candidate |
| Existing derivatives within retained objects | 22,403,037,413 | Already included; do not add again |
| Classified acquired-original subtotal | 107,050,295,144 | Not a complete independent release size; some classifications remain unresolved |
| Largest known logical original | 12,370,801,169 | A single source object can exceed a small packaging target |
| Estimated additional supported encodings | 23,446,225,234–25,435,341,340 | Conditional census estimate, not the size of the now-required complete master |

These estimates share underlying objects. Do not add the native package and a master “reference package” as if they were independent full copies. The owner’s new all-usable-structured-data requirement may exceed the supported-encoding estimate. Record actual output and archive sizes as the build proceeds. Source: [R11](https://github.com/LukeJamesMiller/SubstanceNet/blob/6dd302787fbf6995ac15d32c2b5fc8e37192d8e3/census/first-2025-12/STORAGE.json).

### One logical release, selective physical components

Recommended organization:

- A small release index with the exact compatible components and citation.
- Original snapshot packages grouped by source or coherent source family.
- Master/provenance packages divided for useful selective access.
- Conversion/access code, dependency/configuration identity, and documentation.
- Explicit mappings between these components.

A user choosing two sources should be able to obtain those source packages and the necessary shared metadata without downloading the entire collection. Required dictionaries, boundary definitions, crosswalks and source notices remain discoverable dependencies.

Do not make one DOI per source an automatic requirement. Use as many physical records as capacity and selective access justify, tied together by the release index. Pin version-specific component identifiers and hashes for reproducibility. A concept/collection identifier is useful for discovery.

### Current Zenodo constraints

Official documentation checked December 14, 2026:

| Constraint | Design implication |
|---|---|
| Default record quota: 50 GB / 100 files | Package numerous small artifacts; account for manifests and documentation in the file count |
| Additional allowance: up to 150 GB across the account’s uploads | Check actual available allowance; do not assume an extra 150 GB for every record |
| Multiple records below 50 GB are supported | A linked multi-record collection does not depend on receiving a custom larger quota |
| New versions have their own persistent identifier and links to other versions | Pin an exact version in the release/build manifest |
| Specific minor-correction workflow exists after publication | SubstanceNet should still use immutable releases and new versions for substantive changes |
| Mixed-license uploads can declare multiple licenses | Preserve file/source-specific conditions rather than applying one blanket license |
| Upload responses provide server size and MD5 | Verify uploads with these metadata and locally recorded digests |

Sources: [Z1](https://help.zenodo.org/docs/deposit/manage-files/)–[Z5](https://developers.zenodo.org/). Limits and API behavior must be checked again at actual deposit time. This handoff has not inspected the user’s Zenodo account or allocated quota.

### Package construction

Use bounded, independently extractable archives. A provisional target around 2–8 GB is reasonable for transfer retries and staging, but it is an operational starting point, not a scientific requirement. Keep a larger existing original intact when practical rather than splitting it solely to hit that target. Any unavoidable transport split requires an ordered reassembly manifest and the logical object’s hash.

Existing verified cleanup archives can be reused only when their membership, access status, layout and required notices are appropriate for the public release. Do not publish an arbitrary private cleanup bundle merely because it contains some dataset files.

Keep original compressed objects intact. Avoid recompressing already compressed ZIPs/Parquet unless a measured benefit justifies the cost. Record the archive format and extraction instructions. Preserve original filenames through a member/alias map while preventing path collisions.

Required package-member fields include package_id, member path, artifact/object identity, byte size, SHA-256, source occurrence references, and any logical-parent or ordered-part relationship. Publication locations add exact record/version DOI, file key, size/checksum and access status. Provider URLs are locations, not artifact identities.

Compute new package digests during the necessary serialization/upload read when the chosen writer supports it. Reuse valid member hashes. If a particular writer’s seek behavior requires one final package read to obtain a valid digest, perform that necessary pass once; do not falsely claim a streaming hash of bytes that were later overwritten.

Upload resumption should operate at completed-package-file level unless the current service explicitly supports a tested finer-grained mechanism. List completed uploads, verify size/checksum, skip valid files, and retry missing/incomplete files. Do not download the uploaded corpus to verify it. The documented Zenodo bucket upload API does not by itself establish a byte-range resume contract. [Z5](https://developers.zenodo.org/)

### Manifest and DOI publication order

Keep the dependency graph acyclic. The release index pins component manifests; components refer to stable collection/build IDs rather than attempting to hash each other recursively. The checksum inventory does not hash itself.

Zenodo supports reserving a DOI before publication. If DOIs must appear inside immutable package manifests, reserve them when deposit preparation is authorized, then finalize the files with those exact identifiers. Otherwise maintain the provider-location overlay separately and pin it in the final release index. [Z6](https://help.zenodo.org/docs/deposit/describe-records/reserve-doi/)

Use appropriate part/derivation relations: the master derives from the original snapshot; components are parts of the release collection. Different raw/master components are not versions of each other. The current Zenodo API documents the relevant related-identifier relations. [Z5](https://developers.zenodo.org/)

## 15. Source conditions and public/private distinctions

Carry existing rulings forward; do not start a new blanket permissions review. Conditions remain attached to the affected source/file and must flow into downstream exports.

Examples requiring explicit release support:

| Source/ruling | Condition to preserve |
|---|---|
| CDC products | Applicable citation, caveats, suppression/reliability notes, nonendorsement and notices of free originals; label SubstanceNet calculations |
| DEA NFLIS, Q-013 | Approved no-charge redistribution with the recorded restriction on distribution for a fee |
| HRSA, Q-016 | Recorded ODbL notice and applicable share-alike condition |
| Social Capital Atlas, Q-029 | Required Meta license, citations, nonendorsement and nonidentification condition |
| FHWA, Q-022 | Each vintage’s complete original metadata, unchanged, with full or partial distributions; citation alone is insufficient |
| SVI, Q-026 | Edition-specific attribution, including applicable LandScan attribution |
| Archive-recovered data | Publisher/source conditions remain distinct from the archive recovery route |

These are recorded project rulings, not newly inferred legal conclusions. Reuse their exact evidence and notice files. Sources: [R8](https://github.com/LukeJamesMiller/SubstanceNet/blob/6dd302787fbf6995ac15d32c2b5fc8e37192d8e3/protocols/dataset_specification.md), [R10](https://github.com/LukeJamesMiller/SubstanceNet/blob/6dd302787fbf6995ac15d32c2b5fc8e37192d8e3/docs/history/pre-census-20261212/QUESTIONS.md).

Attach a notice/dependency manifest to source-specific packages and later exports, so a filtered dataset can still include the required metadata. Do not assume that the license selected in a repository form replaces third-party terms.

Private credentials, active signed URLs, runtime state and unrelated operational files are not part of the public dataset. An incidental credential-bearing original already preserved privately keeps that disposition. Where an established sanitized public derivative exists, give it its own identity and lineage to the original; do not claim that the sanitized bytes are identical to the original.

“All collected data” requires complete accounting. It does not authorize changing an established private object into a public one. Concrete reference-only/private exceptions must appear in the release coverage record without exposing sensitive contents. Do not reopen settled owner approvals on unchanged evidence.

## 16. Remaining decisions and next-agent work order

The owner has resolved the four architecture questions. No additional answer is needed to write this handoff or begin the authorized implementation work when requested.

The following are later operational decisions, to be resolved against a concrete release rather than used to delay reader development:

- Actual repository account and available quota.
- Final record grouping based on measured package sizes.
- Creator names/order, ORCIDs, affiliations and funding metadata.
- License for SubstanceNet-authored code, documentation and compilation metadata, preserving third-party conditions.
- Actual public publication timing.
- Any source-specific semantic ambiguity that cannot be resolved from retained evidence and would require a scientific choice.

### First work session

1. Read this handoff and the pinned authoritative manifests/rulings.
2. Record cleanup as complete and master construction as the new active stage. Update current status/control documents when starting the stage; preserve historical reports.
3. Create the stage journal, artifact resolver, active-catalog reader and proposed master/companion schemas.
4. Build one direct-table and one existing-aggregate vertical slice with a working read/provenance query.
5. Inventory missing reader families and start independent conversion batches with memory monitoring.
6. Add original-package/member mappings during necessary restoration/packaging work.
7. Continue specific technical repairs autonomously and report concrete progress.
8. Produce the complete master, companion, code, coverage/validation evidence and upload-ready linked collection.

The next status report should distinguish usable structured tables converted, reused Parquet, reader work remaining, concrete exceptions, raw objects packaged, and publication preparation. Show active tasks, current resource admission and spending. Do not conflate a completed census, a valid backup, a parsed Parquet table, and a finished public release.

### Completion report to the owner

Report the master/release IDs, source/table/record coverage, direct versus aggregate provenance coverage, remaining concrete exceptions, measured storage, validation performed, package inventory, and what is ready for publication. Provide one clear entry point for the data and provenance.

Do not report that the next stage is finished merely because the handoff, catalog, or upload plan exists.

## 17. References

Repository links are pinned to the evidence revision used in this handoff. Read a later revision only when intentionally updating the plan or checking new execution results.

### Project evidence

- [R1 — Completed cleanup progress](https://github.com/LukeJamesMiller/SubstanceNet/blob/6dd302787fbf6995ac15d32c2b5fc8e37192d8e3/STORAGE_CLEANUP_PROGRESS.md)
- [R2 — Closed collection dispositions](https://github.com/LukeJamesMiller/SubstanceNet/blob/6dd302787fbf6995ac15d32c2b5fc8e37192d8e3/collection_records/execution/collection-closeout.json)
- [R3 — Final cleanup status and restoration index](https://github.com/LukeJamesMiller/SubstanceNet/tree/6dd302787fbf6995ac15d32c2b5fc8e37192d8e3/storage/cleanup/44f47fb56c17eb047092)
- [R4 — Active census manifest](https://github.com/LukeJamesMiller/SubstanceNet/blob/6dd302787fbf6995ac15d32c2b5fc8e37192d8e3/census/first-2025-12/MANIFEST.json)
- [R5 — Source summary](https://github.com/LukeJamesMiller/SubstanceNet/blob/6dd302787fbf6995ac15d32c2b5fc8e37192d8e3/census/first-2025-12/SOURCE_SUMMARY.csv)
- [R6 — Census report](https://github.com/LukeJamesMiller/SubstanceNet/blob/6dd302787fbf6995ac15d32c2b5fc8e37192d8e3/census/first-2025-12/REPORT.md)
- [R7 — Catalog generation and fragment conventions](https://github.com/LukeJamesMiller/SubstanceNet/blob/6dd302787fbf6995ac15d32c2b5fc8e37192d8e3/runtime_updates/census_20261213_v12/substancenet_census_analysis.py)
- [R8 — Dataset specification and scientific requirements](https://github.com/LukeJamesMiller/SubstanceNet/blob/6dd302787fbf6995ac15d32c2b5fc8e37192d8e3/protocols/dataset_specification.md)
- [R9 — Standing rules](https://github.com/LukeJamesMiller/SubstanceNet/blob/6dd302787fbf6995ac15d32c2b5fc8e37192d8e3/protocols/standing_rules.md)
- [R10 — Exact source rulings](https://github.com/LukeJamesMiller/SubstanceNet/blob/6dd302787fbf6995ac15d32c2b5fc8e37192d8e3/docs/history/pre-census-20261212/QUESTIONS.md)
- [R11 — Census storage estimates](https://github.com/LukeJamesMiller/SubstanceNet/blob/6dd302787fbf6995ac15d32c2b5fc8e37192d8e3/census/first-2025-12/STORAGE.json)
- [R12 — Example native table evidence](https://github.com/LukeJamesMiller/SubstanceNet/blob/6dd302787fbf6995ac15d32c2b5fc8e37192d8e3/census/first-2025-12/catalog/tables-00001.jsonl)
- [R13 — Example source-qualified fields](https://github.com/LukeJamesMiller/SubstanceNet/blob/6dd302787fbf6995ac15d32c2b5fc8e37192d8e3/census/first-2025-12/catalog/fields-00001.jsonl)
- [R14 — Current questions and private-storage ruling](https://github.com/LukeJamesMiller/SubstanceNet/blob/6dd302787fbf6995ac15d32c2b5fc8e37192d8e3/QUESTIONS.md)

### Primary technical documentation

- [T1 — Apache Arrow tabular datasets](https://arrow.apache.org/docs/python/dataset.html)
- [T2 — Parquet logical types](https://parquet.apache.org/docs/file-format/types/logicaltypes/)
- [T3 — Parquet null representation](https://parquet.apache.org/docs/file-format/nulls/)
- [T4 — W3C PROV data model](https://www.w3.org/TR/prov-dm/)

### Publication documentation checked December 14, 2026

- [Z1 — Zenodo file management and limits](https://help.zenodo.org/docs/deposit/manage-files/)
- [Z2 — Zenodo storage quota](https://help.zenodo.org/docs/deposit/manage-quota/)
- [Z3 — Zenodo versioning](https://help.zenodo.org/docs/deposit/manage-versions/)
- [Z4 — Zenodo mixed-license records](https://help.zenodo.org/docs/deposit/describe-records/licenses/)
- [Z5 — Zenodo API, upload checksums and related identifiers](https://developers.zenodo.org/)
- [Z6 — DOI reservation](https://help.zenodo.org/docs/deposit/describe-records/reserve-doi/)
