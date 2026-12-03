# Row 56: LEHD origin-destination files

**Result: Ready for access.** The official Census Bureau bulk directory returned an original 209,170-byte Wyoming 2024 OD archive. The publisher's checksum matched the decompressed CSV. The raw-file route needs no credential or agreement. Full in-scope storage is a separate owner decision. The first six populated state directories checked already account for about 7.89 GB of compressed OD files. [Technical documentation][tech] · [Test receipt](evidence/wy-2024.json) · [Directory inventory](#release-inventory)

| Field | Finding |
|---|---|
| Row | 56 in [candidate sources](../../../protocols/candidate_sources.md#flows-and-edges). |
| Source | LEHD origin-destination files. The Census Bureau names the product [LEHD Origin-Destination Employment Statistics (LODES)][product]. This record covers Origin-Destination (OD) files, not Residence Area Characteristics (RAC) or Workplace Area Characteristics (WAC). |
| Official pages | [Center for Economic Studies public-use catalog][catalog], [Census dataset redirect][landing], [LEHD data product and citation][product], [LODES root][root], [LODES8][v8], [LODES7][v7], [OnTheMap help][help], [OnTheMap application][map], [technical documentation 8.5][tech], [technical documentation 7.3][tech73], and [Census research on statistical quality][quality]. See [release inventory](#release-inventory) for state directories and [terms evidence](#terms-evidence) for policies. |
| Routes | Raw Gzip CSVs in public workplace-state `od/` directories: [LODES8][v8] and [LODES7][v7]. The parent [LODES archive][root] also lists LODES5 and LODES6. The [LEHD single-file selector][product] is a front end to this archive. Its [widget request][widget] returned HTTP 403. [OnTheMap][map] is a separately documented interactive analysis route to LODES, not a verified raw-archive replacement. No public LODES OD API is documented in the [catalog][catalog], [product][product] or [technical documentation][tech]. An API for another Census product would not establish raw OD access. No manual-only route is required. |
| Barrier | None for [raw OD files][v8]. The tested gzip and sidecar needed no key, consent, account, application, payment or manual step. The selector HTTP 403 affected only the [widget request][widget]. No additional barrier is identified by the [OnTheMap help shell][help]; the separate application host and its terms were not tested. |
| Terms files | See [terms evidence](#terms-evidence) for URLs, UTC times, original paths and SHA-256 values. The [LEHD product page][product] identifies LODES as public use and gives a citation format. The [8.5 technical documentation][tech] and [bulk directory][v8] do not state a separate file license or publication restriction. The Census Data API terms were not used or accepted. |
| Terms result | **Pass: ordinary citation.** “The U.S. Census Bureau publishes its data as open data, meaning it is freely available for use and re-use by the public.” [Open Government][open]. “The Quarterly Workforce Indicators (QWI), LEHD Origin-Destination Employment Statistics (LODES), Job-to-Job Flows (J2J), and Post-Secondary Employment Outcomes (PSEO) are available online for public use.” [LEHD public use statement][product]. |
| Automated access | [LEHD robots][lehdrobots]: `User-agent: *` and `Disallow:` with an empty value. [Technical documentation][tech], page 2: “For users who want to automate the download of LODES data files, the root location of the directory structure is lehd.ces.census.gov/data/lodes/LODES8/.” [Census website robots][webrobots] excludes `/search-results.html` for the wildcard group and lists other directives with named user agents. [Download-host robots][filerobots] lists other user agents but no wildcard group. The requests used the required user agent and the probe enforced at least two seconds between requests to the same host. |
| Attribution wording | [LEHD citation][product]: `U.S. Census Bureau, "{File Name}," LEHD Origin-Destination Employment Statistics, {Vintage}, https://lehd.ces.census.gov/data/lodes, accessed on {Date}.` [Citing Census Bureau Data][cite]: “Data users who create their own estimates using data from disseminated tables and other data should cite the Census Bureau as the source of the original data only.” Preserve the product version and separate SubstanceNet calculations from source data. |
| Test fetch | GET [Wyoming 2024 all-jobs auxiliary OD][testfile] at `2026-12-03T04:22:24.979310+00:00`, HTTP 200, original Gzip CSV **209,170 bytes**. [Original response](evidence/wy-2024.response), [receipt](evidence/wy-2024.json), SHA-256 `e5c2e62cc34e97048d8292c710a1300c4e38c1829e71d257c9cc8e837cdba564`. The [publisher's checksum][checksum] `10b1143d199a505476c3a0f23f47064577137ea8f2e58823ad06b7c7067c2dcc` matched the decompressed CSV. The first pair is work block `560019627001000` and home block `080050852001022`, with one job. HEAD [California 2024 main OD][cafile] advertised 98,118,335 bytes, HTTP 200. [Header receipt](evidence/ca-2024.json). No California data body was requested. |
| Native geography | Directed home–work census tabulation block pair. A file's state is the workplace state. The block IDs `w_geocode` and `h_geocode` are 15-character text. [Technical documentation][tech], pages 3–5 and 10, says v8.5 uses 2020 tabulation blocks and 2025 TIGER/Line shapefiles. Its separate geography crosswalk establishes county and other higher-level relationships. [Technical documentation 7.3][tech73], pages 2–3, uses 2010 blocks and 2016 TIGER/Line. Do not assume that a year in the OD filename identifies that year's county boundaries. No county aggregation was performed. |
| Area covered | [Technical documentation][tech], page 4: the current series covers the 50 states and District of Columbia, with availability varying by state-year. For appearances as a workplace state, Alaska has no OD for 2017–2024 and Michigan has no OD for 2022–2024. Those gaps do not rule out a resident appearing in another state's OD. The same documentation excludes Puerto Rico; the [Puerto Rico OD directory][pr] is present but empty. The current documentation does not list U.S. territories among covered workplaces. [Technical documentation 7.3][tech73] separately excluded Puerto Rico and the U.S. Virgin Islands employers. |
| Native time step | Annual data by job-data year in the file name. The [codebook][tech] describes counts of jobs and separates six job types since 2010. It does not label those counts as unique workers. The [Census quality evaluation][quality], conclusion, identifies the beginning-of-quarter employment variable as the primary LODES tabulation variable. `createdate` is an internal processing date, not the observation year or public release date. |
| First and last period | [Technical documentation][tech], pages 3–4, and the [state directories](#release-inventory): 2002–2024 in the current OD series, with state coverage gaps. The document calls that interval “22 years,” but that wording conflicts with the inclusive endpoints and the 23-year Wyoming and California listing span. The 2024 period was released in 2026. No 2025 file was listed in the checked directories. |
| Collection period held | The current archive holds observations for 2017–2024, subject to the Alaska and Michigan gaps, not 2025. The separate [publication inventory](#release-inventory) lists in-window version dates from the publisher and identifies the latest pre-2017 release as OnTheMap 6.5 / LODES format 7.2 on March 3, 2016. The exact original raw files for that release have not been verified. The current 8.5 release is post-window publication; its 2024 observation year does not put the release date in the window. |
| Release schedule | [Technical documentation][tech], pages 12–13: late-year releases have been roughly annual since 2023, but earlier releases are irregular. No fixed calendar date or lag is stated. The most recent linked release was November 5, 2026 for the latest 2024 files, about 22 months after the period's year end. “October (x3)” is the [candidate list's](../../../protocols/candidate_sources.md#flows-and-edges) notebook reference, not a verified publication month. |
| Revisions | “New or corrected data may cause newer vintages of data to be released. Only files that have new or changed data will be included in future vintages.” [Technical documentation][tech], page 3. Provisional or final labels are not stated for the OD files. The directory timestamps do not independently establish the extent of revision. |
| History kept | [LODES root][root] preserves four major-version directories and [LODES7][v7] and [LODES8][v8] list multiple historical version documents. Historical observations remain in the current state directories. Public retention of the original compressed file for each older release is not established. Do not use a current historical-year file as proof of the old as-released bytes. |
| Suppression | [Technical documentation][tech], pages 1 and 4–6: disclosure avoidance review `CBDRB-FY21-249`, project `P-6000266`. The [Census quality evaluation][quality] discusses noise infusion and synthesis for LODES and distinguishes QWI's fitness-for-use flags. The OD codebook states no cell suppression marker. It explicitly allows some present but header-only files when there are no jobs for the state, year, job type and part. That is distinct from missing OD coverage. The sample has published counts of one and zero-valued demographic cells. Do not infer an unlisted pair is a numerical zero. |
| Definition breaks | [Technical documentation 8.5][tech], pages 5 and 12, and [technical documentation 7.3][tech73]: LODES8 switched from 2010 to 2020 blocks in 2023 and back-series files were made available on the newer block geography. Version-specific TIGER/Line geography may change county attribution as well. Federal job types are available starting with 2010. The exact edition-to-edition changes in coverage and county assignments beyond these facts have not been checked. |
| Size | For 2017–2024, **about 7.89 GB already in six measured jurisdictions**, 576 files, all six job types and both parts. All-jobs `JT00` alone accounts for about 2.16 GB in those six jurisdictions. National full complement would imply about **4,764** OD archives across 397 covered state-years, including 794 `JT00` files; total national bytes not measured. The largest OD file observed is [California 2024 main all-jobs][cafile], **98,118,335 bytes**. The nationwide maximum is not established. The separate [national geography crosswalk][us] advertises 137 MiB rounded, has not been requested, and is not an OD file. See [size evidence](#size-evidence). |
| Rate limits | A numerical rate limit or crawl delay for this agent is not stated in [LEHD robots][lehdrobots] or the [technical documentation][tech]. The probe issued serial requests and verified at least two seconds between consecutive same-host requests in this row. No throttling was observed. |
| Needs from Luke | None to access the [raw-file route][v8]. No environment variables or manual steps. The [size evidence](#size-evidence) warrants a separate storage/scope ruling before collection if retained. No construction option has been applied. [Q-024](../../../QUESTIONS.md#q-024-open): Choose storage or scope for the large block-pair files. |
| Result | **Ready for access.** Public automated bulk route passes. [Unmodified original](evidence/wy-2024.response) and [publisher checksum](evidence/wy-2024-checksum.response) verify one file. Original historical vintages and national storage remain follow-up items. |

## Release inventory

The [8.5 technical documentation][tech], pages 12–13, gives the following OnTheMap application dates associated with LODES formats. These are publisher-documented release dates. They are not independent verification that every original raw file remains online. The file names give observation years, and directory times are modification evidence, not exact release dates for individual files.

| Release date | OnTheMap version | LODES format | Scope note |
|---|---|---|---|
| 2016-03-03 | 6.5 | 7.2 | Latest documented release before 2017. Original format 7.2 file vintage/bytes unverified. |
| 2017-04-11 | 6.5.1 | 7.2 | In window. Same format as the prior release. Whether every OD file changed is not stated. |
| 2017-09-20 | 6.6 | 7.3 | In window. The [7.3 documentation][tech73] gives 2002–2015 and identifies past Wyoming gaps. |
| 2019-08-29 | 6.7 | 7.4 | In window. [LODES7 documentation inventory][v7]. |
| 2020-12-08 | 6.8 | 7.5 | In window. [LODES7 documentation inventory][v7]. The posted 7.5 tech PDF is newer than the cited application date. |
| 2023-03-04 | 6.23.1 | 8.0 | In window. New block basis. Some 2017–2020 LODES8 files have March 2023 modification times. |
| 2023-11-15 | 6.23.4 | 8.1 | In window. Example: 2021 Wyoming OD file modification dated November 2023. |
| 2024-11-19 | 6.24.2 | 8.3 | In window. Example: 2022 Wyoming OD file modification dated October 2024. |
| 2025-12-18 | 6.25.3 | 8.4 | In window. Example: 2023 Wyoming OD file modification dated December 2025. |
| 2026-11-05 | 6.26.2 | 8.5 | Post-window release. Latest observed job-data year is 2024, with Wyoming and California files modified October 2026. |

The application release table identifies versions linked to LODES formats. It does not establish that no other build or OD-only correction was published, or the full inventory of original editions for every state. The [LODES7 directory][v7] includes the historical technical PDFs but does not list separate state-data folders by minor version. If selected, verify archived edition addresses and version labels before treating any file as an original release. Keep old and new geographic assignments separate.

Each available 2010-and-later state-year may have six job types (`JT00` all jobs, `JT01` primary jobs, `JT02` all private jobs, `JT03` private primary jobs, `JT04` all federal jobs, `JT05` federal primary jobs). Each type has two complementary parts. `main` includes jobs whose workplace and residence are both in the file's state; `aux` includes jobs whose workplace is in the file's state and residence is outside that state. The parts are not geographic duplicates. The job types overlap and must not be added as if disjoint. [Technical documentation][tech], pages 4–6. The [national folder][us] lists only the geography crosswalk and its checksum, not a national OD archive.

## Size evidence

Sizes use Apache directory display values (`K` and `M` treated as binary units) and therefore are rounded. They exclude checksums, documentation, crosswalks and pre-2017 releases. The six jurisdiction subtotal is not a national projection. These jurisdictions include several of the largest states and are not a representative sample for extrapolation.

| Workplace jurisdiction | Official index and receipt | OD years listed | 2017–2024 archived files | All types | All jobs, both parts |
|---|---|---|---:|---:|---:|
| California | [Index][ca] · [receipt](evidence/lodes8-ca-od.json) | 2002–2024 | 96 | ~2,775,262,515 bytes | ~769,864,499 bytes |
| District of Columbia | [Index][dc] · [receipt](evidence/lodes8-dc-od.json) | 2010–2024 | 96 | ~99,828,736 bytes | ~26,363,494 bytes |
| Florida | [Index][fl] · [receipt](evidence/lodes8-fl-od.json) | 2002–2024 | 96 | ~1,474,717,389 bytes | ~392,983,347 bytes |
| New York | [Index][ny] · [receipt](evidence/lodes8-ny-od.json) | 2002–2024 | 96 | ~1,423,559,270 bytes | ~397,305,446 bytes |
| Texas | [Index][tx] · [receipt](evidence/lodes8-tx-od.json) | 2002–2024 | 96 | ~2,072,713,011 bytes | ~560,673,587 bytes |
| Wyoming | [Index][wy] · [receipt](evidence/lodes8-wy-od.json) | 2002–2024 | 96 | ~39,347,917 bytes | ~11,066,368 bytes |
| Puerto Rico | [Index][pr] · [receipt](evidence/lodes8-pr-od.json) | None | 0 | No OD files listed | No OD files listed |

The nationwide OD footprint exceeds the six-jurisdiction subtotal. The full repository footprint cannot be inferred from any single file. The [California HEAD](evidence/ca-2024.json) is above the access-test limit but below GitHub's 100 MiB individual-file limit. Splitting large individual files, if needed, would preserve bytes and would not address total repository size. A narrower `JT00` filter would omit the five other job-type series but keep workplace-state `main` and `aux` separately. A county-pair aggregate would omit the original block-level pairs and cannot replace original raw data under current standing rules. Public outside hosting could preserve the raw bytes but would require a ruling on the repository requirement. Exclusion would omit all LODES OD observations. No decision was made.

## Terms evidence

The Census Bureau policies and robots files were captured earlier for [row 4](../../row_04/record.md). The public-file policies apply here because the [LEHD product page][product] explicitly identifies the Census Bureau's LODES files as publicly usable and cites no separate restrictive agreement. The two Census-wide robots captures apply only to their respective hosts. The LEHD host has a separate capture. The publisher's documentation confirms the automated bulk route.

| Saved file | Official address | Retrieved (UTC) | SHA-256 |
|---|---|---|---|
| [LEHD robots](evidence/lehd-robots.response) | [LEHD robots][lehdrobots] | 2026-12-03T04:21:02.391580+00:00 | `2257d663a9dee569b2434dd2b764bc208d6015c5cc14f22f3f3ed064f51dd6a4` |
| [LEHD data page](evidence/lehd-data.response) | [LEHD data][product] | 2026-12-03T04:21:17.687125+00:00 | `769c43050758f86440832e1c58992908c514182497ecfa47091567f6ffae83cd` |
| [LEHD 8.5 documentation](evidence/lodes-tech.response) | [Technical documentation][tech] | 2026-12-03T04:21:29.396367+00:00 | `3eb8fdfdc0f44a2fc1cc7ac73bcac912bd6657aa7132a131e1b1a4652cc65822` |
| [Census website robots](../../row_04/evidence/census-robots.txt) | [Website robots][webrobots] | 2026-12-02T22:12:16+00:00 | `3e644e79e72fc4eb5fd91d3d35f26fee38a05c13ffb9f36918606c1ca08f3871` |
| [Census download-host robots](../../row_04/evidence/files-robots.txt) | [File-host robots][filerobots] | 2026-12-02T22:12:16+00:00 | `556079bfdc70dd9a582e93f15d6ce906c00338960ece05ef6126e29ada018627` |
| [Census policies](../../row_04/evidence/policies.html) | [Census Bureau policies][policies] | 2026-12-02T22:12:31+00:00 | `adc7bdb0071b359cebe92198be11b076a8639fc1e63b113fbd1648b0515d1120` |
| [Census Open Government](../../row_04/evidence/open-gov.html) | [Open Government][open] | 2026-12-02T22:12:37+00:00 | `d8684ec0f949327dd39e0484ab9c006a875df6002a886a44fb8b8c1e96d4a2f7` |
| [Census open data](../../row_04/evidence/open-data.html) | [Open data guidance][guidance] | 2026-12-02T22:12:35+00:00 | `6874410fc776c7291eb01a1ee7a2847930c9703d1200978c8ab67fe487d5aaf9` |
| [Census citation](../../row_04/evidence/citation.html) | [Citing Census Bureau Data][cite] | 2026-12-02T22:12:38+00:00 | `799b93deac114ef8cf7388545b0b17cd9f210004ff3674cde173df33c710361c` |

## Checks and follow-up

The [probe](probe.py) made 24 requests: 20 HTTP 200 GETs, one HTTP 200 HEAD, one HTTP 404 GET, one HTTP 301 GET and one HTTP 403 GET. An [initial guessed census.gov product path](evidence/census-product.json) returned HTTP 404. The [public-use catalog](evidence/census-lehd.json) identified the [dataset redirect](evidence/census-landing.json) to the working LEHD product page. The [embedded selector widget](evidence/lodes-tool.json) returned HTTP 403. The LEHD [help response](evidence/lodes-help.json) provides an HTML shell for help tabs; tab contents were not requested. The separate OnTheMap analysis site was identified in the product documentation only. No source restriction or owner access step follows from these errors for the working bulk route. The product page's coverage field has a failed server-side include; the technical PDF and indexes supply the year evidence instead.

The first shell attempt used `python` rather than `python3`; no request ran in that attempt. The first offline check ran the receipt, data and inventory checks then stopped at the field-count assertion because the partial record had no field table yet. The final [offline check](check.py) and [output](checks.txt) cover the completed source record. All 23 saved-body hashes and lengths, one HEAD receipt, six reused agency hashes, same-host intervals, and all 24 nonempty record fields passed. No response exceeds 10 MB. The one original data GET followed applicable terms and robots checks. The downloaded file has 13 columns, 25,321 distinct pairs, 50 distinct home state-code prefixes and 25,945 jobs summed for validation only. It has no blank counts or zero total rows. All work block codes start with `56`; no home block code starts with `56`. The Gzip integrity and publisher checksum passed. The credential-pattern scan found no matches in the saved artifacts, extracted PDFs or decoded OD CSV. No county or yearly aggregation was saved. A separate link check resolved 30 official URL references and 38 local file link uses. Global inventory checks belong to the coordinator.

The technical PDFs were read offline after extraction with [the extractor](extract_pdf.cpp) and the installed Poppler 24.02.0 library. The [8.5 extract](lodes-tech-extract.txt), [7.3 extract](lodes73-tech-extract.txt) and [quality evaluation extract](quality-evaluation-extract.txt) are navigation aids, not original downloads. Each original PDF has a separate receipt.

Before collection, seek original archived minor-version data and exact vintage labels, particularly the 2016 pre-window release. Inventory checked directory listings for the remaining states and calculate full compressed size and largest file before committing to hosting. Retain block IDs as text and check edition-specific county crosswalks and participating-state coverage. Do not retrieve the full corpus before the owner fixes the source list and settles storage scope.

[catalog]: https://www.census.gov/programs-surveys/ces/data/public-use-data.html
[landing]: https://www.census.gov/data/datasets/time-series/econ/lodes-datasets.html
[product]: https://lehd.ces.census.gov/data/#lodes
[root]: https://lehd.ces.census.gov/data/lodes/
[v8]: https://lehd.ces.census.gov/data/lodes/LODES8/
[v7]: https://lehd.ces.census.gov/data/lodes/LODES7/
[tech]: https://lehd.ces.census.gov/doc/help/onthemap/LODESTechDoc.pdf
[tech73]: https://lehd.ces.census.gov/data/lodes/LODES7/LODESTechDoc7.3.pdf
[quality]: https://www2.census.gov/ces/wp/2020/CES-WP-20-30.pdf
[help]: https://lehd.ces.census.gov/applications/help/onthemap.html
[map]: https://onthemap.ces.census.gov/
[widget]: https://lehd.ces.census.gov/php/inc_lodesDownloadTool.php
[testfile]: https://lehd.ces.census.gov/data/lodes/LODES8/wy/od/wy_od_aux_JT00_2024.csv.gz
[checksum]: https://lehd.ces.census.gov/data/lodes/LODES8/wy/od/wy_od_aux_JT00_2024.csv.sha256sum
[cafile]: https://lehd.ces.census.gov/data/lodes/LODES8/ca/od/ca_od_main_JT00_2024.csv.gz
[ca]: https://lehd.ces.census.gov/data/lodes/LODES8/ca/od/
[dc]: https://lehd.ces.census.gov/data/lodes/LODES8/dc/od/
[fl]: https://lehd.ces.census.gov/data/lodes/LODES8/fl/od/
[ny]: https://lehd.ces.census.gov/data/lodes/LODES8/ny/od/
[pr]: https://lehd.ces.census.gov/data/lodes/LODES8/pr/od/
[tx]: https://lehd.ces.census.gov/data/lodes/LODES8/tx/od/
[wy]: https://lehd.ces.census.gov/data/lodes/LODES8/wy/od/
[us]: https://lehd.ces.census.gov/data/lodes/LODES8/us/
[lehdrobots]: https://lehd.ces.census.gov/robots.txt
[policies]: https://www.census.gov/about/policies.html
[open]: https://www.census.gov/about/policies/open-gov.html
[guidance]: https://www.census.gov/topics/research/research-transparency-public-access/open-data.html
[cite]: https://www.census.gov/about/policies/citation.html
[webrobots]: https://www.census.gov/robots.txt
[filerobots]: https://www2.census.gov/robots.txt
