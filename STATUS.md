# SubstanceNet status

## Collection totals

Of 55 selected sources, **15 are Complete, 36 In progress, 0 Blocked and 4 Not started**. The [source progress table](collection_records/PROGRESS.md) identifies remaining work and responsibility for every source. The snapshot covers 46 sources, including nine Drive-hosted originals for row 34 and nine for row 35. Five more sources have staging records only. No GitHub Release upload is counted as complete.

## Action required from Luke

Do not supply another GitHub token under [Q-038](QUESTIONS.md#q-038-ruled) or copy Drive files by hand. Row 9: decide how to handle publication of originals containing publisher-reported zeros under the D176 agreement (Q-039). Collection can continue privately.

## Next agent actions

Continue CDC WONDER: collect the remaining annual and monthly jobs in finite browser batches. Use the authorized Drive links to inspect recovery files. For QCEW, locate the missing 2023 file and predecessor, and continue parsing the eight registered archives in bounded batches. Continue staged-file parsing and the 2020 LEHD inventory independently. Check free disk space when planning the next bulk download.

## Collection in progress

[Q-034](QUESTIONS.md#q-034-ruled) selected 52 sources. The owner recovery instruction at `66a696c5` adds row 15, followed by rows 34 and 35 under `424286ed`, bringing the list to 55. The [first snapshot](snapshots/first-2025-12/manifest.json) covers 46 sources. Nine selected sources have no snapshot files yet: 9, 18, 26, 28, 29, 46, 47, 50 and 56. File presence is not proof of complete coverage. The phase checks have not passed. No class parameters or defaults have been designated.

- **Collected for the inventoried products:** rows 3, 6, 7, 12, 13, 49, 51–55. The [detailed collection record](docs/history/status-20261204.md#current-phase-and-decision) gives the source-specific periods, checks and caveats. Rows 32, 38 and 58 also have reconstructed tables for all inventoried releases; this does not establish all predecessor dates.
- **Partial:** Other sources with snapshot files still have coverage, product or parsing gaps. Each source directory has its own manifest. The [access inventory](access_test/SUMMARY.md) is not a collection checklist. Rows 19, 20, 25, 30 and 60 remain Deferred outside the first collection. Row 31 is Out. The new owner handoff at `66a696c5` authorizes a further recovery pass for the eight Deferred sources. Rows 15, 34 and 35 now meet Ready criteria.

- **HUD Continuum of Care boundaries (row 5):** The historical HUD GIS layer yielded 3,118 features in eight vintage groups labeled 2016–2022. All attributes and polygons reconstructed. The two vintages labeled 2022 remain distinct. Three national boundary archives cover 2023–2025. These are native grantee areas, not county assignments. The first publication date of the 2016 predecessor candidate is unverified.

- **CDC opioid dispensing rates (row 14):** The 2017 and 2018 county tables and the 2019–2024 county map are parsed. The map supplies 18,864 county-years, including 356 unavailable rates. The last pre-2017 release remains unverified. No 2025 observations are in the supplied map. See the [county-map checks](snapshots/first-2025-12/row_14/county-map-issues.json).

- **CBP nationwide drug seizures (row 23):** All six listed CSVs and the December 2022 dictionary are in the snapshot. The earliest supplied observation is October 2018. Keep field offices and sectors separate from counties. See the [historical release checks](snapshots/first-2025-12/row_23/historical-issues.json).
- **Eviction Lab (row 45):** Both county products cover 2000–2018. The [proprietary counts](snapshots/first-2025-12/row_45/proprietary-issues.json) reconstruct 59,717 records separately from the estimates. The estimates codebook is in the snapshot; it does not define the proprietary rate denominator.

- **HUD Comprehensive Housing Affordability Strategy (row 43):** All 3,221 county features in the HUD eGIS inventory are [collected and reconstructed](snapshots/first-2025-12/row_43/data-issues.json). The service provides no observation period or county vintage. The HUD User file selector returned an empty HTTP 202; seek a dated official county attachment before assigning any observations to collection years. HUD eGIS publication is authorized.

- **FHWA National Highway System (row 59):** Both authorized editions are [collected and reconstructed](snapshots/first-2025-12/row_59/manifest.json): 491,605 May 2024 segments and 492,005 August 2025 segments. Each derived distribution includes the full original edition metadata. Native attributes and geometry remain separate by edition; no county edges have been constructed.

## Owner actions and next work

[Q-038](QUESTIONS.md#q-038-ruled) authorizes the existing GitHub API credential for Release publication. `SUBSTANCENET_RELEASE_TOKEN` is absent from the collector environment. No authenticated upload was attempted, so no authentication or repository permission failure is established. Owner revision `c962b5af` assigns credential forwarding to the runtime for a later normal launch. No additional owner credential entry or token is requested. The runtime credential-forwarding fix is installed for the next normal launch. Four synthetic environment tests passed. The running supervisor was not restarted; live upload access remains untested. Luke marked Q-038 ruled in `cf0d9c2e`. The authorized Release uploads remain pending. The [eight December 4 handoff originals](manual/packages/collection-20261204/registration.json) for rows 14, 23 and 45 are registered and integrated. Six CBP and Eviction Lab download times were not supplied; do not infer them or request duplicate files. Q-035 canceled earlier MIT Election Lab versions. No version comparisons or repeat downloads for verification are due.

The [Drive listing](collection_records/drive/visible-files.json) contains 50 visible file IDs. Names are leads, not verified payloads. Owner revision `424286ed` permits normal unattended transfers from this folder notwithstanding robots.txt. Seven BLS dictionary attachments returned HTTP 200. Their [receipts](collection_records/drive/transfers/) record 442,061 bytes; they are not county observations. Keep Drive originals outside Git. Do not infer upload or publisher retrieval times from modification times.

**CDC buprenorphine and naloxone dispensing rates (row 15):** Both official JSONs were validated from the [owner ZIP](SubstanceNet_Deferred_Source_Recovery.zip), not downloaded from Drive. The [derived tables](snapshots/first-2025-12/row_15/manifest.json) reconstruct all 612 state-year-product records. Neither map supplies 2017, 2018 or 2025. No predecessor is verified. Q-012 applies. No CSV export is due.

1. Stage the remaining ACS 5-year Summary File editions from the [Census directory inventory](collection_records/acs-summary-file/listings/), beginning with 2016. The [2011–2015 predecessor](collection_records/acs-summary-file/first-2025-12/2015/) and [2020–2024 edition](collection_records/acs-summary-file/first-2025-12/2024/) account for 11 staged originals and 22,963,086,767 bytes under Q-031. Both national predecessor geography groups are intact, including 244 empty members in the tract and block-group archive. The parser initially rejected those empty members; the corrected check retained them. County geography and Alabama sequence checks passed locally. Q-038 blocks Release upload, not staging or parsing. No row 47 derived table is complete. Monitor available staging space before retrieving more national archives.
2. Continue staging LEHD origin-destination files under Q-024. The [staging manifests](collection_records/lehd/first-2025-12/) cover all 600 inventoried 2017 files for 50 workplace jurisdictions (2,844,122,254 compressed bytes). All passed the publisher checksums. These are staged outside Git, not published. The 2018 inventory is also fully staged: 600 originals for 50 workplace jurisdictions (2,888,427,033 bytes). All 600 inventoried 2019 originals for 50 workplace jurisdictions are staged (2,908,984,390 bytes). For 2020, 28 workplace jurisdictions account for 336 staged originals (1,564,456,298 bytes). Across the four years 2,136 of 4,764 files are staged (10,205,989,975 bytes); 2,628 remain. Nebraska is next: 12 files, 18,473,165 inventoried bytes. The collector now checks the staging filesystem before each workplace and reserves 5,000,000,000 free bytes. The next staging command is `python3 collectors/lehd_origin_destination.py first-2025-12 2025-12`.
3. Continue unblocked selected sources. Use GitHub Release assets for rows 18, 29, 47, 50 and 56 under their source-specific rulings. Do not infer historical observations from current registry entries. Verify new batches locally before moving on.

## Technical blockers and history

- **SAMHSA Treatment Episode Data Set (row 20):** The [two episode packages and codebook](access_test/row_20/research_20261204T135333Z-0ab42e79_6a749fc0816c/handoff-inventory.json) do not establish a route to published admissions aggregates. The new 2024 report page and two codebook URLs returned HTTP 403. Seek the published tables and applicable terms; do not substitute counts constructed from the episodes.
- **State drug policy dates (row 25):** The [four RAND OPTIC packages](access_test/row_25/research_20261204T135333Z-0ab42e79_c8c849aaa6d5/handoff-leads.json) match the supplied filenames. All four new RAND documentation requests returned HTTP 403. Applicable notices and original ZIPs are still needed; the PDAPS restriction does not settle RAND use.
- **SAMHSA treatment facility directories (row 30):** Worker setup stopped at `git worktree add` (exit 128); no source request ran. Coordinator matched four [2022–2025 workbook leads](collection_records/drive/row-30-directory-leads.json) to the guide. It describes 2021–2024 survey years. No workbook, publisher notice or service definition was verified. Check the directory notices first. Each linked inventory gives the public links and private staging destinations for the listed files. The handoff is authorized; it does not establish publisher reuse rights. Normal Drive transfer is now authorized.

- **BLS Local Area Unemployment Statistics (row 34):** Nine Drive originals (343,077,319 bytes) are registered. The [county table checks](snapshots/first-2025-12/row_34/data-issues.json) cover 6,154,704 observations from 1990 through October 2026. The 13,844 dash cells are unavailable, not suppressed. The 2025 annual averages exclude October where footnote G appears. The source does not identify a county geography vintage. Seek evidence for the predecessor release date.

- **Drive recovery:** Rows 34 and 35 passed the oversized-file header tests. Worker setup failed twice at `git worktree add` (exit 128, no source requests). The coordinator verified three attachment headers and staged the LAUS series dictionary, county data and 2017 QCEW archive. See the [local checks](collection_records/drive/checks/bls-recovered.json). The county series cover 1990–2026; the 2017 ZIP has 4,427 area CSVs. No original is tracked in Git. The [row 35 source manifest](snapshots/first-2025-12/row_35/manifest.json) now registers all eight visible QCEW archives for 2017–2022 and 2024–2025 (3,253,209,137 bytes on Drive). No 2023 attachment or predecessor was visible. All ZIP CRCs passed. The first [2017 partition](snapshots/first-2025-12/row_35/2017-part-00000-checks.json) reconstructs 260,068 rows from 72 of 4,427 CSV members. The new 47-field layout defines N at the group level but not the dash disclosure code. Keep all three disclosure columns and their numeric cells. Parse remaining members in archive order, subject to disk capacity. The BLS CC0 findings apply. No manual transfer needed. Row 19 remains Deferred: the SAMHSA policy and two methodology URLs returned HTTP 403. Inspect the supplied methods documentation before testing a table. Drive robots is not a blocker.

- **CMS Medicare Part D prescribers (row 18):** The [2017 and 2018 originals](collection_records/part-d-prescribers/first-2025-12/) are staged under Q-030 (1,284,830,258 bytes; 2,367,833 provider-year records). The 2019 original returned HTTP 429. Do not repeat the same request without changed access. Six inventoried years remain unstaged; 2025 and the original pre-2017 release are unverified. Seek a CMS-confirmed bulk link or evidence throttling has cleared. Q-038 blocks Release upload only.
- **CMS Provider of Services file (row 29):** All three Q4 2025 originals are [staged and checked](collection_records/provider-of-services/first-2025-12/) under Q-032 (352,767,462 bytes). They are not published Release assets. The Q3 2025 QIES bulk request returned HTTP 429 again after an idle interval. The collector persisted a cooldown until at least 15:38:26 UTC on December 4. Leave that address idle pending a changed access route or evidence that throttling cleared. The Q1 2025 QIES label conflict, missing early quarters and predecessor publication date remain unresolved. Q-038 blocks upload only.
- **HRSA shortage area designations (row 27):** All [11 GovInfo listing notices](snapshots/first-2025-12/row_27/notice-coverage.json) identify an as-of date, including May 13, 2016. None links a dated workbook directly. The referenced HRSA pages publish the October 15, 2024 listings or current data, not verified historical attachments. Ten inventoried dates still lack primary care and mental health files; 2025 coverage is unverified. Q-016 permits the warehouse listings. Seek an official historical download index, not present-day substitutes.

- **HUD Point-in-Time counts (row 44):** The snapshot holds 3,486 reports for 2017–2025. Of 3,500 distinct addresses suggested by the annual rosters, [14 returned HTTP 404](snapshots/first-2025-12/row_44/local-report-failures.json), including NH-50x and ZZ-999 in 2022. Seek alternate HUD links, not corrected codes. The 2016 predecessor was announced November 17, 2016; the DC PDF and redirected workbook landing page returned HTTP 404. Seek an official working predecessor attachment. HUD publication remains authorized. See the [run report](results/20261204T135333Z-0ab42e79.md) for counts by year. Preserve the 2018 blanks, 2021 survey exclusions, [2022 carryover notes](snapshots/first-2025-12/row_44/regional-counts-2022-issues.json), and GA-504’s printed 2024 count date in the 2025 edition.
- **CDC WONDER (row 9):** Chromium opened the D176 agreement and request form (HTTP 200). Direct form navigation without the agreement session returned HTTP 500. A complete annual 2019 District of Columbia pilot succeeded. The national 2018 annual overdose and alcohol TSV is staged privately: 6,284 county-outcome rows for 3,142 county codes, including 3,404 suppressed counts. It includes 1,169 explicit zero-count cells. Q-039 concerns publication, not collection. One of [171 baseline jobs](collection_records/wonder/job-plan.json) has a validated original. No monthly, suicide, drug-specific or D77 collection jobs have finished. No local Windows run or manual exports needed.
- CDC AtlasPlus: three county HIV POSTs timed out before headers. Q-015 still applies. Use changed endpoint access or a verified bulk route. Do not backfill from state results.
- HUD-USPS: Q-006 authorizes `HUD_API_TOKEN` via the Authorization header. Dated single-ZIP requests worked; national enumeration is unverified. The terms and documentation returned empty HTTP 202 replies. Use the dated route, not the 404 list path.
- See the [archived collection record](docs/history/status-20261204.md) for per-source failures, authorization and next technical steps. Older requests in that record do not supersede the [current rulings](QUESTIONS.md). [Historical run reports](results/archive/2026-12/) retain the checks as run.
- A prior run stopped on the HUD User token incident in `da57bab` while the CDC WONDER access test was unfinished. Luke authorized continuation. A separate unpublished CMS website credential was quarantined; the clean replacement `551086b` was published. [Redaction provenance](access_test/row_16/redactions.json) distinguishes original and sanitized bytes.

<!-- substancenet-supervisor-status:start -->
## Supervisor Status

- **State:** running
- **Run:** 20261209T174402Z-8063765b
- **Updated (UTC):** 2026-12-09T17:48:19.229347+00:00
- **Completed work units:** 1
- **Source progress:** 61/61 investigated; 55 Ready; 5 Deferred; 0 Needs Luke; 0 No route; 1 Out
- **Ordinary work published:** The normal checked publication for unit 1 includes this checkpoint. Earlier publication operations: 1.
- **Run report path:** results/20261209T174402Z-8063765b.md
- **Run API estimate:** $1.755666
- **Project API estimate:** $346.368881

**Reason**

CDC WONDER browser collection now works on the droplet. A 2019 District of Columbia pilot succeeded, followed by the national 2018 annual export for drug-overdose and alcohol-induced deaths: 6,284 rows across 3,142 county codes. One of 171 planned collection jobs is validated; 170 remain. The national original is staged privately, not published. Q-039 asks how to handle publication of its 1,169 explicit zero counts under the CDC agreement. That question does not block collection.

Configured run cap $100.0; cumulative project cap $450.0; remaining estimated allowance $98.244334.

**Next action**

Resume with the 2019–2025 D176 annual drug-overdose and alcohol-induced exports. Then validate the monthly and individual-outcome queries and the D77 route for 2017.

<!-- substancenet-supervisor-status:end -->
