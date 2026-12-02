# NCHS Urban-Rural Classification Scheme for Counties

**Needs Luke.** The [publisher's catalog][cdc-query] confirms a six-level 2013 classification and its use in overdose reporting. It does not supply the county assignment files. The [CDC website robots request][web-robots] returned HTTP 403. No classification data or data file headers were fetched. [Q-004](../../QUESTIONS.md#q-004-open) asks for a browser check of the public documentation, not a file download.

| Field | Finding |
|---|---|
| Row | [7 in the candidate list](../../protocols/candidate_sources.md#geography). |
| Source | [NCHS Urban-Rural Classification Scheme for Counties](../../protocols/candidate_sources.md#geography), from the National Center for Health Statistics. The [CDC catalog][cdc-query] distinguishes the county classification from mortality statistics reported by class. |
| Official pages | The [CDC catalog][cdc-query] cites the [earlier classification page][old] and the [2013 methodology report][report13]. The [classification page to check][product], [CDC policies][policies] and [agency materials guidance][materials] are on the host whose [robots request][web-robots] failed. Their contents were not inspected. The [route search](#route-search) identifies the accessible documentation. |
| Routes | **County assignment file:** the [National Center for Health Statistics classification page][product] is a bulk-file lead. The individual file addresses and formats are unverified. **API:** the [CDC catalog API][cdc-query] serves metadata, not this county lookup. No supplying API, alternate file, or public query form was verified in the [route search](#route-search). |
| Barrier | A browser check of the public access instructions is needed. The [CDC website][web-robots], [CDC Stacks][stacks-robots] and [CDC WONDER][wonder-robots] each returned an access-denied page for their robots file. No other path on those hosts was requested. The [CDC file server][files-robots] discourages crawling. Whether a manual **data** download is necessary is unverified. No sign-in, payment or key was tested. |
| Terms files | The [evidence table](#robots-replies) gives each saved robots reply, including the error replies, with its address, time and hash. The [CDC terms][policies], [reuse guidance][materials] and any file-specific license could not be read or saved under the [website robots ruling](../../QUESTIONS.md#q-001-ruled). The attempted [data portal terms path](requests/catalog-terms.json) returned HTTP 404. No agreement was accepted. |
| Terms result | **Unresolved.** No license sentence for the county assignment files was available on the reviewed [catalog records][cdc-query]. The [publisher policy][materials] was inaccessible. This is not a finding that the applicable terms are silent. No terms-table pass or exclusion is established. |
| Automated access | The [file server][files-robots] says “# Discourage any crawling or indexing” and “Disallow: /”. It has no `User-agent:` line. The probe did not traverse that server. The [CDC][data-robots] and [HHS][hhs-robots] data catalogs specify “Crawl-delay: 1”. Only documentation was inspected there. The [robots replies](#robots-replies) do not establish permission for automated file access on the CDC website. |
| Attribution wording | Not verified. A file-specific citation or required notice is not stated in the [catalog search][cdc-query]. The [CDC materials page][materials] and [2013 methodology report][report13] were not fetched. |
| Test fetch | None. The [robots replies](#robots-replies) and [route search](#route-search) did not yield a file route with passing terms. The catalog GETs were metadata discovery, not requests to a county data endpoint. |
| Native geography | County, according to the [CDC catalog's description of the 2013 scheme][cdc-query]. Its six named classes are listed [below](#what-the-catalog-establishes). County code fields, code widths, class code values and the county boundary vintage for each edition are not stated in that description. No identifiers were reconstructed. |
| Area covered | The [CDC catalog][cdc-query] describes U.S. health statistics using the scheme. It does not enumerate state, District of Columbia or territorial coverage of the assignment files. File coverage is unverified; it cannot be inferred from coverage of an outcome table. |
| Native time step | A classification edition, not a monthly observation. The [CDC catalog][cdc-query] explicitly names the 2013 scheme for a separate monthly overdose series. The [candidate list](../../protocols/candidate_sources.md#geography) also names 2023. The effective and publication dates are not established by those year labels. |
| First and last period | A 2013 edition is documented in the [CDC catalog][cdc-query]. First and last published scheme years are not stated there. The [publisher's release inventory][product] remains unverified. |
| Collection period held | Unverified for January 2017–December 2025. The [candidate list](../../protocols/candidate_sources.md#geography) identifies 2023 as the in-period edition and 2013 as a preceding edition to check. Neither the complete in-period release list nor the last release **dated** before January 2017 could be confirmed from the [catalog searches](#route-search). No class was assigned to an intervening year. |
| Release schedule | Frequency and publication lag: not stated in the [CDC catalog descriptions][cdc-query]. A monthly outcome series does not imply monthly publication of the scheme. |
| Revisions | A correction policy, superseded county assignments and provisional or final file labels are not stated in the [reviewed descriptions][cdc-query]. “Provisional” in the overdose title describes the deaths, not the classification file. |
| History kept | The [CDC catalog][cdc-query] still cites the [2013 report][report13]. A citation does not establish that the old file remains downloadable. Edition retention at the [publisher][product] is unverified. |
| Suppression | No county classification suppression rule or marker is stated in the [catalog descriptions][cdc-query]. Rules for publishing death counts do not establish rules for the classification itself. |
| Definition breaks | The [2013 description][cdc-query] distinguishes four metropolitan classes and two nonmetropolitan classes. No verified comparison with the proposed 2023 edition was available in the [reviewed sources](#route-search). Changes in thresholds, county boundaries or individual assignments cannot be counted from the outcome metadata. |
| Size | Collection-period bytes and largest single file: not stated in the [catalog descriptions][cdc-query]. No published file size or permitted file HEAD response was found in the [route search](#route-search). Catalog response lengths do not measure the data. |
| Rate limits | The [CDC data catalog][data-robots] and [HHS data catalog][hhs-robots] each set a one-second crawl delay for `User-agent: *`. Requests to each were serial with the delay. A numerical limit for the county files was not established by the [robots checks](#robots-replies). |
| Needs from Luke | [Q-004](../../QUESTIONS.md#q-004-open): a browser check of the public policy, edition and file links. No credential, registration, agreement or data download requested. |
| Result | **Needs Luke.** A scheme is documented, but the [policy and robots checks](#robots-replies) and the [metadata searches](#route-search) did not establish a permitted file test. This is not a decision to exclude the source. |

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

HTTP 404 means no robots rule on that host under [Q-001](../../QUESTIONS.md#q-001-ruled). HTTP 403 is not a 404. The three HTTP 403 bodies are denial notices, not policy text. Each row links to the exact request and the unchanged body.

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
