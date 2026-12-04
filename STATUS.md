# SubstanceNet status

## Collection in progress

[Q-034](QUESTIONS.md#q-034-ruled) selected 52 sources. The owner recovery instruction at `66a696c5` adds row 15, bringing the list to 53. The [first snapshot](snapshots/first-2025-12/manifest.json) has files for 44. Nine selected sources have no snapshot files yet: 9, 18, 26, 28, 29, 46, 47, 50 and 56. File presence is not proof of complete coverage. The phase checks have not passed. No class parameters or defaults have been designated.

- **Collected for the inventoried products:** rows 3, 6, 7, 12, 13, 49, 51–55. The [detailed collection record](docs/history/status-20261204.md#current-phase-and-decision) gives the source-specific periods, checks and caveats. Rows 32, 38 and 58 also have reconstructed tables for all inventoried releases; this does not establish all predecessor dates.
- **Partial:** Other sources with snapshot files still have coverage, product or parsing gaps. Each source directory has its own manifest. The [access inventory](access_test/SUMMARY.md) is not a collection checklist. Rows 19, 20, 25, 30, 34, 35 and 60 remain Deferred outside the first collection. Row 31 is Out. The new owner handoff at `66a696c5` authorizes a further recovery pass for the eight Deferred sources. Row 15 now meets Ready criteria. The other seven have not yet passed.

- **HUD Continuum of Care boundaries (row 5):** The historical HUD GIS layer yielded 3,118 features in eight vintage groups labeled 2016–2022. All attributes and polygons reconstructed. The two vintages labeled 2022 remain distinct. Three national boundary archives cover 2023–2025. These are native grantee areas, not county assignments. The first publication date of the 2016 predecessor candidate is unverified.

- **CDC opioid dispensing rates (row 14):** The 2017 and 2018 county tables and the 2019–2024 county map are parsed. The map supplies 18,864 county-years, including 356 unavailable rates. The last pre-2017 release remains unverified. No 2025 observations are in the supplied map. See the [county-map checks](snapshots/first-2025-12/row_14/county-map-issues.json).

- **CBP nationwide drug seizures (row 23):** All six listed CSVs and the December 2022 dictionary are in the snapshot. The earliest supplied observation is October 2018. Keep field offices and sectors separate from counties. See the [historical release checks](snapshots/first-2025-12/row_23/historical-issues.json).
- **Eviction Lab (row 45):** Both county products cover 2000–2018. The [proprietary counts](snapshots/first-2025-12/row_45/proprietary-issues.json) reconstruct 59,717 records separately from the estimates. The estimates codebook is in the snapshot; it does not define the proprietary rate denominator.

- **HUD Comprehensive Housing Affordability Strategy (row 43):** All 3,221 county features in the HUD eGIS inventory are [collected and reconstructed](snapshots/first-2025-12/row_43/data-issues.json). The service provides no observation period or county vintage. The HUD User file selector returned an empty HTTP 202; seek a dated official county attachment before assigning any observations to collection years. HUD eGIS publication is authorized.

- **FHWA National Highway System (row 59):** Both authorized editions are [collected and reconstructed](snapshots/first-2025-12/row_59/manifest.json): 491,605 May 2024 segments and 492,005 August 2025 segments. Each derived distribution includes the full original edition metadata. Native attributes and geometry remain separate by edition; no county edges have been constructed.

## Owner actions and next work

[Q-038](QUESTIONS.md#q-038-ruled) authorizes the existing GitHub API credential for Release publication. `SUBSTANCENET_RELEASE_TOKEN` is absent from the collector environment. No authenticated upload was attempted, so no authentication or repository permission failure is established. Supply the existing credential through that variable; no new token or storage ruling is needed. Luke marked Q-038 ruled in `cf0d9c2e`. The authorized Release uploads remain pending. The [eight December 4 handoff originals](manual/packages/collection-20261204/registration.json) for rows 14, 23 and 45 are registered and integrated. Six CBP and Eviction Lab download times were not supplied; do not infer them or request duplicate files. Q-035 canceled earlier MIT Election Lab versions. No version comparisons or repeat downloads for verification are due.

The [Drive listing](collection_records/drive/visible-files.json) contains 50 visible file IDs. Names are leads, not verified payloads. The attachment host disallows automated requests, including HEAD. Do not repeat those requests. Keep Drive originals outside Git. Do not infer upload or publisher retrieval times from modification times.

**CDC buprenorphine and naloxone dispensing rates (row 15):** Both official JSONs were validated from the [owner ZIP](SubstanceNet_Deferred_Source_Recovery.zip), not downloaded from Drive. The [derived tables](snapshots/first-2025-12/row_15/manifest.json) reconstruct all 612 state-year-product records. Neither map supplies 2017, 2018 or 2025. No predecessor is verified. Q-012 applies. No CSV export is due.

1. Stage the remaining ACS 5-year Summary File editions from the [Census directory inventory](collection_records/acs-summary-file/listings/), beginning with 2016. The [2011–2015 predecessor](collection_records/acs-summary-file/first-2025-12/2015/) and [2020–2024 edition](collection_records/acs-summary-file/first-2025-12/2024/) account for 11 staged originals and 22,963,086,767 bytes under Q-031. Both national predecessor geography groups are intact, including 244 empty members in the tract and block-group archive. The parser initially rejected those empty members; the corrected check retained them. County geography and Alabama sequence checks passed locally. Q-038 blocks Release upload, not staging or parsing. No row 47 derived table is complete. Monitor available staging space before retrieving more national archives.
2. Continue staging LEHD origin-destination files under Q-024. The [staging manifests](collection_records/lehd/first-2025-12/) cover all 600 inventoried 2017 files for 50 workplace jurisdictions (2,844,122,254 compressed bytes). All passed the publisher checksums. These are staged outside Git, not published. Five 2018 jurisdictions (Alabama, Arkansas, Arizona, California and Colorado) add 60 checked originals and 518,378,120 bytes. Of 4,764 inventoried files, 4,104 remain unstaged. The next staging command is `python3 collectors/lehd_origin_destination.py first-2025-12 2025-12`.
3. Continue unblocked selected sources. Use GitHub Release assets for rows 18, 29, 47, 50 and 56 under their source-specific rulings. Do not infer historical observations from current registry entries. Verify new batches locally before moving on.

## Technical blockers and history

- **Drive recovery, rows 19, 34 and 35:** The download host returned HTTP 200 for robots.txt with `Disallow: /`. No original was requested from that host. Row 19 has 12 visible leads; the SAMHSA policy and two methodology URLs returned HTTP 403. Inspect applicable notices before a numerical test. Row 34 has ten visible leads and two HTML viewer replies, not county data. Row 35 has eight visible ZIP names; 2023 is not in the inspected listing. BLS CC0 remains applicable. These three sources remain Deferred. For a private local transfer, copy unchanged originals from the public viewer links to `~/.substancenet-drive/<Drive file ID>/<listed filename>` on the droplet. The [NSDUH handoff inventory](access_test/row_19/research_20261204T135333Z-0ab42e79_a76374f8f7ee/handoff-leads.json), [LAUS handoff inventory](access_test/row_34/research_20261204T135333Z-0ab42e79_08a83762ceb4/laus-drive-leads.json) and [QCEW handoff inventory](access_test/row_35/research_20261204T135333Z-0ab42e79_c3589372b803/inventory.json) give exact filenames, IDs and links. Start with the NSDUH methodology and applicable notices, the LAUS county file with its dictionaries, and the 2017 quarterly QCEW ZIP. A permitted alternative delivery method can also supply the bytes; no new publisher download or storage ruling is requested.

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
- **Updated (UTC):** 2026-12-04T16:56:08.323157+00:00
- **Completed work units:** 27
- **Source progress:** 61/61 investigated; 53 Ready; 7 Deferred; 0 Needs Luke; 0 No route; 1 Out
- **Run report path:** results/20261204T135333Z-0ab42e79.md
- **Run API estimate:** $23.916498
- **Project API estimate:** $331.995238

**Latest source investigations (subject to coordinator review)**

Row 19: partial. Row 19 remains Deferred. Matched 12 visible Drive file IDs to SAMHSA attachment leads for the 2016–2018 and 2021–2023 releases. The methodology file view returned HTTP 200, but the Drive download host disallows automated requests in robots.txt. The SAMHSA methodology HTML, PDF, and policy lead each returned HTTP 403. Publisher-specific reuse terms remain unverified. No original was downloaded and no numerical test ran. Next, obtain the methodology and applicable notices through a permitted route or private local handoff before testing a workbook.
Row 34: partial. Row 34 remains Deferred. The verified recovery guide and Drive inventory identify the county file and nine companion dictionaries. The guide reports a publisher header size of 338,548,716 bytes for the county file, above the access-test limit. The two Drive viewer requests returned HTML, not originals. The attachment host disallows automated access, so no attachment was requested. No county observations, series-to-area mappings, or monthly coverage were validated. Continue with a permitted publisher route or unchanged originals staged outside Git.
Row 35: partial. Row 35 remains Deferred. The Drive download host returned HTTP 200 for robots.txt with `Disallow: /`, so no archive HEAD or download was attempted. The owner guide reports successful publisher HEADs for 2017 (396,016,900 bytes) and 2025 (395,331,401 bytes); those sizes do not verify the Drive payloads. The Drive listing contains eight matching archives but no 2023 archive. The next step is to establish a permitted payload route or validate an unchanged archive supplied through local staging.

**Reason**

Source workers returned evidence for coordinator review.

**Next action**

Review and register the imported evidence; continue with untouched sources.

<!-- substancenet-supervisor-status:end -->
