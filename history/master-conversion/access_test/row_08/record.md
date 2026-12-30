# HIDTA county designations

**Ready.** The Office of National Drug Control Policy publishes both regional membership descriptions and dated changes. Its [2021 report to Congress][report21] names five Illinois counties in the Chicago area in 2019. It separately identifies Lake County as an addition in 2020. The [October 2024 notice][notice] names five more designations nationwide. The [September 2025 announcement][press] identifies two that do not appear in the Federal Register title inventory. None of these documents is a county-by-month panel.

| Field | Finding |
|---|---|
| Row | [8 in the candidate list](../../protocols/candidate_sources.md#geography). |
| Source | [HIDTA county designations](../../protocols/candidate_sources.md#geography). The designating authority is the [Office of National Drug Control Policy][resources]. |
| Official pages | The [program resources][resources] and [grants page][grants] describe designations. The [National HIDTA Assistance Center][center] maintains the [current program map][program]. The [Federal Register agency catalog][inventory] indexes the notices. The Government Publishing Office provides [Federal Register files][frhelp] and [deposited congressional reports][cmrhelp]. The [request ledger](requests.json) gives every documentation address used, including the agency records, catalog searches, sitemaps and preservation metadata. |
| Routes | **Direct files:** Government Publishing Office [per-notice HTML and PDF][frhelp]; [Office of National Drug Control Policy report PDFs][resources], including [agency-deposited reports][report24meta]. **Web publication:** the [Office of National Drug Control Policy announcement][press] needs only a GET. **Current web roster and map:** the [program site][program] links the [county list by state][roster]. **APIs:** the public [Federal Register API][inventory] supplies dates, identifiers and file links. The optional [GovInfo API][developers] also exposes the publications. The [other routes](#other-routes) did not supply a separate in-period series. |
| Barrier | None for the [three tested publications](#test-responses) or [Federal Register metadata][inventory]. A key for the alternate [GovInfo API][developers]; no key needed for the files. The [Federal Register website and API-host robots replies](requests.json) are separate barriers from authentication. The [assistance center's terms](#assistance-center-notices) do not establish public redistribution of its site. The petition process on the [program page][resources] is for **obtaining HIDTA designation**, not for reading a notice. No application, payment, sign-in or download by hand on the passing routes. |
| Terms files | [Saved policy and robots files](#policy-and-robots-evidence), including the [White House copyright][copyright] and [privacy policies][privacy] and the [GovInfo public-domain and copyright notice][policy]. The [assistance-center notices](#assistance-center-notices) give the exact wording and identify the raw page that could not be retained safely. No separate license is stated in the [designation notice][notice], the [2021 report][report21], or the [2025 announcement][press]. |
| Terms result | **Pass, public domain** for these federal publications. “Pursuant to federal law, government-produced materials appearing on this site are not copyright protected.” [White House copyright policy][copyright]. “By virtue of the foregoing, public documents can generally be reprinted without legal restriction.” [GovInfo policy][policy]. Both distinguish third-party material. The [notice][notice] is the issuing agency's own text. The result is not a license for an independently maintained [website or map][center]. |
| Automated access | The [White House robots file][whrobots] excludes site-search queries, not the report or release. The [GovInfo robots file][gporobots] includes “Disallow: /search/” and “Disallow: /app/search/*”. The [Federal Register robots file][frrobots] includes “Disallow: /documents/search”; the public documents API path is distinct. The [National HIDTA Assistance Center robots file][nhacrobots] says “Disallow: /wp-admin/”. Nothing in the [GovInfo policy][policy], [White House copyright][copyright] or [White House privacy policy][privacy] forbids the tested direct file GETs. No disallowed search, admin or unblock endpoint was requested. |
| Attribution wording | No fixed wording for reprinting the agency's own material in the [White House copyright policy][copyright], [test report][report21], [release][press] or [notice][notice]. The [GovInfo policy][policy] says: “In those instances in which permission to reprint material from Government publications is granted, customary credit should be given to the Government department or agency which prepared the material.” It does not identify the Government Publishing Office as the author of these designations. |
| Test fetch | [Three HTTP 200 GETs](#test-responses): one short designation notice, one report with regional membership descriptions and one in-period announcement absent from the notice catalog. [Twelve HEAD replies](requests.json) cover ten notice HTML files and two reports. No full Federal Register issue, current national county table or map file was requested as a data test. |
| Native geography | Area named by the designating authority. The [2024 notice][notice] gives county name, state and regional HIDTA, not a FIPS county code. The [2021 report][report21] also describes independent cities, Alaska judicial districts and tribal territory covering **portions** of five North Carolina counties. The Chicago profile distinguishes membership from a task force's location. The county-definition vintage is not stated. Neither regional names nor partial counties were converted to whole county codes. |
| Area covered | The [2021 report, printed p. 2][report21] and [program description][resources] give 33 regions across all 50 states, the District of Columbia, Puerto Rico and the U.S. Virgin Islands. They do not claim that every county in those jurisdictions is designated. Other territories are not listed. One notice covers only the [areas changed by that notice][notice]. |
| Native time step | Irregular designation events, annual [report editions][report24meta] and a [current map][program]. [Federal Register date metadata][dates] have no `effective_on` or `dates` value for the nine in-period notices or the preceding one. The [test notice][notice] is signed October 22, filed October 25 and published October 28, 2024. No separate effective date is stated there. The candidate's “static, with designation dates” is not a verified national table of effective dates. |
| First and last period | Congress created the program in 1988 per [Office of National Drug Control Policy][resources]. The [2021 report][report21] labels regional designations as early as 1990. The earliest **designation notice title** identified in the [agency catalog][inventory] is September 16, 1997; that is not the start of the program. The [news page][news] lists a November 2026 designation announcement; the [program map][program] is labeled November 2026. A first complete national county roster with designation dates: not stated. |
| Collection period held | [Release inventory](#release-inventory): nine Federal Register additions notices during January 2017–December 2025, with April 21, 2016 immediately preceding; a September 22, 2025 agency announcement; 2021, 2023 and 2024 report editions located on current federal publication routes. No 2023 or 2025 designation title in the [Federal Register inventory][inventory]. The [2023 report][report23meta] and [2025 announcement][press] are distinct evidence for those years. A full January 2017 baseline, a dated county roster for every year, and a pre-2017 congressional report edition on these routes were not verified. |
| Release schedule | [Office of National Drug Control Policy][resources] accepts petitions throughout the year and reviews them at least annually. That does not promise an annual notice. The [Federal Register][frhelp] publishes on weekdays except federal holidays. A fixed delay between county designation and publication: not stated. [GovInfo metadata][report24meta] classify the report to Congress as annual. The [2021 report][report21] uses 2019 for complete performance data but separately names 2020 designations. |
| Revisions | The [Federal Register guide][frhelp] describes separate editorial and agency-prepared corrections. The [agency catalog][inventory] includes a November 3, 2014 notice removing five counties. Removal changes membership; it is not a missing value. No provisional flag, final flag, or in-place revision schedule is stated for county assignments in the [tested publications](#test-responses). A PDF filename containing `FINAL` is not a final-status field for every county. |
| History kept | Past [notices remain individually addressable](#release-inventory). The [GovInfo policy][policy] describes permanent public access. Its [congressionally mandated reports collection][cmrhelp] is not an inventory of every historical report: coverage generally starts December 23, 2022, and agencies may supply older reports. The [assistance-center page metadata][rostermeta] describe one currently modified roster, not a series of editions. No retention promise for past map versions is stated on the [program site][program]. |
| Suppression | A suppression rule and marker are not stated in the [notice][notice], [report][report21] or [announcement][press]. A designation notice names changes, not every previously designated area. Absence from that notice is not a published zero. |
| Definition breaks | The [2021 report, printed p. 2, footnote 1][report21] says that in April 2020 the five regions of the Southwest Border HIDTA became five distinct HIDTAs. The same counties can therefore have differently structured regional labels without newly becoming designated. The [2021 report][report21] labels the Alaska HIDTA “Designated in 2018”. That is a regional designation year, not a general rule for dating each county. No county-boundary vintage bridge is stated in the [program description][resources]. |
| Size | About **7.20 MB** for the identified three in-period report PDFs, the 2025 announcement and ten HTML notices including the preceding notice. The estimate and its limits are [below](#size-estimate). Largest measured in-period report: **2,405,181 bytes** for [2024][size24]. A maximum or total for every historical roster, alternative rendition or report not on these routes: not stated. |
| Rate limits | No numerical limit for the direct file requests in the [GovInfo robots][gporobots], [White House robots][whrobots] or [Federal Register robots][frrobots]. For the alternate keyed API, the [gateway manual][keymanual] says “1,000 requests per hour” is the default and notes that limits may vary by service. No credentialed requests were made. |
| Needs from Luke | None for the [passing routes](#test-responses). No duplicate-route agreement, key or archive request is needed under [Q-001](../../QUESTIONS.md#q-001-ruled). No source inclusion, date imputation, or treatment of partial counties is proposed here. |
| Result | **Ready.** Official federal [reports and notices](#test-responses) return named designations without an account or an agreement. A working route does not establish a time-complete county panel. |

## Release inventory

The [Federal Register agency API][inventory] returned 163 titles in one page. Independent [phrase][frphrase] and [abbreviation][frabbr] searches without the agency filter confirmed the nine in-period designation titles and the preceding one. The numbers below are counts in titles, not deduplicated counties. The issuing agency does not call every unit a county.

| Publication date | Office of National Drug Control Policy document | Units in title |
|---|---|---:|
| 2016-04-21 | 2016-09230: [Designation of Two Counties as High Intensity Drug Trafficking Areas](https://www.govinfo.gov/content/pkg/FR-2016-04-21/html/2016-09230.htm) ([PDF](https://www.govinfo.gov/content/pkg/FR-2016-04-21/pdf/2016-09230.pdf)) | 2 |
| 2017-09-29 | 2017-20937: [Designation of 16 Counties as High Intensity Drug Trafficking Areas](https://www.govinfo.gov/content/pkg/FR-2017-09-29/html/2017-20937.htm) ([PDF](https://www.govinfo.gov/content/pkg/FR-2017-09-29/pdf/2017-20937.pdf)) | 16 |
| 2018-05-07 | 2018-09567: [Designation of Three High Intensity Drug Trafficking Areas](https://www.govinfo.gov/content/pkg/FR-2018-05-07/html/2018-09567.htm) ([PDF](https://www.govinfo.gov/content/pkg/FR-2018-05-07/pdf/2018-09567.pdf)) | 3 |
| 2018-10-16 | 2018-22462: [Designation of 10 Areas as High Intensity Drug Trafficking Areas](https://www.govinfo.gov/content/pkg/FR-2018-10-16/html/2018-22462.htm) ([PDF](https://www.govinfo.gov/content/pkg/FR-2018-10-16/pdf/2018-22462.pdf)) | 10 |
| 2019-09-11 | 2019-19661: [Designation of Eleven Areas as High Intensity Drug Trafficking Areas](https://www.govinfo.gov/content/pkg/FR-2019-09-11/html/2019-19661.htm) ([PDF](https://www.govinfo.gov/content/pkg/FR-2019-09-11/pdf/2019-19661.pdf)) | 11 |
| 2020-06-04 | 2020-12105: [Designation of Twelve Areas as High Intensity Drug Trafficking Areas](https://www.govinfo.gov/content/pkg/FR-2020-06-04/html/2020-12105.htm) ([PDF](https://www.govinfo.gov/content/pkg/FR-2020-06-04/pdf/2020-12105.pdf)) | 12 |
| 2020-06-11 | 2020-12658: [Designation of Three Areas as High Intensity Drug Trafficking Areas](https://www.govinfo.gov/content/pkg/FR-2020-06-11/html/2020-12658.htm) ([PDF](https://www.govinfo.gov/content/pkg/FR-2020-06-11/pdf/2020-12658.pdf)) | 3 |
| 2021-05-24 | 2021-10852: [Designation of Six Areas as High Intensity Drug Trafficking Areas](https://www.govinfo.gov/content/pkg/FR-2021-05-24/html/2021-10852.htm) ([PDF](https://www.govinfo.gov/content/pkg/FR-2021-05-24/pdf/2021-10852.pdf)) | 6 |
| 2022-07-27 | 2022-16095: [Designation of Six Areas as High Intensity Drug Trafficking Areas](https://www.govinfo.gov/content/pkg/FR-2022-07-27/html/2022-16095.htm) ([PDF](https://www.govinfo.gov/content/pkg/FR-2022-07-27/pdf/2022-16095.pdf)) | 6 |
| 2024-10-28 | 2024-24949: [Designation of Five Areas as High Intensity Drug Trafficking Areas](https://www.govinfo.gov/content/pkg/FR-2024-10-28/html/2024-24949.htm) ([PDF](https://www.govinfo.gov/content/pkg/FR-2024-10-28/pdf/2024-24949.pdf)) | 5 |

All ten notice HTML HEAD requests returned HTTP 200 without `Content-Length` ([ledger](requests.json)). The two 2020 titles name 12 and three areas. The [2021 report, printed p. 192][report21] independently lists 15 new counties, independent cities or areas in 2020. It does not supply 15 effective days. The [2024 notice][notice] identifies Yavapai in Arizona, Kankakee in Illinois, Rensselaer in New York, and Beltrami and Stearns in Minnesota. The [September 2025 announcement][press] adds St. Joseph County, Indiana and Rogers County, Oklahoma. These are two sources of publication dates; neither was converted into a monthly series.

The annual reports describe regions as well as changes. The [2021 PDF][report21] has 194 pages. Its 33 regional profiles each give a **regional** designation year. The [2023 metadata][report23meta] list 211 pages and January 26, 2023 as the submission date to Congress. The [2024 metadata][report24meta] list 223 pages and February 22, 2024. Those two reports are agency deposits, not third-party copies. Their file bodies were not fetched. The [report index][cmrindex], [government publications index][pubindex] and [White House resource page][resources] did not establish a continuous series on current hosts. Lack of a located report is not evidence of no designations. The [2026 report][report26] returned HTTP 200 to HEAD but is a later edition outside the collection window.

## Size estimate

The [2021 PDF][report21] is 2,104,503 bytes. Government Publishing Office preservation records give 2,404,654 bytes for [2023][size23] and 2,405,181 bytes for [2024][size24]. These are the sizes of the public PDF renditions, not the metadata files. The three reports total **6,914,338 bytes**. The [2025 announcement][press] added 267,370 bytes at test time. At the [test notice's][notice] 1,792 bytes per HTML file, ten notices would add about 17,920 bytes, for about 7,199,628 bytes in all. The [HEAD replies](requests.json) did not give those ten individual lengths. The 3,880,563-byte 2026 report is not in the estimate.

## Other routes

- **Current roster and map.** The [map site][program] labels its counties “Program Counties November 2026”. It points readers to the [National HIDTA Assistance Center list][roster]. The [page metadata][rostermeta] label its headings `STATE`, `HIDTA`, `COUNTY`. The page date is July 19, 2024; it was modified December 2, 2026. Neither date is an effective date for every listed county. The [page sitemap][nhacpages] lists one county roster. No in-period national tables with county-effective-date columns were found there. The [grant page][grants] mentions a 2023 designation map but did not expose a public file link next to that label. The [current resources page][resources] points to the current map. No map geometry or roster data response was retained.
- **Federal Register.** The human-facing agency index, developer documentation and policy path redirected to `https://unblock.federalregister.gov`. No redirect was followed. The [public agency API][agencies] identifies agency 390 and its current slug. The public [document index][inventory] worked without sign-in. It supplies links, not full national membership history. GovInfo publishes the [official issue and individual notice renditions][frhelp]. No license was assumed for a blocked web page. No archive substituted for it.
- **GovInfo API.** The [developer documentation][developers] requires a gateway key. The [API-host robots request][apirobots] returned HTTP 500. The attempted [gateway terms address][keyterms] returned 404. No separate API agreement was verified or accepted. No key was requested or transmitted. If ever needed, the environment variable would be `GOVINFO_API_KEY`. The federal publications themselves have direct public links; the API is not known to hold distinct county designations.

### Assistance-center notices

The [National HIDTA Assistance Center home page][center] states:

> © 2026 National HIDTA Assistance Center (NHAC). All Rights Reserved.

> Services and material provided by NHAC are not available to police agencies or offices outside of the United States.

These are the exact public notices, not a statement that the agency's Federal Register notices are restricted. The [home page][center] was read at `2026-12-02T22:49:47+00:00` (159,083 bytes, SHA-256 `117a468bc5b997fb156b85dfe4d72cd319b3c4e2bae8605e7d10e95f987a8ddb`). The public text is recorded here instead of publishing the raw page, which included web-form nonces. The [program summary][programnotice] credits the same center and displays “© 2026.”. No roster reuse grant was found. The attempted [privacy][nhacprivacy] and [terms][nhacterms] addresses returned 404. The [program host's robots request][programrobots] returned 404; under [Q-001](../../QUESTIONS.md#q-001-ruled) that is no robots rule, not a license. The hostname without `www` failed TLS verification. No certificate check was disabled.

## Test responses

| Request (GET) | UTC | HTTP | Format and bytes | Unchanged response | SHA-256 |
|---|---|---:|---|---|---|
| <https://www.govinfo.gov/content/pkg/FR-2024-10-28/html/2024-24949.htm> | `2026-12-02T22:51:10+00:00` | 200 | text/html, 1,792 | [notice-2024-24949.html](evidence/notice-2024-24949.html) | `5aead19ee42516bb540fe0f0e9c7cfec5f2316d0f6e7b9a4919db10de4cd5995` |
| <https://www.whitehouse.gov/wp-content/uploads/2025/03/2021-HIDTA-Annual-Congressional-Report-FINAL-FOR-TRANSMISSION.pdf> | `2026-12-02T22:51:11+00:00` | 200 | application/pdf, 2,104,503 | [wh-report21.pdf](evidence/wh-report21.pdf) | `07b83717666fd00a665b38307321a1ec852d8248fa93a8cee2fa5244f613bae9` |
| <https://www.whitehouse.gov/releases/2025/09/the-white-house-announces-two-newly-designated-high-intensity-drug-trafficking-areas/> | `2026-12-02T22:52:31+00:00` | 200 | text/html, 267,370 | [wh-release25.html](evidence/wh-release25.html) | `9667285fff18e238504ba612ec3e8c6a7863414c4cca3db876bf9425b59162b4` |

## Policy and robots evidence

The White House policy files are reused from row 3. Retrieval times are UTC. A saved HTTP error body documents what the host returned; it does not authorize access.

| Exact address | UTC | HTTP | Saved body | SHA-256 |
|---|---|---:|---|---|
| <https://www.whitehouse.gov/copyright/> | `2026-12-02T22:06:55+00:00` | 200 | [wh-copyright.html](../row_03/evidence/wh-copyright.html) | `e7b6765fcb1ce6361ef983bd0ce3b96d573f49e2d4fc6a7ad4ad85258eec6cf8` |
| <https://www.whitehouse.gov/privacy/> | `2026-12-02T22:06:55+00:00` | 200 | [wh-privacy.html](../row_03/evidence/wh-privacy.html) | `34b9732f4ecdcccb951da67e59f77d6feb1a8754356a0aee135b1e88fdd32e7d` |
| <https://www.whitehouse.gov/robots.txt> | `2026-12-02T22:06:51+00:00` | 200 | [whitehouse-robots.txt](../row_03/evidence/whitehouse-robots.txt) | `44c691a48cb56ed97912daf32352c7de679f4fb2ade725a5cdc91efb7b43e496` |
| <https://api.govinfo.gov/robots.txt> | `2026-12-02T22:54:05+00:00` | 500 | [api-robots.txt](evidence/api-robots.txt) | `7e2591ac4d40093c91ef06461fbb6a96e9fe08159b909e76b2b7a41d6e5455b8` |
| <https://www.federalregister.gov/robots.txt> | `2026-12-02T22:48:47+00:00` | 200 | [fr-robots.txt](evidence/fr-robots.txt) | `6c180c52aac5e205b870c129f0edc466413fe32eeefea40fefcde42464e8ba62` |
| <https://www.govinfo.gov/about/policies> | `2026-12-02T22:48:54+00:00` | 200 | [govinfo-policy.html](evidence/govinfo-policy.html) | `d9e3a2f1cb4486ab4ecc4eff640f94f9a9bb8655ca71ff00694b236e7011ad1c` |
| <https://www.govinfo.gov/robots.txt> | `2026-12-02T22:48:47+00:00` | 200 | [govinfo-robots.txt](evidence/govinfo-robots.txt) | `44c5698f1245cef059b8722b6108a87a128c61dbf4c25fbe11402952b805309c` |
| <https://api.data.gov/robots.txt> | `2026-12-02T22:55:28+00:00` | 404 | [keys-robots.html](evidence/keys-robots.html) | `e3adcead3f4e4303a792ad07e426beda3e310c3b7a77d8289a2500c31e5df476` |
| <https://www.nhac.org/robots.txt> | `2026-12-02T22:49:05+00:00` | 200 | [nhac-robots.txt](evidence/nhac-robots.txt) | `92ace13def770c8a4e616a7b858a987d7fb636a75f31c1b507a86bcf317c23c8` |
| <https://www.hidtaprogram.org/summary.php> | `2026-12-02T22:51:45+00:00` | 200 | [program-notice.html](evidence/program-notice.html) | `43017878a4db3a55764bae6dc5496c96e9313a8f900b912e8216447af341e99f` |
| <https://www.hidtaprogram.org/robots.txt> | `2026-12-02T22:48:46+00:00` | 404 | [program-robots.html](evidence/program-robots.html) | `cdc8b52c9402b72ef9c698027c0d2ea63058ed98b832a31d3ac57c9e7f8b35ed` |

The [probe](probe.py) uses the standard library. The [named resources](resources.json) include unused addresses; the [request ledger](requests.json) records actual HTTP replies. To repeat a GovInfo notice test, run `python3 access_test/row_08/probe.py --directory /tmp/hidta-review govinfo-robots` using a fresh directory. Inspect the robots reply. Request `govinfo-policy` in that directory and review the policy. Only if the terms still pass, request `notice-2024-24949`. This is not a collector.

[resources]: https://www.whitehouse.gov/ondcp/information-resources/
[grants]: https://www.whitehouse.gov/ondcp/information-resources/grant-programs/
[center]: https://www.nhac.org/
[program]: https://www.hidtaprogram.org/
[inventory]: https://www.federalregister.gov/api/v1/documents.json?conditions%5Bagencies%5D%5B%5D=office-of-national-drug-control-policy&per_page=1000&fields%5B%5D=title&fields%5B%5D=document_number&fields%5B%5D=publication_date&fields%5B%5D=pdf_url&fields%5B%5D=html_url
[frhelp]: https://www.govinfo.gov/help/fr
[cmrhelp]: https://www.govinfo.gov/help/cmr
[report21]: https://www.whitehouse.gov/wp-content/uploads/2025/03/2021-HIDTA-Annual-Congressional-Report-FINAL-FOR-TRANSMISSION.pdf
[report26]: https://www.whitehouse.gov/wp-content/uploads/2025/03/2026-HIDTA-Report-to-Congress-Final.pdf
[notice]: https://www.govinfo.gov/content/pkg/FR-2024-10-28/html/2024-24949.htm
[press]: https://www.whitehouse.gov/releases/2025/09/the-white-house-announces-two-newly-designated-high-intensity-drug-trafficking-areas/
[report23meta]: https://www.govinfo.gov/metadata/pkg/CMR-PREX26-00185055/mods.xml
[report24meta]: https://www.govinfo.gov/metadata/pkg/CMR-PREX26-00186115/mods.xml
[size23]: https://www.govinfo.gov/metadata/pkg/CMR-PREX26-00185055/premis.xml
[size24]: https://www.govinfo.gov/metadata/pkg/CMR-PREX26-00186115/premis.xml
[developers]: https://www.govinfo.gov/developers
[policy]: https://www.govinfo.gov/about/policies
[whrobots]: https://www.whitehouse.gov/robots.txt
[copyright]: https://www.whitehouse.gov/copyright/
[privacy]: https://www.whitehouse.gov/privacy/
[gporobots]: https://www.govinfo.gov/robots.txt
[frrobots]: https://www.federalregister.gov/robots.txt
[nhacrobots]: https://www.nhac.org/robots.txt
[dates]: https://www.federalregister.gov/api/v1/documents.json?conditions%5Bagencies%5D%5B%5D=office-of-national-drug-control-policy&conditions%5Bterm%5D=%22High+Intensity+Drug+Trafficking%22&per_page=1000&fields%5B%5D=title&fields%5B%5D=document_number&fields%5B%5D=publication_date&fields%5B%5D=effective_on&fields%5B%5D=dates
[news]: https://www.whitehouse.gov/ondcp/news/
[rostermeta]: https://www.nhac.org/wp-json/wp/v2/pages?slug=hidta-counties-by-state&_fields=link,title,modified,date,excerpt
[roster]: https://www.nhac.org/hidta-counties-by-state/
[keymanual]: https://api.data.gov/docs/developer-manual/
[frphrase]: https://www.federalregister.gov/api/v1/documents.json?conditions%5Bterm%5D=%22High+Intensity+Drug+Trafficking%22&conditions%5Bpublication_date%5D%5Bgte%5D=2016-01-01&conditions%5Bpublication_date%5D%5Blte%5D=2025-12-31&per_page=1000&fields%5B%5D=title&fields%5B%5D=document_number&fields%5B%5D=publication_date
[frabbr]: https://www.federalregister.gov/api/v1/documents.json?conditions%5Bterm%5D=%22HIDTA%22&conditions%5Bpublication_date%5D%5Bgte%5D=2016-01-01&conditions%5Bpublication_date%5D%5Blte%5D=2025-12-31&per_page=1000&fields%5B%5D=title&fields%5B%5D=document_number&fields%5B%5D=publication_date
[cmrindex]: https://www.govinfo.gov/sitemap/CMR_sitemap_index.xml
[pubindex]: https://www.govinfo.gov/sitemap/GOVPUB_sitemap_index.xml
[nhacpages]: https://www.nhac.org/wp-sitemap-posts-page-1.xml
[agencies]: https://www.federalregister.gov/api/v1/agencies.json
[apirobots]: https://api.govinfo.gov/robots.txt
[keyterms]: https://api.data.gov/terms/
[programnotice]: https://www.hidtaprogram.org/summary.php
[nhacprivacy]: https://www.nhac.org/privacy-policy/
[nhacterms]: https://www.nhac.org/terms-of-use/
[programrobots]: https://www.hidtaprogram.org/robots.txt
