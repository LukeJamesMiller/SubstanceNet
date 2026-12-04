# Row 35 — BLS Quarterly Census of Employment and Wages

**Current result: Ready.** Owner-supplied BLS original `2017_qtrly_by_area.zip`: HTTP 206 attachment headers establish 396,016,900 bytes. The [header receipt](../../../collection_records/drive/headers/1hZVFTlBHGsgB1GOF5YNvy3WbyHGDouR2.json) identifies the request, time, returned name and size. No body was saved for the oversized access test. BLS CC0 applies. Drive is the transfer route, not the publisher. Numerical coverage and predecessor availability remain collection checks.

Collection subsequently staged the complete 2017 archive. All ZIP member CRCs passed. The Autauga County member contains 918 rows per quarter, 827 distinct industry codes and three disclosure markers. The archive has 4,427 CSV members, not all counties. See the [local validation](../../../collection_records/drive/checks/bls-recovered.json).

## Earlier investigations

**Earlier result: Deferred.** The [BLS catalog entry][catalog] identifies QCEW as a quarterly source of county employment and wages by industry. It licenses the data distribution under CC0. Two file header requests received HTTP 403. The QCEW Open Data Access host prohibits automated access. No county observation or release inventory was verified.

| Field | Finding |
| --- | --- |
| Row | 35 in [`protocols/candidate_sources.md`](../../../protocols/candidate_sources.md). |
| Source | BLS Quarterly Census of Employment and Wages. The [catalog][catalog] identifies the publisher as the U.S. Department of Labor Bureau of Labor Statistics and the identifier as `DOL-BLS-135`. |
| Official pages | [BLS program][program], [BLS data resources][data], [Open Data Access documentation][open], [bulk downloads][downloads], [file guide][guide], [Handbook of Methods][handbook], [release calendar][calendar], [current release][latest], [release archive][archive], and the [BLS catalog entry][catalog]. The [request log](requests.json) records which addresses were readable. |
| Routes | Public files: the [catalog][catalog] lists `http://www.bls.gov/cew/data` as a file distribution. Its [HTTPS page][data] and the [bulk listing][downloads] returned HTTP 403. The [2025 quarterly single-file ZIP][zip] is a file lead; its header request did not verify the file. The [BLS bulk time-series directory][en], [format guide][en-format] and [data file][en-file] are another set of leads. The denied replies do not show whether this series contains the requested county-by-industry detail. Open Data Access: [QCEW CSV endpoint family][qcew-api] and [single-area slice lead for Autauga County, Alabama, 2025 Q4][county-slice]. Both are on the [excluded BLS interactive host][data-robots]; no request was sent to either. The separate [BLS Public Data API][general-api] is also excluded by [its robots rules][api-robots]. A county or industry query form, if linked from the [BLS data resources][data], would need separate route verification. The [DOL API documentation lead][dol-api] returned HTTP 403; no QCEW dataset or terms were verified there. No verified manual-only route was found. |
| Barrier | BLS files: none stated for key, consent, sign-in, agreement or payment in the [catalog][catalog]; HTTP 403 is the observed technical barrier. QCEW Open Data Access: no credential or consent requirement verified; the [host robots file][data-robots] blocks automated requests, including HEAD. The [separate BLS API terms lead][api-terms] was denied in row 34 and no agreement was accepted. Credentials or agreements for the [DOL API lead][dol-api] are not verified for QCEW. The federal metadata search API requires a key, but it is not a QCEW data route and the signed-out [catalog search][search] was sufficient. |
| Terms files | The [BLS catalog capture](evidence/catalog-bls.sanitized.body) contains the product license. It is explicitly sanitized for an incidental website credential. The [prior BLS host and policy captures][prior] give the exact address, UTC time and SHA-256 for each reused reply, including the main, download, interactive and API host robots files, the BLS copyright and usage leads, and the separate BLS API terms. The [current provenance table](#request-provenance) gives the corresponding information for this investigation. The prior HTTP 403 bodies are denial pages, not readable terms. |
| Terms result | **Public domain or CC0.** The [BLS catalog entry][catalog] declares `https://creativecommons.org/publicdomain/zero/1.0/` both as its dataset `license` and as the `license` of the BLS file distribution. `accessRights` says `public`. This does not override robots exclusions or settle any separate API agreement. The [California publisher entry][state] is a different product. Its license does not govern the BLS distribution. |
| Automated access | [Interactive host robots][data-robots] and [API host robots][api-robots] say `User-agent: *` and `Disallow: /`. No content requests were made to either host. [Main BLS robots][www-robots] and [BLS download host robots][download-robots] returned HTTP 403 in row 34, so those replies set no robots rule under Q-002. The [copyright lead][copyright] returned HTTP 403 with the notice “Therefore, bot activity that doesn't conform to BLS usage policy is prohibited.” The [usage policy lead][usage] also returned HTTP 403. The [federal catalog robots](https://catalog.data.gov/robots.txt) specifies `Crawl-Delay: 10`; the four catalog page requests observed this interval. |
| Attribution wording | Not stated by the [BLS product catalog][catalog]. The BLS [copyright page][copyright] was not readable. Credit the U.S. Department of Labor, Bureau of Labor Statistics, Quarterly Census of Employment and Wages, with the edition used. This is a proposed citation, not verified required wording. |
| Test fetch | After verifying CC0, the program requested HEAD for the [2025 quarterly ZIP lead][zip] and the [bulk time-series file lead][en-file]. Both returned HTTP 403, `Content-Type: text/html` and an advertised denial length of 1,325 bytes. The [request log](requests.json) preserves both header replies and their UTC times. No data body was requested. The QCEW [slice lead][county-slice] was not fetched because of the [robots rule][data-robots]. |
| Native geography | The [BLS catalog][catalog] says “available at the county, MSA, state and national levels by industry.” The county identifier layout and county boundary vintage are not stated there. The five-character `01001` in the [county-slice lead][county-slice] is a test input, not evidence of the published code format or boundary definitions. |
| Area covered | The [BLS catalog][catalog] says “covering 98 percent of U.S. jobs.” This is a share of jobs, not a share of counties. State coverage, the District of Columbia and territory coverage were not verified separately. The [file guide][guide] and [latest release][latest] were denied. |
| Native time step | Quarterly for the employment and wage release by industry, per the [BLS catalog][catalog]. The frequency and units of individual fields, including any within-quarter monthly employment fields and wage definitions, were not verified in the [file guide][guide]. |
| First and last period | Not stated in the [BLS catalog][catalog]. The catalog's January 1, 2019 modification date is not an observation date. The [current release][latest] and [file index][downloads] returned HTTP 403. A 2025 filename lead is not evidence of an edition's existence or period coverage. |
| Collection period held | Not stated in accessible [BLS catalog metadata][catalog]. The 36 quarterly periods from 2017 Q1 through 2025 Q4 are the requested window, not verified coverage. The [release archive][archive] and [bulk listing][downloads] did not supply release dates, the history of numerical files or the last release published before January 2017. Catalog results from state partners do not establish nationwide BLS coverage. |
| Release schedule | Quarterly publication is stated in the [catalog][catalog]. Exact lag and calendar dates were not verified; the [BLS schedule][calendar] was denied. |
| Revisions | Not stated in the [catalog][catalog]. The [Handbook of Methods][handbook] and [file guide][guide] were denied. Revision windows and provisional or final markers are unverified. |
| History kept | Not stated in the [catalog][catalog]. The [archive][archive] and [bulk listing][downloads] were denied. It is unverified whether first releases remain downloadable alongside revised series. |
| Suppression | Not stated in the accessible [catalog][catalog]. The [file guide][guide] and [Handbook of Methods][handbook] did not yield disclosure rules or markers. Do not treat a blank or other withheld value as zero. |
| Definition breaks | Not stated in the accessible [catalog][catalog]. The [Handbook of Methods][handbook] and [file guide][guide] were denied. Verify industry classification changes and dates, county and county-equivalent changes including Connecticut, and how the publisher handles historical comparability. No break date is inferred. |
| Size | Collection size and largest file size not stated in the [catalog][catalog]. The [ZIP][zip] and [time-series][en-file] header replies describe 1,325-byte HTML denials, not data-file sizes. |
| Rate limits | No numeric QCEW request limit verified in the accessible [catalog][catalog]. The BLS [usage lead][usage] was denied. The [catalog discovery host](https://catalog.data.gov/robots.txt) sets a 10-second crawl delay. |
| Needs from Luke | None established by the [catalog][catalog] and [route checks](requests.json). No environment variable or owner question is needed now. Do not seek a key for the metadata search API or consent to API terms to duplicate the advertised files. |
| Result | Deferred. The [catalog][catalog] establishes the product and license. The [two file checks](requests.json) do not establish a working route or numerical coverage. The [Open Data Access host rules][data-robots] rule out an automated slice test. |

## Technical follow-up

**Reason:** The BLS data index, layout, release material and bulk time-series documentation returned HTTP 403. Both file HEAD requests returned HTTP 403. The documented interactive and API host rules prohibit automation. The alternative BLS beta host failed DNS at its robots address before any content request. The DOL data catalog and API documentation returned HTTP 403. The uncredentialed GSA catalog API returned HTTP 403 with `API_KEY_MISSING`; the public HTML catalog search and the BLS product license page both returned HTTP 200.

**Next action:** Wait for a newly verified first-party file location or a change in access. Check robots and the use policy for the route. Use the BLS download index and release archive to establish quarterly periods, actual release dates and the last release before January 2017. Read the file layout and disclosure rules. Test the smallest permitted county-quarter response, or retain file headers only if the smallest file exceeds 10 MB. Validate its geography, period labels, industry identifiers, units and markers without changing published values. Do not retry the same failed addresses absent a change or call a disallowed endpoint.

## Checks

- The first local validation reached the section 2.5 table check but failed because the validator expected the wrong field count. The next attempt still counted the Markdown header separator. The corrected validator checks the names and presence of all 24 required fields.
- `python3 validate.py` verified 22 unique request records and 19 public bodies. Outcomes: three HTTP 200, 16 HTTP 403, two HTTP 404, and one DNS error. Both restricted hosts received no requests in this task. The four catalog requests honored the 10-second crawl delay. The BLS product license was verified before both file checks. Both header checks failed to establish a working route. No numerical validation or exact coverage check was possible.
- Four catalog HTML captures carried an incidental browser telemetry credential. The probe retained those originals byte for byte in account-only quarantine outside the worktree. The four explicitly labeled sanitized copies replace two occurrences per response. The validator reproduced all eight replacements, checked both digests and sizes independently, checked that all public responses were below 10 MB, and found neither the identified values nor the scanned credential patterns in the public artifacts. No scientific data were redacted.
- This task did not run global candidate-inventory checks. It does not claim the access assessment is complete or the source is Ready.

[catalog]: https://catalog.data.gov/dataset/quarterly-census-employment-and-wage-qcew
[search]: https://catalog.data.gov/?q=Quarterly%20Census%20of%20Employment%20and%20Wages
[state]: https://catalog.data.gov/dataset/quarterly-census-of-employment-and-wages-qcew
[program]: https://www.bls.gov/cew/
[data]: https://www.bls.gov/cew/data
[open]: https://www.bls.gov/cew/additional-resources/open-data/home.htm
[downloads]: https://www.bls.gov/cew/downloadable-data-files.htm
[guide]: https://www.bls.gov/cew/about-data/data-files-guide.htm
[handbook]: https://www.bls.gov/opub/hom/cew/home.htm
[calendar]: https://www.bls.gov/schedule/news_release/qcew.htm
[latest]: https://www.bls.gov/news.release/cewqtr.htm
[archive]: https://www.bls.gov/bls/news-release/cewqtr.htm
[zip]: https://www.bls.gov/cew/data/files/2025/csv/2025_qtrly_singlefile.zip
[en]: https://download.bls.gov/pub/time.series/en/
[en-format]: https://download.bls.gov/pub/time.series/en/en.txt
[en-file]: https://download.bls.gov/pub/time.series/en/en.data.1.AllData
[qcew-api]: https://data.bls.gov/cew/data/api/
[county-slice]: https://data.bls.gov/cew/data/api/2025/4/area/01001.csv
[general-api]: https://api.bls.gov/publicAPI/v2/timeseries/data/
[dol-api]: https://www.dol.gov/agencies/oasam/data/DOL-API
[data-robots]: https://data.bls.gov/robots.txt
[api-robots]: https://api.bls.gov/robots.txt
[www-robots]: https://www.bls.gov/robots.txt
[download-robots]: https://download.bls.gov/robots.txt
[copyright]: https://www.bls.gov/bls/linksite.htm
[usage]: https://www.bls.gov/bls/pss.htm
[api-terms]: https://www.bls.gov/developers/termsOfService.htm
[prior]: ../../row_34/research_20261203T022819Z-35c5d659_f0b6a9e2fcce/record.md#request-provenance

## Request provenance

Timestamps are UTC. A hash is the SHA-256 of the linked public copy. For every sanitized copy, the [request log](requests.json) records original and sanitized bytes and digests separately, along with the redaction counts and method. No header-only or failed connection response body was saved.

| Request | Address | UTC request time | HTTP | Bytes | Public artifact and SHA-256 |
| --- | --- | --- | --- | ---: | --- |
| GET catalog | <https://catalog.data.gov/dataset/quarterly-census-of-employment-and-wages> | 2026-12-03T03:27:45.119888+00:00 | 404 | 110050 | [evidence/catalog.sanitized.body](evidence/catalog.sanitized.body) `07b8f254b3a9f2573e633a8fce751bd950285edfbb2bd4242d53be1c8f258a75` |
| GET program | <https://www.bls.gov/cew/> | 2026-12-03T03:27:45.332012+00:00 | 403 | 1325 | [evidence/program.body](evidence/program.body) `6ea1e07fb38af3ad9f51bed92123a991a6b9e825eae9689d5be16ca1bb9dba85` |
| GET open-data | <https://www.bls.gov/cew/additional-resources/open-data/home.htm> | 2026-12-03T03:27:45.368012+00:00 | 403 | 1325 | [evidence/open-data.body](evidence/open-data.body) `1acc8760c801aab3a312e597877e7f90736127f7821e73924b0ec67b1fbbcfda` |
| GET download-index | <https://www.bls.gov/cew/downloadable-data-files.htm> | 2026-12-03T03:27:45.405780+00:00 | 403 | 1325 | [evidence/download-index.body](evidence/download-index.body) `6d103c93fd095e6d2c6bd7a7054274e9eeb48e393c41853acac1582071f0007e` |
| GET handbook | <https://www.bls.gov/opub/hom/cew/home.htm> | 2026-12-03T03:27:45.441885+00:00 | 403 | 1325 | [evidence/handbook.body](evidence/handbook.body) `c3925ee554626d9abe64f5d7d41bf967fa5750fe993c573acf31d85a38721eff` |
| GET latest | <https://www.bls.gov/news.release/cewqtr.htm> | 2026-12-03T03:27:45.478435+00:00 | 403 | 1325 | [evidence/latest.body](evidence/latest.body) `4c006c4323f51cd3f1d2709a23392b87b3bac1e0ebd6df920b7c900611b455a2` |
| GET en-directory | <https://download.bls.gov/pub/time.series/en/> | 2026-12-03T03:27:45.522596+00:00 | 403 | 1325 | [evidence/en-directory.body](evidence/en-directory.body) `1c59b030e5aee4d5c56ad94f9595534c31e6b8549cd9d6d0cb8cdd69dcbb2e86` |
| GET en-layout | <https://download.bls.gov/pub/time.series/en/en.txt> | 2026-12-03T03:27:45.570837+00:00 | 403 | 1325 | [evidence/en-layout.body](evidence/en-layout.body) `4c9cabc7603f7e6a3dd3de5cf0e2bccea43841ff2672ddd1f3c4203ac31aed07` |
| GET catalog-alternate | <https://catalog.data.gov/dataset/quarterly-census-of-employment-and-wages-qcew> | 2026-12-03T03:27:55.120059+00:00 | 200 | 169938 | [evidence/catalog-alternate.sanitized.body](evidence/catalog-alternate.sanitized.body) `510cdf385e41dafef94b35528be7080e4d31c53a98ef3ea7732aa742e0d9940b` |
| GET catalog-api-robots | <https://api.gsa.gov/robots.txt> | 2026-12-03T03:27:55.338982+00:00 | 404 | 110 | [evidence/catalog-api-robots.body](evidence/catalog-api-robots.body) `2806654d2009efa65f0c950874d2f7dccc5246bcea6623b37d72809d4941751d` |
| GET layout | <https://www.bls.gov/cew/about-data/data-files-guide.htm> | 2026-12-03T03:27:55.759824+00:00 | 403 | 1325 | [evidence/layout.body](evidence/layout.body) `e3deae429b9ee43893fee311361c8232a562096e9d438e7ff9b6c1e632df89ae` |
| GET schedule | <https://www.bls.gov/schedule/news_release/qcew.htm> | 2026-12-03T03:27:55.794143+00:00 | 403 | 1325 | [evidence/schedule.body](evidence/schedule.body) `3e4d5370dbb56d49889a6c762743c60684dbfb3f79df8b230d75e4aa06910b3d` |
| GET catalog-search | <https://api.gsa.gov/technology/datagov/v4/datasets?q=Quarterly%20Census%20of%20Employment%20and%20Wages> | 2026-12-03T03:28:02.893843+00:00 | 403 | 128 | [evidence/catalog-search.body](evidence/catalog-search.body) `fd146cb926df5b7deed14fe976e3d32971df0318884efad027ba4b7a3b0c9e03` |
| GET catalog-web-search | <https://catalog.data.gov/?q=Quarterly%20Census%20of%20Employment%20and%20Wages> | 2026-12-03T03:28:18.003076+00:00 | 200 | 193868 | [evidence/catalog-web-search.sanitized.body](evidence/catalog-web-search.sanitized.body) `7e3abbfa3d45c47ec59a68c2c838a752746e2e69b54695b61f6f5b0c9a721289` |
| GET dol-api-doc | <https://www.dol.gov/agencies/oasam/data/DOL-API> | 2026-12-03T03:28:19.775895+00:00 | 403 | 408 | [evidence/dol-api-doc.body](evidence/dol-api-doc.body) `9cd7458030c4bfd4538ca466364814d71fcb1ec6fef4c7bbc1b10da8eb6009f9` |
| GET dol-data-search | <https://www.dol.gov/agencies/oasam/data/data-catalog> | 2026-12-03T03:28:19.820241+00:00 | 403 | 413 | [evidence/dol-data-search.body](evidence/dol-data-search.body) `4b62693158c4728118a9fa43dd98edff79365288e019efe8284eee6761f45493` |
| GET beta-bls-robots | <https://beta.bls.gov/robots.txt> | 2026-12-03T03:28:19.858233+00:00 | — | — | [Connection error](requests.json); DNS name not known; no content request |
| GET catalog-bls | <https://catalog.data.gov/dataset/quarterly-census-employment-and-wage-qcew> | 2026-12-03T03:28:30.714352+00:00 | 200 | 136640 | [evidence/catalog-bls.sanitized.body](evidence/catalog-bls.sanitized.body) `7d18ff24277257cc8a9fb99d5c9be8850ed001f381c16531c21900c574647d32` |
| GET product-data | <https://www.bls.gov/cew/data> | 2026-12-03T03:28:44.477195+00:00 | 403 | 1325 | [evidence/product-data.body](evidence/product-data.body) `e139ea8e3c9ed4bc1305791f7f5eb55d632b74a737b20c2d2ac58a10d3163a33` |
| GET release-archive | <https://www.bls.gov/bls/news-release/cewqtr.htm> | 2026-12-03T03:28:44.515695+00:00 | 403 | 1325 | [evidence/release-archive.body](evidence/release-archive.body) `4f698873777543a5746b0095c84928a10214f1de78bbaa527f3551afc2e32c47` |
| HEAD national-zip | <https://www.bls.gov/cew/data/files/2025/csv/2025_qtrly_singlefile.zip> | 2026-12-03T03:28:44.550489+00:00 | 403 | 1325 | [Header reply](requests.json); denial length, no body |
| HEAD en-data | <https://download.bls.gov/pub/time.series/en/en.data.1.AllData> | 2026-12-03T03:28:44.593871+00:00 | 403 | 1325 | [Header reply](requests.json); denial length, no body |

### Q-034 recovery pass

Deferred. The 2017 and 2025 quarterly By Area archive HEADs and the CSV-slice documentation GET returned HTTP 403. CC0 applies to the files, but neither archive size nor coverage was verified. Quarterly county-by-industry employment and wages will be absent from the first collection. Wait for a newly documented permitted historical file route or materially changed access. [Request evidence](../research_20261203T210841Z-8a6345a0_b137cf88407f/supplement.md).

## Owner Drive recovery

[Recovery evidence](../research_20261204T135333Z-0ab42e79_c3589372b803/record.md). Eight archive names are visible. Drive robots excludes even a HEAD on the download path. Publisher sizes in the recovery guide do not verify a Drive payload. Validate a privately staged quarterly archive; check for the unlisted 2023 ZIP in a later inventory. Result: Deferred.
