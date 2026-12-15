# SubstanceNet Parquet master progress

Recorded state: **running**. Stage: **Account for tables and provenance**.

Checkpoint: **2026-12-15 13:24:16 CST (2026-12-15 19:24:16 UTC)**. This is a saved observation; live process state is unverified.

**Final product:** Source-native Parquet, a sibling source-document map linking native records and fields to their retained inputs, and a read-only access interface. Original-file packaging and public upload readiness are tracked separately.

**Current work at checkpoint:** Loading retained work and the current objective

**Last recorded plan:** Resolve canonical coverage, assemble linked inventories, test access against the actual package, and verify before publication.

[Dashboard](STATUS.md) · [Open questions](QUESTIONS.md#open-questions) · [Owner directions](OVERRIDES.md#current-owner-directions)

## File processing estimate

**~65.5% files complete (23,103 / 35,245 data files).** 23,103 completed; 495 partial; 10,579 pending; 1,068 blocked; 31,360 non-data references outside the data denominator.

Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity. One source-qualified frozen census asset ID with native data tables or an acquired non-reference asset awaiting a table/reader mapping. Equal file weight; not content-deduplicated or byte-weighted.

Measured at 2026-12-15 13:24:12 CST (2026-12-15 19:24:12 UTC).

| Measure | Status |
|---|---|
| Data files in denominator | 35,245 |
| Completed files | 23,103 |
| Partially completed files | 495 |
| Pending files | 10,579 |
| Blocked files | 1,068 |
| Non-data references, outside denominator | 31,360 |
| Data files without native table entries | 6 |
| Files needing a reader or table mapping | 243 |

- Approximate physical processing coverage from retained metadata; payloads and Parquet are not reopened or hashed.
- Partially completed files receive no completed-file credit. Files without native table mappings remain visible as blocked work.
- Known documentary/control/transport assets without data tables and explicit reference-only tables are listed separately from the data denominator.
- Final assembly, source-document linkage, provenance completeness and demonstrated read-only access remain separate milestones.

**Final assembly:** No completed master/source-document assembly recorded. **Read-only access:** No completed read-only access demonstration recorded.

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
| Master and sibling source documents | No completed master/source-document assembly recorded | Not separately recorded |

## Recent advancement

**Interval:** 2026-12-15 13:24:14 CST (2026-12-15 19:24:14 UTC) to 2026-12-15 13:24:16 CST (2026-12-15 19:24:16 UTC).

0 original tasks resolved; 0 existing outputs adopted

**Last recorded advancement:** 2026-12-15 13:24:14 CST (2026-12-15 19:24:14 UTC); 2s elapsed through this checkpoint.

Advancement counts refer to canonical task outcomes and retained receipts; retries and private pilots do not add unique coverage.

Evidence: [master/first-2025-12/progress.json](master/first-2025-12/progress.json).

## Worker assignments

| Measure | Status |
|---|---|
| Conversion workers | 0 active / 8 requested; ceiling 8, admitted unknown. No conversion coordinator is running |
| Engineering agents | 3 active / 3 requested; ceiling 3; 0 queued, 2 returned for coordinator, 29 blocked task records. Independent repairs are executing |

Worker counts describe the checkpoint. Requested capacity is configuration. Returned reports still require integration.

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

Applied at 2026-12-15 13:24:01 CST (2026-12-15 19:24:01 UTC). Local owner settings: action, budget_usd, github_seconds, project_budget_usd, shell_seconds. Use `substancenet controls` to compare current requests with this receipt.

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

- CMS Provider of Services file (row-29-gzip): Requires source role or derivation reconciliation
- CMS Provider of Services file (row-29-gzip): KeyError: 'delimiter'
- CMS Provider of Services file (row-29-csv): UnicodeDecodeError: 'utf-8' codec can't decode byte 0x8d in position 1927: invalid start byte
- CMS Provider of Services file (row-29-csv): UnicodeDecodeError: 'utf-8' codec can't decode byte 0x96 in position 7743: invalid start byte
- CMS Provider of Services file (row-29-csv): SourceReferenceError: Pinned Git object is unavailable: 6dd302787fbf6995ac15d32c2b5fc8e37192d8e3:snapshots/first-2025-12/row_29/native-originals/Hospital_and_other.DATA.Q4_2025.csv.sidecar.json; fetch the recorded commit or use its preservation receipt
- CMS Provider of Services file (row-29-gzip): ValueError: Source selector is not a scoped source artifact path

## Source-family outcomes

A reconciled source-family outcome table was not retained in this checkpoint. The failure sample and engineering task list above are partial evidence; they are not family completion totals.

## Original task outcomes

83,328 physically complete / 84,299 known original task IDs; 25 adopted outputs included in the completed count. 210 failed, 761 held, 0 pending

**Measured at:** 2026-12-15 13:24:14 CST (2026-12-15 19:24:14 UTC).

**Scope:** Distinct original task_id values in the retained journal; pilot families excluded. Not reconciled whole-master coverage.

## Supporting counts

| Measure | Status |
|---|---|
| Tracked batch jobs | 83,441 / 84,414 (98.8%) validated; 83,441 converted, 0 reused in batch journals |
| Batch remaining | 973 need attention: 211 failed, 762 held; 0 pending, 0 running, 0 awaiting validation |
| Whole collection | 120,794 frozen catalog entries; whole-master coverage has not been reconciled |
| Batch outputs | 5,486,985,627 records; 57.79 GiB in batch outputs |

Batch totals describe journal jobs, including private pilots; they do not establish unique source-table coverage. Their percentage is not final-product completion. Physical conversion, provenance completeness, canonical coverage and public release disposition remain separate.

## Budget and publication

Run $58.51 / $60.00; $1.10 available this run; reserved $0.39. Project $58.51 / $200.00; $141.10 remaining after reservations; reserved $0.39.

GitHub publication recorded: **published**. Package: Private batch; package not assembled.

Run: `20261214T230036Z-parquet-master-125380b1`. Budget epoch: `parquet-master-v1`. Input revision: `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`.

[Machine-readable checkpoint](master/first-2025-12/progress.json).
