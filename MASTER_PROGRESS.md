# SubstanceNet Parquet master progress

Recorded state: **running**. Stage: **Convert native tables**.

Checkpoint: **2026-12-15 12:27:42 CST (2026-12-15 18:27:42 UTC)**. This is a saved observation; live process state is unverified.

**Final product:** Source-native Parquet, indexed record/field provenance, a read-only access interface, and one linked, upload-ready collection of originals, data and code.

**Current work at checkpoint:** Frozen Census row-35-gzip-private-unresolved parallel batch

**Last recorded plan:** Reconcile remaining canonical coverage and lineage; assemble linked component inventories and test the read-only interface against the actual package.

[Dashboard](STATUS.md) · [Open questions](QUESTIONS.md#open-questions) · [Owner directions](OVERRIDES.md#current-owner-directions)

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
| Coverage and provenance | 120,794 frozen catalog entries; whole-master coverage has not been reconciled | Not separately recorded |
| Read-only access interface | No completed access demonstration recorded | Not separately recorded |
| Linked release collection | Private batch; package not assembled | Not separately recorded |

## Recent advancement

**Interval:** 2026-12-15 12:22:40 CST (2026-12-15 18:22:40 UTC) to 2026-12-15 12:27:42 CST (2026-12-15 18:27:42 UTC).

2 original tasks resolved; 0 existing outputs adopted

**Last recorded advancement:** 2026-12-15 12:27:42 CST (2026-12-15 18:27:42 UTC); 0s elapsed through this checkpoint.

Advancement counts refer to canonical task outcomes and retained receipts; retries and private pilots do not add unique coverage.

Evidence: [master/first-2025-12/progress.json](master/first-2025-12/progress.json).

## Worker assignments

| Measure | Status |
|---|---|
| Conversion workers | 1 active / 8 requested; ceiling 8, admitted 1 |
| Engineering agents | 0 active / 3 requested; ceiling 3; 0 queued, 3 returned for coordinator, 28 blocked task records. Repair results await supervisor application/review |

Worker counts describe the checkpoint. Requested capacity is configuration. Returned reports still require integration.

- Conversion: row-35-table-03d01a79fee463158ea1fca8 — Resolve exact input and convert native table

## Blockers and owner action

**Current blocker:** TimeoutError: The selected command timeout elapsed; existing outputs and journal are retained.

Recorded since 2026-12-15 12:24:49 CST (2026-12-15 18:24:49 UTC); unchanged for 2m 52s at this checkpoint.

**Owner action:** No required owner decision is identified by this checkpoint. [Open questions](QUESTIONS.md#open-questions).

### Owner instruction receipt

Fetched revision: `bc6db010f8bdbf04590a017f0a018a1f4c10ea49f0d19253693a4ec39314902b`. Received: 2026-12-15 11:55:59 CST (2026-12-15 17:55:59 UTC). Settings: applied. Instructions: received. Runtime settings applied; prose directions await a scoped application receipt.. Application evidence: [OVERRIDES.md](OVERRIDES.md) · [QUESTIONS.md](QUESTIONS.md). Receipt and review alone do not establish applied behavior.

### Control application receipt

Applied at 2026-12-15 12:12:44 CST (2026-12-15 18:12:44 UTC). Local owner settings: action, budget_usd, github_seconds, project_budget_usd, shell_seconds. Use `substancenet controls` to compare current requests with this receipt.

[Owner commands](MASTER.md#owner-commands) · [GitHub settings](OVERRIDES.md#supervisor-settings).

### Returned engineering results

- Resolve CMS Provider of Services file (row-29-gzip) held jobs: Repair result is ready for supervisor application/review
- Resolve DEA ARCOS retail drug summary reports (row-22-csv) held jobs: Repair result is ready for supervisor application/review
- Resolve CDC opioid dispensing rates (row-14-csv) held jobs: Repair result is ready for supervisor application/review

### Blocked engineering task records

Attempts can overlap; these are not independently established source exclusions.

- Resolve ACS county-to-county migration flows (row-58-gzip) held jobs: Kansas extract needs exact frozen manifest lineage; no reader change or retry justified yet.
- Resolve CMS Provider of Services file (row-29-gzip) failed jobs: Exact scoped selector not established; obtain indexed asset identity before authorizing retry.
- Resolve HUD Continuum of Care boundary files (row-05-gzip) held jobs: Need digest-qualified frozen CART input and recipe before relaxing role gate; no retry.
- Resolve BEA county personal income (row-36-gzip) held jobs: Row 36 requires exact MSA layout artifact role and derivation evidence; no CSV retry.
- Resolve FBI Crime Data Explorer (row-46-zip-csv) held jobs: 88 private legacy-occurrence holds remain; do not substitute snapshot ZIPs or retry without exact occurrence scope and preservation evidence.
- Resolve BLS Local Area Unemployment Statistics (row-34-gzip) held jobs: Need exact row 34 routing and receipt-backed lineage; no retry.
- Resolve ACS 5-year county tables (row-47-gzip) held jobs: 2012–2016 geography extract is separate from verified 2024 originals. Keep hold pending exact output and native input binding.
- Recover exact scoped input selector: Scoped pinned lookup identified asset row-29-asset-a5b1c1820d7cd4d67d266bb3; table evidence names multiple prepared partitions. No exact member selected and no retry performed.
- Resolve DEA ARCOS retail drug summary reports (row-22-gzip) held jobs: No exact derivation binding; retain source-role hold without retry.
- Resolve lehd held jobs: No exact surviving manifest established by bounded search; preserve receipts and do not use generic retry or rerun aggregation.
- Resolve CMS Provider of Services file (row-29-gzip) held jobs: No exact preserved edition manifest binding; retain source-role hold and do not retry.
- Resolve CMS Medicare Part D prescribers (row-18-csv) failed jobs: Private JSONL occurrence requires its exact preservation and partition manifest binding; no snapshot matcher substitution or CSV retry.
- ACS adoption coordinator: Verified single B01001 adoption already reconciled; size-only preflight does not establish payload identity for other candidates. No bulk promotion.
- Inventory snapshot package blockers: Scoped origin-receipt lookup did not establish public packaging eligibility; staged bytes not promoted.
- Resolve CMS Provider of Services file (row-29-gzip) failed jobs: No exact preserved identity for the full private QIES path; no prefix stripping or gzip retry. Separately integrated completed row-29 CSV receipts.
- Resolve HUD Continuum of Care boundary files (row-05-gzip) held jobs: Frozen inventory identifies retained CART gzip but does not establish its upstream transformation. No publication promotion or family retry.
- Resolve BEA county personal income (row-36-gzip) held jobs: Parent ZIP evidence does not bind the layout output; no release promotion or retry.
- Resolve BLS Local Area Unemployment Statistics (row-34-gzip) held jobs: Frozen digest binds the retained county gzip but does not establish its upstream recipe. No release promotion; private pilot not yet executed.
- Resolve ACS 5-year county tables (row-47-gzip) held jobs: The scoped receipt exports do not bind the representative gzip. Archive identity and 2024 sequence evidence do not establish 2012–2016 geography lineage. No retry.
- Resolve CMS Provider of Services file (row-29-gzip) held jobs: Exact QIES part identity and upstream binding remain unproved; do not use row-18 lineage or retry this selector without an exact receipt.
- Resolve CMS Medicare Part D prescribers (row-18-csv) failed jobs: No exact private JSONL occurrence binding in scoped receipt exports; snapshot CMS lineage is inapplicable. No retry.
- Resolve DEA ARCOS retail drug summary reports (row-22-csv) held jobs: Confirmed provenance gate precedes decoding. Exact CSV preservation was not established in the scoped exports, and PDF co-listing does not prove extraction lineage. No retry or promotion.
- Identify package integration action: Capacity is not an approved exact member plan; no private cleanup archive promoted.
- Identify public table integration action: Retain private bindings without public promotion; FBI DDL index is a separate catalog-only subset and does not establish original availability.
- Design ASR fixed-width adapter: Routing alone cannot establish width- and edition-specific field spans; no decoder integrated or original job retried.
- Resolve HUD Continuum of Care boundary files (row-05-gzip) held jobs: Reviewed exact HUD selector and private staging proposal. No upstream derivation established; creating a separate pilot would not close the canonical hold. Defer patch and preserve selector evidence.
- Resolve CMS Medicare Part D prescribers (row-18-csv) failed jobs: No exact frozen identity for the private part-004.jsonl.gz occurrence; no retry or reader patch authorized. Evidence-scope rejection is not proof the manifest is missing.
- Build deterministic linked inventory assembly: Reviewed: access prerequisites identified, but no patch or proof of staged membership. Do not infer coverage or lineage from directories.

### Reported conversion failures and holds

Distinct messages in the published issue sample; this is not a complete classification.

- CMS Provider of Services file (row-29-gzip): Requires source role or derivation reconciliation
- HUD Continuum of Care boundary files (row-05-gzip-private-unresolved): KeyError: 'delimiter'
- CMS Provider of Services file (row-29-gzip): KeyError: 'delimiter'
- CMS Provider of Services file (row-29-csv): UnicodeDecodeError: 'utf-8' codec can't decode byte 0x8d in position 1927: invalid start byte
- CMS Provider of Services file (row-29-csv): UnicodeDecodeError: 'utf-8' codec can't decode byte 0x96 in position 7743: invalid start byte
- CMS Provider of Services file (row-29-csv): UnicodeDecodeError: 'utf-8' codec can't decode byte 0x96 in position 3136: invalid start byte
- CMS Provider of Services file (row-29-csv): SourceReferenceError: Pinned Git object is unavailable: 6dd302787fbf6995ac15d32c2b5fc8e37192d8e3:snapshots/first-2025-12/row_29/native-originals/Hospital_and_other.DATA.Q4_2025.csv.sidecar.json; fetch the recorded commit or use its preservation receipt
- CMS Provider of Services file (row-29-gzip): ValueError: Source selector is not a scoped source artifact path

## Source-family outcomes

A reconciled source-family outcome table was not retained in this checkpoint. The failure sample and engineering task list above are partial evidence; they are not family completion totals.

## Original task outcomes

83,312 physically complete / 84,299 known original task IDs; 11 adopted outputs included in the completed count. 218 failed, 769 held, 0 pending

**Measured at:** 2026-12-15 12:27:42 CST (2026-12-15 18:27:42 UTC).

**Scope:** Distinct original task_id values in the retained journal; pilot families excluded. Not reconciled whole-master coverage.

## Supporting counts

| Measure | Status |
|---|---|
| Tracked batch jobs | 83,412 / 84,403 (98.8%) validated; 83,412 converted, 0 reused in batch journals |
| Batch remaining | 990 need attention: 218 failed, 772 held; 0 pending, 1 running, 0 awaiting validation |
| Whole collection | 120,794 frozen catalog entries; whole-master coverage has not been reconciled |
| Batch outputs | 5,461,537,740 records; 57.63 GiB in batch outputs |

Batch totals describe journal jobs, including private pilots; they do not establish unique source-table coverage. Their percentage is not final-product completion. Physical conversion, provenance completeness, canonical coverage and public release disposition remain separate.

## Budget and publication

Run $47.46 / $60.00; $12.54 available this run; reserved $0.00. Project $47.46 / $200.00; $152.54 remaining after reservations; reserved $0.00.

GitHub publication recorded: **published**. Package: Private batch; package not assembled.

Run: `20261214T230036Z-parquet-master-125380b1`. Budget epoch: `parquet-master-v1`. Input revision: `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`.

[Machine-readable checkpoint](master/first-2025-12/progress.json).
