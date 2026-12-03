# NCHS Urban-Rural Classification Scheme for Counties

**Needs Luke.** CDC's [2023 CSV][csv] and [2013 workbook][xlsx] both returned HTTP 200 to HEAD. The [CDC classification page][product] and [CDC materials policy][materials] returned HTTP 403. Reachable files are not evidence of permission to publish them. [Q-008](../../QUESTIONS.md#q-008-open) asks for the two public pages. No county assignments were downloaded or inferred.

| Field | Finding |
|---|---|
| Row | [7 in the candidate list](../../protocols/candidate_sources.md#geography). |
| Source | [NCHS Urban-Rural Classification Scheme for Counties](../../protocols/candidate_sources.md#geography), from the National Center for Health Statistics. The [CDC catalog][cdc-query] distinguishes the county classification from mortality statistics reported by class. |
| Official pages | The [classification page][product] and [materials policy][materials] each returned HTTP 403. The [CDC catalog][cdc-query] cites the [earlier classification page][old] and the [2013 methodology report][report13]. The [route search](#route-search) lists the other documentation checked. |
| Routes | **Bulk files:** CDC answered at the [2023 CSV][csv] and [2013 workbook][xlsx] addresses supplied in [Q-004](../../QUESTIONS.md#q-004-ruled). **API:** the [CDC catalog API][cdc-query] supplies metadata, not this lookup. No other file, supplying API, or query form was verified in the [route search](#route-search). |
| Barrier | Manual retrieval of the public documentation, not of the data. The [two file header requests](#file-and-page-checks-under-q-004) succeeded without credentials. The pages that could establish the applicable terms did not. No key, payment, account or agreement is requested. |
| Terms files | The [new replies](#file-and-page-checks-under-q-004) include two robots replies and the two refused public pages with addresses, times, and hashes. The [earlier robots table](#robots-replies) lists nine other inspections. The [data portal terms path](requests/catalog-terms.json) returned HTTP 404. No applicable license text was obtained or agreement accepted. |
| Terms result | **Unresolved.** The [materials policy][materials] and the [classification page][product] both denied access. Neither the [catalog metadata][cdc-query] nor the [headers](#file-and-page-checks-under-q-004) supply a reuse sentence for the county files. This is not a silent-terms pass. |
| Automated access | The new [CDC website robots reply](requests/q004-web-robots.json) was HTTP 403, which sets no robots rule under [Q-002](../../QUESTIONS.md#q-002-ruled). The [file server][files-robots] says “# Discourage any crawling or indexing” and “Disallow: /”. There is no `User-agent:` group to which the directive applies. Only the two exact file addresses were checked, without crawling or indexing. File-specific terms on automation remain unverified. The [CDC catalog][data-robots] and [HHS catalog][hhs-robots] specify “Crawl-delay: 1”. |
| Attribution wording | Not verified. The [materials policy][materials] and [classification page][product] returned denial pages rather than notices. A citation in the [outcome metadata][cdc-query] does not establish the required wording for the assignment files. |
| Test fetch | No file body requested. Terms have not passed. Both [header replies](#file-and-page-checks-under-q-004) were HTTP 200. The 2023 `.csv` address advertised 160,645 bytes of `application/octet-stream`; the 2013 `.xlsx` address advertised 180,735 bytes of the spreadsheet media type. The catalog GETs were metadata searches, not county data tests. |
| Native geography | County, according to the [CDC catalog's description of the 2013 scheme][cdc-query]. Its six named classes are listed [below](#what-the-catalog-establishes). County code fields, code widths, class code values and the county boundary vintage for each edition are not stated in that description. No identifiers were reconstructed. |
| Area covered | The [CDC catalog][cdc-query] describes U.S. health statistics using the scheme. It does not enumerate state, District of Columbia or territorial coverage of the assignment files. File coverage is unverified; it cannot be inferred from coverage of an outcome table. |
| Native time step | Classification edition. The [CDC catalog][cdc-query] explicitly names the 2013 scheme for a separate monthly overdose series. The [two file addresses](#file-and-page-checks-under-q-004) carry edition years, not effective or publication dates. |
| First and last period | The [files checked](#file-and-page-checks-under-q-004) are labeled 2013 and 2023. The earliest and latest editions ever published are not stated in the [reviewed catalog descriptions][cdc-query]. |
| Collection period held | The [2023 file][csv] is the candidate in-period edition; the [2013 file][xlsx] is the candidate preceding edition. Both answered to HEAD. The [release page][product] could not be read. Complete release inventory, publication dates and which edition was last **published** before January 2017 remain unverified. No assignments to intervening years were made. |
| Release schedule | Frequency and publication lag: not stated in the [CDC catalog descriptions][cdc-query]. A monthly outcome series does not imply monthly publication of the scheme. |
| Revisions | A correction policy, superseded county assignments and provisional or final file labels are not stated in the [reviewed descriptions][cdc-query]. “Provisional” in the overdose title describes the deaths, not the classification file. |
| History kept | The [2013 workbook address][xlsx] still returned HTTP 200 to [HEAD](requests/q004-2013.json). The [catalog][cdc-query] also cites the [2013 report][report13]. That does not establish whether all earlier or superseded files remain accessible. |
| Suppression | No county classification suppression rule or marker is stated in the [catalog descriptions][cdc-query]. Rules for publishing death counts do not establish rules for the classification itself. |
| Definition breaks | The [2013 description][cdc-query] distinguishes four metropolitan and two nonmetropolitan classes. The [2023 file name][csv] identifies another edition, not a comparison of definitions. Differences in boundaries, thresholds or county assignments remain unverified. |
| Size | The [two header replies](#file-and-page-checks-under-q-004) advertise 341,380 bytes combined. The 2013 workbook is the larger file at 180,735 bytes. A total for all releases cannot be stated without the release inventory. |
| Rate limits | The [CDC catalog][data-robots] and [HHS catalog][hhs-robots] each set a one-second crawl delay for `User-agent: *`. The [file server robots reply](evidence/q004-file-robots.txt) states no numerical limit. File-specific limits on the [classification page][product] are unverified. |
| Needs from Luke | [Q-004](../../QUESTIONS.md#q-004-ruled) supplied the two links. [Q-008](../../QUESTIONS.md#q-008-open) requests browser copies of the refused public pages, including file-specific terms, citation and release dates. No credential or data download requested. |
| Result | **Needs Luke.** The [files are reachable](#file-and-page-checks-under-q-004), but the [public terms][materials] could not be read. Do not use classes from an outcome table in their place. |

## File and page checks under Q-004

The [file probe](probe_file_links.py) used the User-Agent in [Q-002](../../QUESTIONS.md#q-002-ruled). For each host it read the robots reply before requesting any other path. It did not follow redirects or send credentials. The two data addresses received only HEAD. A file name does not prove a row count, code width, county vintage, or territorial coverage. The empty-body digest in a HEAD record is not a file hash.

| Address | Request and status | Retrieved (UTC) | Bytes | Evidence | SHA-256 of saved reply |
|---|---|---|---:|---|---|
| <https://www.cdc.gov/robots.txt> | GET 403 | `2026-12-03T00:06:39+00:00` | 379 | [Metadata](requests/q004-web-robots.json); [reply](evidence/q004-web-robots.txt) | `5cad13cb251983a80006cfbf7e90b36282634af4bd7db90aed3e4f426ab1ac0c` |
| <https://ftp.cdc.gov/robots.txt> | GET 200 | `2026-12-03T00:06:39+00:00` | 52 | [Metadata](requests/q004-file-robots.json); [reply](evidence/q004-file-robots.txt) | `809e99b16b50d12d34452e9f91f5a8658153afb712e3f64f1e0eb86397b2b026` |
| <https://www.cdc.gov/other/agencymaterials.html> | GET 403 | `2026-12-03T00:06:45+00:00` | 399 | [Metadata](requests/q004-reuse.json); [reply](evidence/q004-reuse.txt) | `9311e2b4db267b3861a53ac1c1dafd8963a26bc9c0526fe6c380db52e036f6f6` |
| <https://www.cdc.gov/nchs/data-analysis-tools/urban-rural.html> | GET 403 | `2026-12-03T00:06:46+00:00` | 430 | [Metadata](requests/q004-classification.json); [reply](evidence/q004-classification.txt) | `2450e9a50ea7c696b7545a2bcf4eb6a5185dba0e485a684247e46c16908d733d` |
| <https://ftp.cdc.gov/pub/Health_Statistics/NCHS/Datasets/OAE/urbanrural/NCHSUR2023_3156.csv> | HEAD 200 | `2026-12-03T00:06:47+00:00` | 160,645 advertised | [Metadata](requests/q004-2023.json) | No body requested |
| <https://ftp.cdc.gov/pub/Health_Statistics/NCHS/Datasets/OAE/urbanrural/NCHSURCodes2013-Past-Version.xlsx> | HEAD 200 | `2026-12-03T00:06:48+00:00` | 180,735 advertised | [Metadata](requests/q004-2013.json) | No body requested |

To repeat, run `python3 access_test/row_07/probe_file_links.py web-robots DIRECTORY` with a new directory. Use `file-robots` with the same directory. Read the replies before using `reuse`, `classification`, `2023`, or `2013` with that directory. Do not treat a successful HEAD as a passing data test.

## What the catalog establishes

The [CDC metadata search][cdc-query] returned seven records. Two distinguish the classification from the health measures:

- **Provisional COVID-19 Deaths by Week and Urbanicity**, `hkhc-f7hg`, names large central metro, large fringe metro, medium metro and small metro as metropolitan. It names micropolitan and non-core as nonmetropolitan. These are class names, not a verified numeric codebook. The description refers to the 2013 scheme.
- **Provisional Drug Overdose Deaths by Urban/Rural Classification Scheme for 12 month-ending December 2018-December 2020**, `dtm2-meqi`, describes “National provisional drug overdose deaths by month and 2013 NCHS Urban–Rural Classification Scheme for Counties.” It cites the [2013 report][report13]. This confirms the candidate note about overdose reporting. A national death count by class cannot identify which class a county belongs to.

The other five [catalog matches][cdc-query] describe provisional COVID-19 deaths by county (`kn79-hsxy`, `k8wy-p9cg`, `dnhi-s2bf`), provisional county-level overdose deaths (`gb4e-yj24`), and potentially excess deaths from five leading causes (`vdpk-qzpr`). The description for `k8wy-p9cg` links to the [earlier classification page][old]. No health table was queried for county values.

## Route search

| Official metadata or directory request | Finding |
|---|---|
| [CDC catalog: “Classification Scheme for Counties”][cdc-query] ([reply](requests/catalog-scheme.json)) | Seven titles, all outcome products. No standalone county assignment file identified. |
| [CDC catalog: “Urban-Rural Classification Scheme”][broad] and [“2023 NCHS”][recent] ([first reply](requests/catalog-classification.json), [second reply](requests/catalog-2023.json)) | The broader searches returned 66 and 70 records, respectively. No title identified the 2023 county assignment file. These searches do not prove that no 2023 edition exists. |
| [HHS catalog: “Classification Scheme for Counties”][hhs-query] ([reply](requests/hhs-scheme.json)) | Four titles, all outcome products. No distinct scheme file or license identified. |
| [CDC Content Services API documentation][api-doc] and [media title search][media] ([reply](requests/syndication-scheme.json)) | No matching media titles. No syndicated content was requested. |
| [CDC GIS home](requests/gis-home.json) and [GIS services directory](requests/gis-directory.json) | The home page redirected to the Agency for Toxic Substances and Disease Registry's application portfolio. The services directory returned HTTP 404. Neither supplied a classification file link. |
| [National Center for Health Statistics news index](requests/nchs-news-home.json) and [title search](requests/nchs-news.json) | Both returned HTTP 301. The index redirects to the CDC website, which returned no usable robots file. Neither redirect was followed. |

The [probe](probe.py) requests only named policies and documentation. [resources.json](resources.json) gives the addresses. A name in that file is not evidence of a GET; each actual GET has its own metadata file, such as the [GIS directory reply](requests/gis-directory.json). To repeat a search, run `python3 access_test/row_07/probe.py --run-directory /tmp/urban-rural-review catalog-robots` with a new directory. Inspect the reply. Use the same directory and `catalog-scheme` for the metadata search if permitted. A new catalog search does not authorize a file download.

## Robots replies

These replies are from the first inspection. Under the then-current [Q-001](../../QUESTIONS.md#q-001-ruled), three HTTP 403 replies stopped further requests to those hosts. [Q-002](../../QUESTIONS.md#q-002-ruled) replaced that rule. The three bodies are denial notices, not policy text. Each row links to the exact request and the unchanged body.

| Address | HTTP | Retrieved (UTC) | Saved reply | SHA-256 |
|---|---:|---|---|---|
| <https://data.cdc.gov/robots.txt> | 200 | `2026-12-02T22:40:47+00:00` | [catalog-robots.txt](evidence/catalog-robots.txt) | `934839c9662d4a494493659112786f936b7b342af35f3f7036977aa79c41803e` |
| <https://ftp.cdc.gov/robots.txt> | 200 | `2026-12-02T22:40:27+00:00` | [files-robots.txt](evidence/files-robots.txt) | `809e99b16b50d12d34452e9f91f5a8658153afb712e3f64f1e0eb86397b2b026` |
| <https://gis.cdc.gov/robots.txt> | 404 | `2026-12-02T22:41:38+00:00` | [gis-robots.html](evidence/gis-robots.html) | `90b2d35cd5e08370ed20db81197dd9da1a4dbb421f71293fd5733ea49eb7b3e1` |
| <https://healthdata.gov/robots.txt> | 200 | `2026-12-02T22:42:22+00:00` | [hhs-robots.txt](evidence/hhs-robots.txt) | `89abbe87b9ce8754a6cc60266c07569fe2a108aadf0be29af6fbcd90ee31c8e0` |
| <https://blogs.cdc.gov/robots.txt> | 200 | `2026-12-02T22:42:54+00:00` | [nchs-news-robots.txt](evidence/nchs-news-robots.txt) | `da7b3ff7776c941495e229ed565e112aca6d82423a4f8da99abbef5621f2efc1` |
| <https://stacks.cdc.gov/robots.txt> | 403 | `2026-12-02T22:40:48+00:00` | [stacks-robots.html](evidence/stacks-robots.html) | `6c650d7d97644392a737f75a75a800a0e08e500d55923ab2118e19eb47f7b0b7` |
| <https://tools.cdc.gov/robots.txt> | 200 | `2026-12-02T22:42:54+00:00` | [syndication-robots.txt](evidence/syndication-robots.txt) | `b6bf785b2227da54d5d2df43c1888ef367009c949d7c07970758a28512a9c8e2` |
| <https://www.cdc.gov/robots.txt> | 403 | `2026-12-02T22:40:27+00:00` | [web-robots.html](evidence/web-robots.html) | `aff4860b7e43d7c8cdf81e4029f1313c14834e383858db8d9ceb7cfed0d78c93` |
| <https://wonder.cdc.gov/robots.txt> | 403 | `2026-12-02T22:40:47+00:00` | [wonder-robots.html](evidence/wonder-robots.html) | `5af29da4167af46bf2325ce60e701394ebeff52124e7b81906948a557f4b006f` |

[cdc-query]: https://data.cdc.gov/api/catalog/v1?search_context=data.cdc.gov&q=%22Classification+Scheme+for+Counties%22&limit=100
[hhs-query]: https://healthdata.gov/api/catalog/v1?search_context=healthdata.gov&q=%22Classification+Scheme+for+Counties%22&limit=100
[media]: https://tools.cdc.gov/api/v2/resources/media?name=Urban-Rural+Classification&max=5
[api-doc]: https://tools.cdc.gov/api/docs/info.aspx
[broad]: https://data.cdc.gov/api/catalog/v1?search_context=data.cdc.gov&q=%22Urban-Rural+Classification+Scheme%22&limit=100
[recent]: https://data.cdc.gov/api/catalog/v1?search_context=data.cdc.gov&q=%222023+NCHS%22&limit=100
[product]: https://www.cdc.gov/nchs/data-analysis-tools/urban-rural.html
[web-robots]: https://www.cdc.gov/robots.txt
[stacks-robots]: https://stacks.cdc.gov/robots.txt
[wonder-robots]: https://wonder.cdc.gov/robots.txt
[files-robots]: https://ftp.cdc.gov/robots.txt
[data-robots]: https://data.cdc.gov/robots.txt
[hhs-robots]: https://healthdata.gov/robots.txt
[policies]: https://www.cdc.gov/other/policies.html
[materials]: https://www.cdc.gov/other/agencymaterials.html
[old]: https://www.cdc.gov/nchs/data_access/urban_rural.htm
[report13]: https://www.cdc.gov/nchs/data/series/sr_02/sr02_166.pdf
[csv]: https://ftp.cdc.gov/pub/Health_Statistics/NCHS/Datasets/OAE/urbanrural/NCHSUR2023_3156.csv
[xlsx]: https://ftp.cdc.gov/pub/Health_Statistics/NCHS/Datasets/OAE/urbanrural/NCHSURCodes2013-Past-Version.xlsx
