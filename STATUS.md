# SubstanceNet status

## Collection in progress

[Q-034](QUESTIONS.md#q-034-ruled) selected 52 sources. The [first snapshot](snapshots/first-2025-12/manifest.json) has files for 43. Nine selected sources have no snapshot files yet: 9, 18, 26, 28, 29, 46, 47, 50 and 56. File presence is not proof of complete coverage. The phase checks have not passed. No class parameters or defaults have been designated.

- **Collected for the inventoried products:** rows 3, 6, 7, 12, 13, 49, 51–55. The [detailed collection record](docs/history/status-20261204.md#current-phase-and-decision) gives the source-specific periods, checks and caveats. Rows 32, 38 and 58 also have reconstructed tables for all inventoried releases; this does not establish all predecessor dates.
- **Partial:** Other sources with snapshot files still have coverage, product or parsing gaps. Each source directory has its own manifest. The [access inventory](access_test/SUMMARY.md) is not a collection checklist. Rows 15, 19, 20, 25, 30, 34, 35 and 60 remain Deferred outside the first collection. Row 31 is Out. The new owner handoff at `66a696c5` authorizes a further recovery pass for the eight Deferred sources. Their statuses have not yet changed.

- **HUD Continuum of Care boundaries (row 5):** The historical HUD GIS layer yielded 3,118 features in eight vintage groups labeled 2016–2022. All attributes and polygons reconstructed. The two vintages labeled 2022 remain distinct. Three national boundary archives cover 2023–2025. These are native grantee areas, not county assignments. The first publication date of the 2016 predecessor candidate is unverified.

- **CDC opioid dispensing rates (row 14):** The 2017 and 2018 county tables and the 2019–2024 county map are parsed. The map supplies 18,864 county-years, including 356 unavailable rates. The last pre-2017 release remains unverified. No 2025 observations are in the supplied map. See the [county-map checks](snapshots/first-2025-12/row_14/county-map-issues.json).

- **CBP nationwide drug seizures (row 23):** All six listed CSVs and the December 2022 dictionary are in the snapshot. The earliest supplied observation is October 2018. Keep field offices and sectors separate from counties. See the [historical release checks](snapshots/first-2025-12/row_23/historical-issues.json).
- **Eviction Lab (row 45):** Both county products cover 2000–2018. The [proprietary counts](snapshots/first-2025-12/row_45/proprietary-issues.json) reconstruct 59,717 records separately from the estimates. The estimates codebook is in the snapshot; it does not define the proprietary rate denominator.

- **HUD Comprehensive Housing Affordability Strategy (row 43):** All 3,221 county features in the HUD eGIS inventory are [collected and reconstructed](snapshots/first-2025-12/row_43/data-issues.json). The service provides no observation period or county vintage. The HUD User file selector returned an empty HTTP 202; seek a dated official county attachment before assigning any observations to collection years. HUD eGIS publication is authorized.

- **FHWA National Highway System (row 59):** Both authorized editions are [collected and reconstructed](snapshots/first-2025-12/row_59/manifest.json): 491,605 May 2024 segments and 492,005 August 2025 segments. Each derived distribution includes the full original edition metadata. Native attributes and geometry remain separate by edition; no county edges have been constructed.

## Owner actions and next work

[Q-038](QUESTIONS.md#q-038-open) requests `SUBSTANCENET_RELEASE_TOKEN` in the collector environment for GitHub Release publication. No change of storage is requested. The [eight December 4 handoff originals](manual/packages/collection-20261204/registration.json) for rows 14, 23 and 45 are registered and integrated. Six CBP and Eviction Lab download times were not supplied; do not infer them or request duplicate files. Q-035 canceled earlier MIT Election Lab versions. No version comparisons or repeat downloads for verification are due.

First process the [December 4 recovery handoff](SubstanceNet_Deferred_Source_Recovery.zip), including the two row 15 state-map JSONs, and inventory the owner-authorized Drive folder. Keep publisher and Drive provenance separate. Add sources only after the access and use checks. This does not block continued staging for the existing list.

1. Stage the remaining ACS 5-year Summary File editions from the [Census directory inventory](collection_records/acs-summary-file/listings/), beginning with 2016. The [2011–2015 predecessor](collection_records/acs-summary-file/first-2025-12/2015/) and [2020–2024 edition](collection_records/acs-summary-file/first-2025-12/2024/) account for 11 staged originals and 22,963,086,767 bytes under Q-031. Both national predecessor geography groups are intact, including 244 empty members in the tract and block-group archive. The parser initially rejected those empty members; the corrected check retained them. County geography and Alabama sequence checks passed locally. Q-038 blocks Release upload, not staging or parsing. No row 47 derived table is complete. Monitor available staging space before retrieving more national archives.
2. Continue staging LEHD origin-destination files under Q-024. The [staging manifests](collection_records/lehd/first-2025-12/) cover all 600 inventoried 2017 files for 50 workplace jurisdictions (2,844,122,254 compressed bytes). All passed the publisher checksums. These are staged outside Git, not published. Of 4,764 inventoried files, 4,164 remain. The next staging command is `python3 collectors/lehd_origin_destination.py first-2025-12 2025-12`.
3. Continue unblocked selected sources. Use GitHub Release assets for rows 18, 29, 47, 50 and 56 under their source-specific rulings. Do not infer historical observations from current registry entries. Verify new batches locally before moving on.

## Technical blockers and history

- **CMS Medicare Part D prescribers (row 18):** The [2017 and 2018 originals](collection_records/part-d-prescribers/first-2025-12/) are staged under Q-030 (1,284,830,258 bytes; 2,367,833 provider-year records). The 2019 original returned HTTP 429. Do not repeat the same request without changed access. Six inventoried years remain unstaged; 2025 and the original pre-2017 release are unverified. Seek a CMS-confirmed bulk link or evidence throttling has cleared. Q-038 blocks Release upload only.
- **CMS Provider of Services file (row 29):** All three Q4 2025 originals are [staged and checked](collection_records/provider-of-services/first-2025-12/) under Q-032 (352,767,462 bytes). They are not published Release assets. The Q3 2025 QIES bulk request returned HTTP 429 again after an idle interval. The collector persisted a cooldown until at least 15:38:26 UTC on December 4. Leave that address idle pending a changed access route or evidence that throttling cleared. The Q1 2025 QIES label conflict, missing early quarters and predecessor publication date remain unresolved. Q-038 blocks upload only.
- **HRSA shortage area designations (row 27):** All [11 GovInfo listing notices](snapshots/first-2025-12/row_27/notice-coverage.json) identify an as-of date, including May 13, 2016. None links a dated workbook directly. The referenced HRSA pages publish the October 15, 2024 listings or current data, not verified historical attachments. Ten inventoried dates still lack primary care and mental health files; 2025 coverage is unverified. Q-016 permits the warehouse listings. Seek an official historical download index, not present-day substitutes.

- **HUD Point-in-Time counts (row 44):** The snapshot holds 3,486 reports for 2017–2025. Of 3,500 distinct addresses suggested by the annual rosters, [14 returned HTTP 404](snapshots/first-2025-12/row_44/local-report-failures.json), including NH-50x and ZZ-999 in 2022. Seek alternate HUD links, not corrected codes. The 2016 predecessor was announced November 17, 2016; the DC PDF and redirected workbook landing page returned HTTP 404. Seek an official working predecessor attachment. HUD publication remains authorized. See the [run report](results/20261204T135333Z-0ab42e79.md) for counts by year. Preserve the 2018 blanks, 2021 survey exclusions, [2022 carryover notes](snapshots/first-2025-12/row_44/regional-counts-2022-issues.json), and GA-504’s printed 2024 count date in the 2025 edition.
- CDC WONDER: the county forms returned HTTP 403 from the droplet. Q-005 authorizes use and Q-010 verifies three manual tests, not a full county-period export. A working collection route is still needed.
- CDC AtlasPlus: three county HIV POSTs timed out before headers. Q-015 still applies. Use changed endpoint access or a verified bulk route. Do not backfill from state results.
- HUD-USPS: Q-006 authorizes `HUD_API_TOKEN` via the Authorization header. Dated single-ZIP requests worked; national enumeration is unverified. The terms and documentation returned empty HTTP 202 replies. Use the dated route, not the 404 list path.
- See the [archived collection record](docs/history/status-20261204.md) for per-source failures, authorization and next technical steps. Older requests in that record do not supersede the [current rulings](QUESTIONS.md). [Historical run reports](results/archive/2026-12/) retain the checks as run.
- A prior run stopped on the HUD User token incident in `da57bab` while the CDC WONDER access test was unfinished. Luke authorized continuation. A separate unpublished CMS website credential was quarantined; the clean replacement `551086b` was published. [Redaction provenance](access_test/row_16/redactions.json) distinguishes original and sanitized bytes.

<!-- substancenet-supervisor-status:start -->
## Supervisor Status

- **State:** running
- **Run:** 20261204T135333Z-0ab42e79
- **Updated (UTC):** 2026-12-04T16:44:50.093393+00:00
- **Completed work units:** 26
- **Source progress:** 61/61 investigated; 52 Ready; 8 Deferred; 0 Needs Luke; 0 No route; 1 Out
- **Ordinary work published:** The normal checked publication for unit 26 includes this checkpoint. Earlier publication operations: 27.
- **Run report path:** results/20261204T135333Z-0ab42e79.md
- **Run API estimate:** $20.043132
- **Project API estimate:** $328.121872

**Reason**

Staged eight originals for the 2011–2015 ACS five-year predecessor release, totaling 10,495,955,516 bytes. File lengths and hashes passed, and ordered parts reconstructed both national archives. The geography file contained 3,220 distinct county identifiers; all 244 Alabama estimate and margin sequences joined to 67 counties each. The files are staged, not published. Full parsing and archive credential screening remain.

Configured run cap $100.0; cumulative project cap $450.0; remaining estimated allowance $79.956868.

**Next action**

Stage the 2012–2016 ACS five-year release from the verified Census inventory, checking available disk space first. Q-038 blocks Release upload but not staging or parsing.

<!-- substancenet-supervisor-status:end -->
