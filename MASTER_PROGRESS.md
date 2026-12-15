# SubstanceNet Parquet master progress

Recorded state: **running**. Stage: **Convert native tables**.

Checkpoint: **2026-12-15 13:33:45 CST (2026-12-15 19:33:45 UTC)**. This is a saved observation; live process state is unverified.

**Final product:** Source-native Parquet, a sibling source-document map linking native records and fields to their retained inputs, and a read-only access interface. Original-file packaging and public upload readiness are tracked separately.

**Current work at checkpoint:** Converting eligible retained census tables across source families

**Last recorded plan:** Resolve canonical coverage, assemble linked inventories, test access against the actual package, and verify before publication.

[Dashboard](STATUS.md) · [Open questions](QUESTIONS.md#open-questions) · [Owner directions](OVERRIDES.md#current-owner-directions)

## File processing estimate

**~66.2% files complete (23,322 / 35,245 data files).** 23,322 completed; 510 partial; 10,317 pending; 1,096 blocked; 31,360 non-data references outside the data denominator.

Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity. One source-qualified frozen census asset ID with native data tables or an acquired non-reference asset awaiting a table/reader mapping. Equal file weight; not content-deduplicated or byte-weighted.

Measured at 2026-12-15 13:33:45 CST (2026-12-15 19:33:45 UTC).

| Measure | Status |
|---|---|
| Data files in denominator | 35,245 |
| Completed files | 23,322 |
| Partially completed files | 510 |
| Pending files | 10,317 |
| Blocked files | 1,096 |
| Non-data references, outside denominator | 31,360 |
| Data files without native table entries | 6 |
| Files needing a reader or table mapping | 243 |

- Approximate physical processing coverage from retained metadata; payloads and Parquet are not reopened or hashed.
- Partially completed files receive no completed-file credit. Files without native table mappings remain visible as blocked work.
- Known documentary/control/transport assets without data tables and explicit reference-only tables are listed separately from the data denominator.
- Final assembly, source-document linkage, provenance completeness and demonstrated read-only access remain separate milestones.

**Final assembly:** Source-document companion prepared: 83,328 tables, 23,598 source documents, 0 unresolved links; whole-master verification remains open. **Read-only access:** No completed read-only access demonstration recorded.

## Overall completion estimate

**Not yet defensibly estimated.** The recorded batch totals do not establish the completed share of the final product.

Missing evidence from retained state:

- canonical table coverage and identity-preserving associations for retained batch/pilot outputs.
- remaining reader and provenance work.
- read-only access demonstration.
- linked package readiness.

The next estimate should use the existing census, conversion receipts, remaining engineering work and release milestones. No new census or payload scan is needed to establish this reporting basis.

## Deliverable milestones

| Component | Recorded state | Evidence |
|---|---|---|
| Usable source-native outputs | Batch outputs exist; see the separate coverage record | Not separately recorded |
| Native row and source-document links | 120,794 frozen catalog entries; whole-master coverage has not been reconciled | Not separately recorded |
| Read-only access interface | No completed read-only access demonstration recorded | Not separately recorded |
| Master and sibling source documents | Source-document companion prepared: 83,328 tables, 23,598 source documents, 0 unresolved links; whole-master verification remains open | Not separately recorded |

## Recent advancement

**Interval:** 2026-12-15 13:25:56 CST (2026-12-15 19:25:56 UTC) to 2026-12-15 13:33:45 CST (2026-12-15 19:33:45 UTC).

344 original tasks resolved; 0 existing outputs adopted

**Last recorded advancement:** 2026-12-15 13:33:43 CST (2026-12-15 19:33:43 UTC); 2s elapsed through this checkpoint.

Advancement counts refer to canonical task outcomes and retained receipts; retries and private pilots do not add unique coverage.

Evidence: [master/first-2025-12/progress.json](master/first-2025-12/progress.json).

## Worker assignments

| Measure | Status |
|---|---|
| Conversion workers | 2 active / 8 requested; ceiling 8, admitted 2. Resource admission: memory headroom 4463038464 bytes, next minimum 199864320; disk headroom 0 bytes, next minimum 536870912 |
| Engineering agents | 3 active / 3 requested; ceiling 3; 0 queued, 2 returned for coordinator, 29 blocked task records. Independent repairs are executing |

Worker counts describe the checkpoint. Requested capacity is configuration. Returned reports still require integration.

- Conversion: row-35-table-8722f20db164d50bd9960087 — Resolve exact input and convert native table
- Conversion: row-50-table-683096e96b1c4a5bfad00a36 — Resolve exact input and convert native table
- Repair: auto-1627d8c9836f0611d784 — Resolve CDC AtlasPlus (row-24-csv) held jobs
- Repair: auto-7c60a87691538f164901 — Integrate preserved local code repairs
- Repair: auto-f773bac335f8ba6e9045 — Resolve FCC broadband data (census-row-50-reader) held jobs

## Blockers and owner action

**Current blocker:** None reported

Duration not recorded; this checkpoint does not establish when the blocker began.

**Owner action:** No required owner decision is identified by this checkpoint. [Open questions](QUESTIONS.md#open-questions).

### Owner instruction receipt

Fetched revision: `1878066e360912a79b746f5d63bb6b33a71c936ba97f4815c064461d3d8a1e07`. Received: 2026-12-15 13:24:01 CST (2026-12-15 19:24:01 UTC). Settings: applied. Instructions: received. Runtime settings applied; prose directions await a scoped application receipt.. Application evidence: [OVERRIDES.md](OVERRIDES.md) · [QUESTIONS.md](QUESTIONS.md). Receipt and review alone do not establish applied behavior.

### Control application receipt

Applied at 2026-12-15 13:25:51 CST (2026-12-15 19:25:51 UTC). Local owner settings: action, budget_usd, github_seconds, project_budget_usd, shell_seconds. Use `substancenet controls` to compare current requests with this receipt.

[Owner commands](MASTER.md#owner-commands) · [GitHub settings](OVERRIDES.md#supervisor-settings).

### Returned engineering results

- Resolve CMS Provider of Services file (row-29-gzip) held jobs: Repair result awaits supervisor integration
- Resolve DEA NFLIS-Drug public data (row-21-csv) held jobs: Repair result awaits supervisor integration

### Blocked engineering task records

Attempts can overlap; these are not independently established source exclusions.

- Resolve ACS county-to-county migration flows (row-58-gzip) held jobs: Retained engineering blocker; private task receipt contains details
- Resolve CMS Provider of Services file (row-29-gzip) failed jobs: Retained engineering blocker; private task receipt contains details
- Resolve HUD Continuum of Care boundary files (row-05-gzip) held jobs: Retained engineering blocker; private task receipt contains details
- Resolve BEA county personal income (row-36-gzip) held jobs: Retained engineering blocker; private task receipt contains details
- Resolve FBI Crime Data Explorer (row-46-zip-csv) held jobs: Retained engineering blocker; private task receipt contains details
- Resolve BLS Local Area Unemployment Statistics (row-34-gzip) held jobs: Retained engineering blocker; private task receipt contains details
- Resolve ACS 5-year county tables (row-47-gzip) held jobs: Retained engineering blocker; private task receipt contains details
- Recover exact scoped input selector: Retained engineering blocker; private task receipt contains details
- Resolve DEA ARCOS retail drug summary reports (row-22-gzip) held jobs: Retained engineering blocker; private task receipt contains details
- Resolve lehd held jobs: Retained engineering blocker; private task receipt contains details
- Resolve CMS Provider of Services file (row-29-gzip) held jobs: Retained engineering blocker; private task receipt contains details
- Resolve CMS Medicare Part D prescribers (row-18-csv) failed jobs: Retained engineering blocker; private task receipt contains details
- ACS adoption coordinator: Retained engineering blocker; private task receipt contains details
- Inventory snapshot package blockers: Retained engineering blocker; private task receipt contains details
- Resolve CMS Provider of Services file (row-29-gzip) failed jobs: Retained engineering blocker; private task receipt contains details
- Resolve HUD Continuum of Care boundary files (row-05-gzip) held jobs: Retained engineering blocker; private task receipt contains details
- Resolve BEA county personal income (row-36-gzip) held jobs: Retained engineering blocker; private task receipt contains details
- Resolve BLS Local Area Unemployment Statistics (row-34-gzip) held jobs: Retained engineering blocker; private task receipt contains details
- Resolve ACS 5-year county tables (row-47-gzip) held jobs: Retained engineering blocker; private task receipt contains details
- Resolve CMS Provider of Services file (row-29-gzip) held jobs: Retained engineering blocker; private task receipt contains details
- Resolve CMS Medicare Part D prescribers (row-18-csv) failed jobs: Retained engineering blocker; private task receipt contains details
- Resolve DEA ARCOS retail drug summary reports (row-22-csv) held jobs: Retained engineering blocker; private task receipt contains details
- Identify package integration action: Retained engineering blocker; private task receipt contains details
- Identify public table integration action: Retained engineering blocker; private task receipt contains details
- Design ASR fixed-width adapter: Retained engineering blocker; private task receipt contains details
- Resolve HUD Continuum of Care boundary files (row-05-gzip) held jobs: Retained engineering blocker; private task receipt contains details
- Resolve CMS Medicare Part D prescribers (row-18-csv) failed jobs: Retained engineering blocker; private task receipt contains details
- Resolve DEA ARCOS retail drug summary reports (row-22-csv) held jobs: Retained engineering blocker; private task receipt contains details
- Build deterministic linked inventory assembly: Retained engineering blocker; private task receipt contains details

### Reported conversion failures and holds

Distinct messages in the published issue sample; this is not a complete classification.

- BLS Local Area Unemployment Statistics (row-34-csv): SourceReferenceError: No cleanup preservation receipt matches this identity; resolve its retained source/release receipt if it was already remote before cleanup
- CMS Provider of Services file (row-29-json): MasterDataError: Invalid JSON object or missing path property 'object metadata'
- HRSA shortage area designations (row-27-json): MasterDataError: Invalid JSON object or missing path property 'object metadata'
- CDC AtlasPlus (row-24-json): MasterDataError: Expected JSON token '{' at character 1
- BEA county personal income (row-36-zip-csv): MasterDataError: Native logical record 784 has 1 fields; expected 62. No row was dropped.
- DEA NFLIS-Drug public data (row-21-json): MasterDataError: Expected JSON token '{' at character 6
- Census Small Area Health Insurance Estimates (row-33-zip-csv): MasterDataError: Input header does not match the explicit native field names/positions
- CDC buprenorphine and naloxone dispensing rates (row-15-json): SourceReferenceError: No cleanup preservation receipt matches this identity; resolve its retained source/release receipt if it was already remote before cleanup
- CDC WONDER multiple cause of death (row-09-json): MasterDataError: Invalid JSON object or missing path property 'object metadata'
- HUD Continuum of Care boundary files (row-05-json): CART page reader requires an exact retained offset page
- HUD-USPS ZIP Code Crosswalk and Census ZCTA relationship files (row-04-json): MasterDataError: Invalid JSON object or missing path property 'object metadata'
- OMB metropolitan and micropolitan delineation files (row-03-json): MasterDataError: Expected JSON token '{' at character 6
- Census county population estimates (row-02-json): MasterDataError: Invalid JSON object or missing path property 'object metadata'
- LEHD origin-destination files (row-56-json): MasterDataError: Expected JSON token '{' at character 6
- ACS 5-year county tables (row-47-csv): SourceReferenceError: No cleanup preservation receipt matches this identity; resolve its retained source/release receipt if it was already remote before cleanup
- HUD Comprehensive Housing Affordability Strategy (row-43-json): MasterDataError: Invalid JSON object or missing path property 'object metadata'
- Census county population estimates (row-02-zip-csv): MasterDataError: Input header does not match the explicit native field names/positions
- Census Building Permits Survey (row-42-csv): MasterDataError: Input header does not match the explicit native field names/positions
- Census Small Area Income and Poverty Estimates (row-37-json): MasterDataError: Invalid JSON object or missing path property 'object metadata'
- Census Small Area Income and Poverty Estimates (row-37-csv): Text census lacks an explicit delimiter or established native layout
- CMS Provider of Services file (row-29-csv): UnicodeDecodeError: 'utf-8' codec can't decode byte 0x96 in position 2466: invalid start byte
- BEA county personal income (row-36-zip-csv): MasterDataError: Native logical record 1313 has 1 fields; expected 62. No row was dropped.
- HRSA shortage area designations (row-27-json): MasterDataError: Expected JSON token '{' at character 6
- CDC AtlasPlus (row-24-json): MasterDataError: Invalid JSON object or missing path property 'object metadata'
- CMS Medicare Part D prescribers (row-18-csv): Unrecognized CMS positional part

## Source-family outcomes

A reconciled source-family outcome table was not retained in this checkpoint. The failure sample and engineering task list above are partial evidence; they are not family completion totals.

## Original task outcomes

83,672 physically complete / 84,628 known original task IDs; 25 adopted outputs included in the completed count. 316 failed, 638 held, 2 pending

**Measured at:** 2026-12-15 13:33:43 CST (2026-12-15 19:33:43 UTC).

**Scope:** Distinct original task_id values in the retained journal; pilot families excluded. Not reconciled whole-master coverage.

## Supporting counts

| Measure | Status |
|---|---|
| Tracked batch jobs | 83,786 / 84,743 (98.9%) validated; 83,755 converted, 31 reused in batch journals |
| Batch remaining | 955 need attention: 316 failed, 639 held; 0 pending, 2 running, 0 awaiting validation |
| Whole collection | 120,794 frozen catalog entries; whole-master coverage has not been reconciled |
| Batch outputs | 5,600,676,190 records; 58.92 GiB in batch outputs |

Batch totals describe journal jobs, including private pilots; they do not establish unique source-table coverage. Their percentage is not final-product completion. Physical conversion, provenance completeness, canonical coverage and public release disposition remain separate.

## Budget and publication

Run $1.25 / $60.00; $57.71 available this run; reserved $1.04. Project $59.78 / $200.00; $139.18 remaining after reservations; reserved $1.04.

GitHub publication recorded: **published**. Package: Retained physical conversion; provenance and release dispositions remain separate.

Run: `20261215T192551Z-parquet-master-118f5e67`. Budget epoch: `parquet-master-v1`. Input revision: `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`.

[Machine-readable checkpoint](master/first-2025-12/progress.json).
