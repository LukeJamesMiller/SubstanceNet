# Row 34 — BLS Local Area Unemployment Statistics

**Current result: Ready.** Owner-supplied BLS original `la.data.64.County.txt`: HTTP 206 attachment headers establish 338,548,716 bytes. The [header receipt](../../../collection_records/drive/headers/1o65UX6AjG89bvjYF1xAoKAelHF6K8Gif.json) identifies the request, time, returned name and size. No body was saved for the oversized access test. BLS CC0 applies. Drive is the transfer route, not the publisher. Numerical coverage and predecessor availability remain collection checks.

Collection subsequently staged the full county and series attachments. All 6,154,704 data rows have five fields. All 12,900 native series identifiers join to the dictionary. Years span 1990–2026; M13 denotes an annual average, not a month. See the [local validation](../../../collection_records/drive/checks/bls-recovered.json).

## Earlier investigations

**Earlier result: Deferred.** The [BLS catalog entry][catalog] confirms a county component, monthly estimates and CC0 for the LAUS data resources. Both first-party file header tests returned HTTP 403. The interactive and API hosts serve `Disallow: /`. No numerical observation or county data-file size was verified.

| Field | Finding |
| --- | --- |
| Row | 34 in [`protocols/candidate_sources.md`](../../../protocols/candidate_sources.md). |
| Source | BLS Local Area Unemployment Statistics. The [BLS catalog entry][catalog] identifies the publisher as the U.S. Department of Labor Bureau of Labor Statistics. |
| Official pages | [Program][program]; [LAUS data resources][datahome]; [bulk directory][bulk]; [bulk format documentation][readme]; [LAUS FAQ][faq]; [Handbook of Methods][handbook]; [BLS copyright and linking policy][copyright]; [BLS usage policy lead][usage]; [API terms][apiterms]; [API FAQ][apifaq]; and the [BLS-published metadata in the federal catalog][catalog]. The [request log](requests.json) records which pages were actually readable and all discovery requests. |
| Routes | Public files: [LAUS data resources][datahome], [machine-readable bulk directory][bulk] and [bulk readme][readme]. The readme is identified by the [publisher metadata][catalog]. [County bulk file][countybulk] and [current county report][current] are leads; the two header replies did not confirm availability. Public Data API: [unregistered v1 endpoint][apiv1] and [v2 endpoint][apiv2] are leads; no request was made. Interactive: [LAUS data resources][datahome] identifies the program entry, but the exact LAUS interactive query form and supported exports are not verified. [BLS interactive host robots][datarobots] disallows automated access. No verified manual-only route or separate official mirror was found in the [publisher metadata][catalog]. |
| Barrier | Public file leads: none established for credentials, consent or fees; technical HTTP 403 denials on [current][current] and [bulk][countybulk] header requests. API: no new agreement accepted. Registered API key and consent are unverified leads for v2, not a request for owner action. [API robots][apirobots] disallows automation regardless of credentials. Interactive: authentication and other formal barriers not stated in accessible material; [interactive host robots][datarobots] disallows automated access. |
| Terms files | The [provenance table](#request-provenance) gives the URL, UTC retrieval time, SHA-256 and capture path. The product license is in the [explicitly sanitized publisher catalog response](evidence/federal-catalog-product.sanitized.body). Direct [BLS copyright][copyright], [usage policy][usage] and [API terms][apiterms] requests failed. Their saved bodies are denials, not copies of unread terms. The separate [DOL copyright](https://www.dol.gov/general/aboutdol/copyright) and [disclaimer](https://www.dol.gov/general/aboutdol/disclaim) leads also returned 403. |
| Terms result | Public domain or CC0 for the LAUS data resources, based on the [product catalog][catalog]. Its dataset `license` and the `license` on the distribution titled “LAUS data home page” both say “https://creativecommons.org/publicdomain/zero/1.0/”. Access Rights says “public”. This is a redistribution finding for the LAUS data resources, not approval of a separate API agreement or a way around access controls. No product-specific exception was verified. |
| Automated access | [API robots][apirobots] and [interactive host robots][datarobots] both say `User-agent: *` and `Disallow: /`. No API or query-form requests were made. [Main site robots][wwwrobots] and [bulk host robots][bulkrobots] returned 403, which supplies no robots rule under Q-002. The BLS [copyright-page denial](evidence/copyright.body) says “Therefore, bot activity that doesn't conform to BLS usage policy is prohibited.” It does not state the usage-policy limits. No alternate user agent, sign-in, proxy or workaround was used. The [catalog robots file](https://catalog.data.gov/robots.txt) says `Crawl-Delay: 10`; the two catalog requests were sequential and more than 10 seconds apart. |
| Attribution wording | Not stated by the [product catalog][catalog]. The [BLS copyright page][copyright] was unreadable. Credit the U.S. Department of Labor, Bureau of Labor Statistics, Local Area Unemployment Statistics program and the edition used; that is a proposed source citation, not verified verbatim required wording. |
| Test fetch | Following the catalog CC0 finding, two authorized-for-reuse file-route HEAD checks were attempted. Both returned HTTP 403, `Content-Type: text/html`, and a 1,325-byte advertised denial response. Neither supplied a data-file size, timestamp or format. No numerical data body was requested or saved. See the [exact header replies](requests.json) and [provenance table](#request-provenance). |
| Native geography | Counties are one of several LAUS levels in the [catalog][catalog]. County-level identifier syntax, county boundary vintage, whether county-equivalent codes are mixed across vintages, and Connecticut's adoption date for planning regions are not stated in the accessible metadata. Check those in the [bulk format documentation][readme] and [Handbook of Methods][handbook] before using series IDs as county codes. |
| Area covered | Not stated at the county level in the [catalog][catalog]. Its approximately 7,000 areas count includes states, Census divisions, metropolitan areas and cities; it is not a county count. The 50 states, District of Columbia, Puerto Rico and other territories were not separately verified in a [county file][countybulk] or [report][current]. |
| Native time step | The [catalog][catalog] documents monthly and annual estimates of employment, unemployment and labor force. This row requests the monthly county unemployment rate and labor force. Their exact measure codes, units and seasonal-adjustment labels were not verified because the [bulk documentation][readme] and [county report][current] were denied. Annual means do not establish monthly coverage. |
| First and last period | Not stated in accessible [publisher metadata][catalog]. Its `issued` date of December 20, 2019 and `modified` date of January 1, 2019 are catalog fields, not first or last observation dates. |
| Collection period held | January 2017 through December 2025 is the requested 108-month window, not observed coverage. Month-by-month coverage, release dates within that window and the last release published before January 2017 were not verified from the [LAUS index][program] or [bulk directory][bulk]. |
| Release schedule | Monthly and annual estimate periods documented by the [catalog][catalog]. Release dates and lag from month end are not stated in that metadata. Check the [Metropolitan Area Employment and Unemployment release calendar lead](https://www.bls.gov/schedule/news_release/metro.htm) and county release notes when accessible. |
| Revisions | Not stated in the accessible [catalog][catalog]. The [LAUS FAQ][faq] and [Handbook of Methods][handbook] were denied. Verify first-release versus revised status, markers, annual processing and revision windows before interpreting historical observations. |
| History kept | Not stated in the [catalog][catalog]. The failed [bulk directory][bulk] request did not establish whether prior vintages remain accessible alongside revised historical values. |
| Suppression | Not stated in the [catalog][catalog]. The [bulk readme][readme] and [county report][current] did not yield the source's placeholders, footnote flags or suppression rules. A blank, an omitted series or an annual-average period must not be treated as a numerical zero. |
| Definition breaks | Not stated for 2017–2025 in the accessible [publisher metadata][catalog]. The [Handbook of Methods][handbook] was denied. Verify the timing and historical treatment of any county-boundary changes, estimate-method changes, input disruptions and annual re-estimation; do not infer them from the Census geography alone. |
| Size | Full collection size and largest file size not stated in the [catalog][catalog] and not established by either HEAD reply. The 1,325-byte denial size is not a county-file size. |
| Rate limits | Numeric BLS file and API request limits not verified; the [API FAQ][apifaq] and [BLS usage policy lead][usage] returned 403. The discovery [catalog's robots](https://catalog.data.gov/robots.txt) supplies a 10-second crawl delay. |
| Needs from Luke | None established by the [catalog][catalog]. No distinct API-only county data were identified. No registration, consent, sign-in, key, fee or manual copy is requested on this evidence. |
| Result | Deferred ([request evidence](#request-provenance)). The official program and file documentation were denied, the first-party file header checks did not establish a working route, and automation is disallowed on the API and interactive hosts. |

## Technical follow-up

**Reason:** Both file header checks were denied. The program, bulk documentation and separate BLS policies did not return readable content. The federal catalog is metadata, not a county data mirror.

**Next action:** Wait for changed first-party file access or a newly verified official publication link. Recheck its robots and usage policy. Read the linked bulk documentation and county code list. Test the smallest current county report if it is within 10 MB, or retain data-file headers only if the smallest file is larger. Use the resulting file and release inventory to verify dates, revisions, territory coverage, identifiers and method changes. Do not retry the same failed addresses without a changed condition. Do not call a disallowed API or accept separate API terms merely to duplicate a file route.

## Checks

- The first shell attempt used `python`, which was absent. No HTTP request ran on that attempt. The bounded probe ran with `python3`.
- `python3 screen.py validate` verified 24 unique request records, both data HEAD header replies, 22 public bodies, the SHA-256 and size of each preserved body, CC0 and county wording in the BLS catalog, and the API and interactive robots directives. All public bodies are below 10 MB. The status counts are 4 HTTP 200, 1 HTTP 202, 17 HTTP 403 and 2 HTTP 404.
- The federal catalog HTML contained a browser telemetry credential in two locations. The original was retained byte for byte in an account-only quarantine outside the worktree. The sanitized copy replaces only the detected credential value in each location. The [request log](requests.json) records original and sanitized SHA-256 and sizes separately. The validation reproduced the two replacements from the quarantined original and found neither the value nor the scanned credential patterns in the public artifacts. No scientific data were redacted.
- Both data header checks failed. No numerical content was validated. No assertion is made that all specification checks passed or that this access assessment establishes coverage.

[catalog]: https://catalog.data.gov/dataset/local-area-unemployment-statistics
[program]: https://www.bls.gov/lau/
[datahome]: https://www.bls.gov/lau/data.htm
[bulk]: https://download.bls.gov/pub/time.series/la/
[readme]: https://download.bls.gov/pub/time.series/la/la.txt
[countybulk]: https://download.bls.gov/pub/time.series/la/la.data.64.County
[current]: https://www.bls.gov/web/metro/laucntycur14.txt
[faq]: https://www.bls.gov/lau/laufaq.htm
[handbook]: https://www.bls.gov/opub/hom/lau/home.htm
[copyright]: https://www.bls.gov/bls/linksite.htm
[usage]: https://www.bls.gov/bls/pss.htm
[apiterms]: https://www.bls.gov/developers/termsOfService.htm
[apifaq]: https://www.bls.gov/developers/api_faqs.htm
[apiv1]: https://api.bls.gov/publicAPI/v1/timeseries/data/
[apiv2]: https://api.bls.gov/publicAPI/v2/timeseries/data/
[apirobots]: https://api.bls.gov/robots.txt
[datarobots]: https://data.bls.gov/robots.txt
[wwwrobots]: https://www.bls.gov/robots.txt
[bulkrobots]: https://download.bls.gov/robots.txt

## Request provenance

Timestamps are UTC. GET hashes below are for the public path shown. The catalog hash below is the sanitized copy's hash. The [request log](requests.json) preserves its original digest and length separately. HEAD sizes are advertised denial lengths. No HEAD body was saved.

| Request | Address | UTC request time | HTTP | Bytes | Public artifact and SHA-256 |
| --- | --- | --- | ---: | ---: | --- |
| GET www-robots | <https://www.bls.gov/robots.txt> | 2026-12-03T03:18:42.893283+00:00 | 403 | 1325 | [evidence/www-robots.body](evidence/www-robots.body) `3ce85d400f07b32f49d3a06b30572df99eb3ecd427f3cabe58aae2477baab0a1` |
| GET download-robots | <https://download.bls.gov/robots.txt> | 2026-12-03T03:18:42.939503+00:00 | 403 | 1325 | [evidence/download-robots.body](evidence/download-robots.body) `c6bbf7a1e26862a85c8dbf376806699412c4021692731480dc38ec6b93ed5eaa` |
| GET api-robots | <https://api.bls.gov/robots.txt> | 2026-12-03T03:18:42.986377+00:00 | 200 | 26 | [evidence/api-robots.body](evidence/api-robots.body) `331ea9090db0c9f6f597bd9840fd5b171830f6e0b3ba1cb24dfa91f0c95aedc1` |
| GET data-robots | <https://data.bls.gov/robots.txt> | 2026-12-03T03:18:43.112563+00:00 | 200 | 26 | [evidence/data-robots.body](evidence/data-robots.body) `331ea9090db0c9f6f597bd9840fd5b171830f6e0b3ba1cb24dfa91f0c95aedc1` |
| GET copyright | <https://www.bls.gov/bls/linksite.htm> | 2026-12-03T03:18:46.956216+00:00 | 403 | 1325 | [evidence/copyright.body](evidence/copyright.body) `10047cd16d814d2a853425a83f9ce551d83237162acc970f444e8ad978842628` |
| GET program | <https://www.bls.gov/lau/> | 2026-12-03T03:18:46.992074+00:00 | 403 | 1325 | [evidence/program.body](evidence/program.body) `0bb98f7d4203c38e7145f21325d04b3695e1a72f994d208f43f3fb91ae3169f8` |
| GET api-terms | <https://www.bls.gov/developers/termsOfService.htm> | 2026-12-03T03:18:47.026700+00:00 | 403 | 1325 | [evidence/api-terms.body](evidence/api-terms.body) `ffd2f97746ef63f7a67e572f72afd4f1223a8565079b3ef97e62f13e19c4c8de` |
| GET api-faq | <https://www.bls.gov/developers/api_faqs.htm> | 2026-12-03T03:18:47.064379+00:00 | 403 | 1325 | [evidence/api-faq.body](evidence/api-faq.body) `63a401bb73bf81783fc64bd234ff6ee0d763d8182fca082bffa55abdbc3b8238` |
| GET bulk-index | <https://download.bls.gov/pub/time.series/la/> | 2026-12-03T03:18:47.098474+00:00 | 403 | 1325 | [evidence/bulk-index.body](evidence/bulk-index.body) `a96f2144973dbb00934f982f5677dc231311c6558a15319224eb9af593453d37` |
| GET bulk-readme | <https://download.bls.gov/pub/time.series/la/la.txt> | 2026-12-03T03:18:47.137292+00:00 | 403 | 1325 | [evidence/bulk-readme.body](evidence/bulk-readme.body) `28b5ba510b87a924aa8a94c92261c54efbc6db544aa8534127fc7eaa321e7191` |
| GET faq | <https://www.bls.gov/lau/laufaq.htm> | 2026-12-03T03:18:47.171832+00:00 | 403 | 1325 | [evidence/faq.body](evidence/faq.body) `6b4a74a4b6f9bc44903dbdc60fce0ffd4472a86e063d65b2d492dbec7434208a` |
| GET methodology | <https://www.bls.gov/opub/hom/lau/home.htm> | 2026-12-03T03:18:47.205927+00:00 | 403 | 1325 | [evidence/methodology.body](evidence/methodology.body) `b88cbd4150cdd999b021c4127efc89529faa6af3807774d0a7aaf4c25705590e` |
| GET dol-robots | <https://www.dol.gov/robots.txt> | 2026-12-03T03:18:56.460954+00:00 | 403 | 379 | [evidence/dol-robots.body](evidence/dol-robots.body) `1f8507b7f0935b4d098451495e9b84d28c5c34090f62265efbe6e3eaefdc5f96` |
| GET catalog-robots | <https://catalog.data.gov/robots.txt> | 2026-12-03T03:18:56.503228+00:00 | 200 | 157 | [evidence/catalog-robots.body](evidence/catalog-robots.body) `8c5ed3bd234a802efe10349b17749c514dd58315d5b7c1a8197cd589af93517d` |
| GET dol-copyright | <https://www.dol.gov/general/aboutdol/copyright> | 2026-12-03T03:19:00.615187+00:00 | 403 | 399 | [evidence/dol-copyright.body](evidence/dol-copyright.body) `1cb5a9b8d821b4b914389bbc5fd28aa01cc841e27395f5b9f8e95584e99da1e2` |
| GET dol-disclaim | <https://www.dol.gov/general/aboutdol/disclaim> | 2026-12-03T03:19:00.653837+00:00 | 403 | 398 | [evidence/dol-disclaim.body](evidence/dol-disclaim.body) `8a0759bc9ac7bfc124b98a5e2bbddbb613a5cff531893b6b868fa62bff9bc137` |
| GET dol-catalog | <https://www.dol.gov/data.json> | 2026-12-03T03:19:00.694938+00:00 | 403 | 378 | [evidence/dol-catalog.body](evidence/dol-catalog.body) `756f75f0f60b4ea190d12e5030684eea4f2cef2786de10edcbd8730b8bb2a128` |
| GET federal-catalog | <https://catalog.data.gov/api/3/action/package_search?q=%22Local%20Area%20Unemployment%20Statistics%22&rows=20> | 2026-12-03T03:19:00.742161+00:00 | 404 | 36 | [evidence/federal-catalog.body](evidence/federal-catalog.body) `8645212e2a6dda613ea2084ea24cf62a4e6aac2c3a34c74d1e219337d3a1f609` |
| GET federal-catalog-product | <https://catalog.data.gov/dataset/local-area-unemployment-statistics> | 2026-12-03T03:19:17.435909+00:00 | 200 | 137304 | [evidence/federal-catalog-product.sanitized.body](evidence/federal-catalog-product.sanitized.body) `8fea8fe040fccdd9710b791640b3301057a392d6175fc9a8b623f3035e8f26a9` |
| GET search-robots | <https://search.usa.gov/robots.txt> | 2026-12-03T03:19:17.641772+00:00 | 404 | 708 | [evidence/search-robots.body](evidence/search-robots.body) `0a8a078711a2335ab0d60ff66019d0308de2661e19daa598e5f8ab6c121976c7` |
| GET usage-policy | <https://www.bls.gov/bls/pss.htm> | 2026-12-03T03:19:17.722798+00:00 | 403 | 1325 | [evidence/usage-policy.body](evidence/usage-policy.body) `c844f90c174906c2571b8bc33531f6d42634c3be0cb54b940ed73a9b6f7fe91b` |
| GET bls-federal-search | <https://search.usa.gov/search?affiliate=bls&query=Local+Area+Unemployment+Statistics+county> | 2026-12-03T03:19:20.231089+00:00 | 202 | 0 | [evidence/bls-federal-search.body](evidence/bls-federal-search.body) `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| HEAD county-current-head | <https://www.bls.gov/web/metro/laucntycur14.txt> | 2026-12-03T03:19:38.913846+00:00 | 403 | 1325 | [Header reply](requests.json); no body |
| HEAD county-bulk-head | <https://download.bls.gov/pub/time.series/la/la.data.64.County> | 2026-12-03T03:19:38.954099+00:00 | 403 | 1325 | [Header reply](requests.json); no body |

## Q-034 recovery pass

The Delaware bulk HEAD and two BLS documentation GETs returned HTTP 403. CC0 still applies; the error size is not the data-file size. Wait for a newly documented permitted bulk file or changed access. No county-month unemployment or labor-force data enter collection. See the [recovery evidence](../research_20261203T210841Z-8a6345a0_863e0a0b11a2/supplement.md).

## Owner Drive recovery

[Recovery evidence](../research_20261204T135333Z-0ab42e79_08a83762ceb4/record.md). Drive returned HTML for the county and series file viewers. The attachment host disallows automated retrieval. No county-month observations verified. Validate the owner-staged county file and matching series and area dictionaries outside Git. Result: Deferred.


**Owner-folder transfer update (2026-12-04).** The seven [Drive transfer receipts](../../../collection_records/drive/transfers/) record HTTP 200 attachments for area, area type, measure, period, footnote, seasonal and state-region codes (442,061 bytes). These owner copies retain BLS provenance. All hashes and tabular widths checked. No county observation was tested. The former robots blocker does not apply under revision `424286ed`. Next test the series and county attachment; retain the access-test size limit.
