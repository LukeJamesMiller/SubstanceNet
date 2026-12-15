# SubstanceNet Parquet master progress

Recorded state: **failed**. Stage: **Convert native tables**.

Checkpoint: **2026-12-15 13:38:25 CST (2026-12-15 19:38:25 UTC)**. This is a saved observation; live process state is unverified.

**Final product:** Source-native Parquet, a sibling source-document map linking native records and fields to their retained inputs, and a read-only access interface. Original-file packaging and public upload readiness are tracked separately.

**Current work at checkpoint:** Converting eligible retained census tables across source families

**Last recorded plan:** Resolve canonical coverage, assemble linked inventories, test access against the actual package, and verify before publication.

[Dashboard](STATUS.md) · [Open questions](QUESTIONS.md#open-questions) · [Owner directions](OVERRIDES.md#current-owner-directions)

## File processing estimate

**~66.2% files complete (23,345 / 35,245 data files).** 23,345 completed; 511 partial; 10,054 pending; 1,335 blocked; 31,360 non-data references outside the data denominator.

Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity. One source-qualified frozen census asset ID with native data tables or an acquired non-reference asset awaiting a table/reader mapping. Equal file weight; not content-deduplicated or byte-weighted.

Measured at 2026-12-15 13:38:16 CST (2026-12-15 19:38:16 UTC).

| Measure | Status |
|---|---|
| Data files in denominator | 35,245 |
| Completed files | 23,345 |
| Partially completed files | 511 |
| Pending files | 10,054 |
| Blocked files | 1,335 |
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

**Interval:** 2026-12-15 13:33:45 CST (2026-12-15 19:33:45 UTC) to 2026-12-15 13:38:25 CST (2026-12-15 19:38:25 UTC).

59 original tasks resolved; 0 existing outputs adopted

**Last recorded advancement:** 2026-12-15 13:38:25 CST (2026-12-15 19:38:25 UTC).

Advancement counts refer to canonical task outcomes and retained receipts; retries and private pilots do not add unique coverage.

Evidence: [master/first-2025-12/progress.json](master/first-2025-12/progress.json).

## Worker assignments

| Measure | Status |
|---|---|
| Conversion workers | 1 active / 8 requested; ceiling 8, admitted 1. Resource admission: memory headroom 4754141184 bytes, next minimum 252399616; disk headroom 45297664 bytes, next minimum 536871410 |
| Engineering agents | 3 active / 3 requested; ceiling 3; 0 queued, 22 returned for coordinator, 29 blocked task records. Independent repairs are executing |

Worker counts describe the checkpoint. Requested capacity is configuration. Returned reports still require integration.

- Conversion: row-21-table-b839542518798b015b3a7e41 — Resolve exact input and convert native table
- Repair: auto-71938558e24f9faa251d — Resolve HUD Comprehensive Housing Affordability Strategy (row-43-zip-csv) failed jobs
- Repair: auto-b25f5ba1fcbd707805b4 — Resolve Census county population estimates (row-02-zip-csv) failed jobs
- Repair: auto-b5c8d4ffb3182818561a — Resolve CMS Medicare Part D prescribers (row-18-csv) held jobs

## Blockers and owner action

**Current blocker:** CompactionBudgetError: Binding instructions and current work memory require 120626 bytes; the input budget is 120000. Reduce referenced document text or redundant working-memory detail; instructions were not dropped.

Recorded since 2026-12-15 13:38:25 CST (2026-12-15 19:38:25 UTC); unchanged for 0s at this checkpoint.

**Owner action:** No required owner decision is identified by this checkpoint. [Open questions](QUESTIONS.md#open-questions).

### Owner instruction receipt

Fetched revision: `1878066e360912a79b746f5d63bb6b33a71c936ba97f4815c064461d3d8a1e07`. Received: 2026-12-15 13:24:01 CST (2026-12-15 19:24:01 UTC). Settings: applied. Instructions: received. Runtime settings applied; prose directions await a scoped application receipt.. Application evidence: [OVERRIDES.md](OVERRIDES.md) · [QUESTIONS.md](QUESTIONS.md). Receipt and review alone do not establish applied behavior.

### Control application receipt

Applied at 2026-12-15 13:25:51 CST (2026-12-15 19:25:51 UTC). Local owner settings: action, budget_usd, github_seconds, project_budget_usd, shell_seconds. Use `substancenet controls` to compare current requests with this receipt.

[Owner commands](MASTER.md#owner-commands) · [GitHub settings](OVERRIDES.md#supervisor-settings).

### Returned engineering results

- Resolve CMS Provider of Services file (row-29-gzip) held jobs: Repair result awaits supervisor integration
- Resolve DEA NFLIS-Drug public data (row-21-csv) held jobs: Repair result awaits supervisor integration
- Resolve CDC AtlasPlus (row-24-csv) held jobs: Repair result awaits supervisor integration
- Integrate preserved local code repairs: Supervisor capability decision required
- Resolve FCC broadband data (census-row-50-reader) held jobs: Supervisor capability decision required
- Resolve CMS Provider of Services file (census-row-29-reader) held jobs: Supervisor capability decision required
- Resolve CMS Provider of Services file (census-row-29-reader) held jobs: Repair result awaits supervisor integration
- Resolve FBI Crime Data Explorer (census-row-46-reader) held jobs: Repair result awaits supervisor integration
- Resolve HUD-USPS ZIP Code Crosswalk and Census ZCTA relationship files (row-04-json) failed jobs: Supervisor capability decision required
- Resolve CDC WONDER multiple cause of death (row-09-json) failed jobs: Supervisor capability decision required
- Resolve HUD Continuum of Care boundary files (row-05-json) held jobs: Repair result awaits supervisor integration
- Resolve CDC buprenorphine and naloxone dispensing rates (row-15-json) failed jobs: Supervisor capability decision required
- Resolve CDC WONDER multiple cause of death (row-09-json) failed jobs: Supervisor capability decision required
- Resolve DEA NFLIS-Drug public data (row-21-json) failed jobs: Supervisor capability decision required
- Resolve Census Small Area Health Insurance Estimates (row-33-zip-csv) failed jobs: Supervisor capability decision required
- Resolve OMB metropolitan and micropolitan delineation files (row-03-json) failed jobs: Supervisor capability decision required
- Resolve Census Small Area Income and Poverty Estimates (row-37-csv) held jobs: Supervisor capability decision required
- Resolve Census Building Permits Survey (row-42-csv) failed jobs: Supervisor capability decision required
- Resolve BLS Local Area Unemployment Statistics (row-34-csv) failed jobs: Supervisor capability decision required
- Resolve ACS 5-year county tables (row-47-csv) failed jobs: Supervisor capability decision required
- Resolve DEA NFLIS-Drug public data (census-row-21-reader) held jobs: Supervisor capability decision required
- Resolve Census county population estimates (row-02-json) failed jobs: Supervisor capability decision required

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

- HUD Comprehensive Housing Affordability Strategy (row-43-gzip): Resource admission: memory headroom 4974624768 bytes, next minimum 226226176; disk headroom 179699712 bytes, next minimum 536871410
- HUD Fair Market Rents (row-40-gzip): Resource admission: memory headroom 4974555136 bytes, next minimum 226226176; disk headroom 179699712 bytes, next minimum 536871410
- Census County Business Patterns (row-38-gzip): Resource admission: memory headroom 4974514176 bytes, next minimum 226226176; disk headroom 179699712 bytes, next minimum 536871410
- BEA county personal income (row-36-gzip): Resource admission: memory headroom 4974510080 bytes, next minimum 226226176; disk headroom 179699712 bytes, next minimum 536872682
- BLS Quarterly Census of Employment and Wages (row-35-parquet): Resource admission: memory headroom 4974493696 bytes, next minimum 226226176; disk headroom 179699712 bytes, next minimum 536872682
- BLS Quarterly Census of Employment and Wages (row-35-gzip): Resource admission: memory headroom 4974473216 bytes, next minimum 226226176; disk headroom 179703808 bytes, next minimum 536872682
- Census county population estimates (row-02-zip-csv): MasterDataError: Input header does not match the explicit native field names/positions
- BLS Local Area Unemployment Statistics (row-34-gzip): Resource admission: memory headroom 4979081216 bytes, next minimum 226230272; disk headroom 179712000 bytes, next minimum 536872682
- CMS Provider of Services file (row-29-json): Resource admission: memory headroom 4953821184 bytes, next minimum 226230272; disk headroom 179712000 bytes, next minimum 536871518
- CMS Provider of Services file (row-29-gzip): Resource admission: memory headroom 4969189376 bytes, next minimum 226230272; disk headroom 179712000 bytes, next minimum 536871518
- CMS Provider of Services file (row-29-csv): Resource admission: memory headroom 4969209856 bytes, next minimum 226230272; disk headroom 179712000 bytes, next minimum 301420245
- DEA ARCOS retail drug summary reports (row-22-gzip): Resource admission: memory headroom 4983074816 bytes, next minimum 226230272; disk headroom 179712000 bytes, next minimum 301420245
- CMS Medicare Part D prescribers (row-18-csv): Resource admission: memory headroom 4982984704 bytes, next minimum 226230272; disk headroom 179712000 bytes, next minimum 301420245
- CDC WONDER multiple cause of death (row-09-parquet): Resource admission: memory headroom 4982956032 bytes, next minimum 226230272; disk headroom 179712000 bytes, next minimum 301420245
- HUD Comprehensive Housing Affordability Strategy (row-43-zip-csv): UnicodeDecodeError: 'utf-8' codec can't decode byte 0xf1 in position 840: invalid continuation byte
- CDC WONDER multiple cause of death (row-09-json): Resource admission: memory headroom 4991295488 bytes, next minimum 226963456; disk headroom 179822592 bytes, next minimum 301420245
- HUD Continuum of Care boundary files (row-05-gzip): Resource admission: memory headroom 4991295488 bytes, next minimum 226963456; disk headroom 179822592 bytes, next minimum 301420245
- HUD-USPS ZIP Code Crosswalk and Census ZCTA relationship files (row-04-json): Resource admission: memory headroom 4991188992 bytes, next minimum 226963456; disk headroom 179822592 bytes, next minimum 301420245
- HUD-USPS ZIP Code Crosswalk and Census ZCTA relationship files (row-04-gzip): Resource admission: memory headroom 4985851904 bytes, next minimum 226963456; disk headroom 179822592 bytes, next minimum 301420245
- Census county population estimates (row-02-json): Resource admission: memory headroom 4984750080 bytes, next minimum 226963456; disk headroom 179822592 bytes, next minimum 301420245
- BEA county personal income (row-36-zip-csv): MasterDataError: Native logical record 2164 has 1 fields; expected 62. No row was dropped.
- ACS county-to-county migration flows (row-58-gzip): Resource admission: memory headroom 4978380800 bytes, next minimum 226963456; disk headroom 179822592 bytes, next minimum 301420245
- LEHD origin-destination files (row-56-parquet): Resource admission: memory headroom 4995076096 bytes, next minimum 226963456; disk headroom 179822592 bytes, next minimum 301420245
- LEHD origin-destination files (row-56-json): Resource admission: memory headroom 4966617088 bytes, next minimum 226963456; disk headroom 179822592 bytes, next minimum 301420245
- ACS 5-year county tables (row-47-parquet): Resource admission: memory headroom 4965289984 bytes, next minimum 226963456; disk headroom 179822592 bytes, next minimum 301420245
- ACS 5-year county tables (row-47-gzip): Resource admission: memory headroom 4974678016 bytes, next minimum 226963456; disk headroom 179822592 bytes, next minimum 301420245
- FBI Crime Data Explorer (row-46-parquet): Resource admission: memory headroom 4971716608 bytes, next minimum 226963456; disk headroom 179822592 bytes, next minimum 301420245
- HUD Comprehensive Housing Affordability Strategy (row-43-parquet): Resource admission: memory headroom 4971692032 bytes, next minimum 226963456; disk headroom 179822592 bytes, next minimum 301420245
- HUD Comprehensive Housing Affordability Strategy (row-43-json): Resource admission: memory headroom 4988715008 bytes, next minimum 226963456; disk headroom 179036160 bytes, next minimum 536871386
- HUD Comprehensive Housing Affordability Strategy (row-43-gzip): Resource admission: memory headroom 4987506688 bytes, next minimum 226975744; disk headroom 179625984 bytes, next minimum 536871386

## Source-family outcomes

A reconciled source-family outcome table was not retained in this checkpoint. The failure sample and engineering task list above are partial evidence; they are not family completion totals.

## Original task outcomes

83,731 physically complete / 85,013 known original task IDs; 25 adopted outputs included in the completed count. 320 failed, 961 held, 1 pending

**Measured at:** 2026-12-15 13:38:25 CST (2026-12-15 19:38:25 UTC).

**Scope:** Distinct original task_id values in the retained journal; pilot families excluded. Not reconciled whole-master coverage.

## Supporting counts

| Measure | Status |
|---|---|
| Tracked batch jobs | 83,845 / 85,128 (98.5%) validated; 83,814 converted, 31 reused in batch journals |
| Batch remaining | 1,282 need attention: 320 failed, 962 held; 0 pending, 1 running, 0 awaiting validation |
| Whole collection | 120,794 frozen catalog entries; whole-master coverage has not been reconciled |
| Batch outputs | 5,679,756,701 records; 59.55 GiB in batch outputs |

Batch totals describe journal jobs, including private pilots; they do not establish unique source-table coverage. Their percentage is not final-product completion. Physical conversion, provenance completeness, canonical coverage and public release disposition remain separate.

## Budget and publication

Run $16.72 / $60.00; $42.89 available this run; reserved $0.39. Project $75.25 / $200.00; $124.36 remaining after reservations; reserved $0.39.

GitHub publication recorded: **published**. Package: Retained physical conversion; provenance and release dispositions remain separate.

Run: `20261215T192551Z-parquet-master-118f5e67`. Budget epoch: `parquet-master-v1`. Input revision: `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`.

[Machine-readable checkpoint](master/first-2025-12/progress.json).
