# Row 27: HRSA shortage area designations

**Row:** [27](../../../protocols/candidate_sources.md).

**Source:** [HRSA shortage area designations](https://data.hrsa.gov/topics/health-workforce/shortage-areas). This record covers primary medical care and mental health. It does not test dental designations or Medically Underserved Areas and Populations.

**Result:** Ready. The two October 2024 workbooks contain 7,687 primary care and 7,690 mental health designation records. Earlier workbooks, 2025 coverage and component geometries remain unverified. [Q-016](../../../QUESTIONS.md#q-016-ruled). [Test evidence](../research_20261203T193537Z-9fe6a610_cfa7132117a3/supplement.md).

**Official pages:** [Shortage areas](https://data.hrsa.gov/topics/health-workforce/shortage-areas) and the linked pages below.

**Routes:** [Data downloads](https://data.hrsa.gov/data/download), [HPSA Find](https://data.hrsa.gov/topics/health-workforce/shortage-areas/hpsa-find) and the dated notice listings below.

## Official pages and routes

- [HRSA Shortage Areas](https://data.hrsa.gov/topics/health-workforce/shortage-areas) describes the geographic, population and facility designations for both disciplines. It links the forms, maps and Federal Register notice page. [HRSA Data Downloads](https://data.hrsa.gov/data/download) publishes the bulk routes below. The [HRSA FAQ](https://data.hrsa.gov/about/faq) describes downloadable formats. These are the agency's routes, not mirrors.
- [HRSA HPSA Find](https://data.hrsa.gov/topics/health-workforce/shortage-areas/hpsa-find) is a public form. The [older path](https://data.hrsa.gov/tools/shortage-area/hpsa-find) returned HTTP 307 to the current form. The topic page documents filtering by state, county, discipline, type, score, status, rural status and update date. The form page loaded without sign-in. No search was submitted. The same topic page links government [Data Explorer primary care](https://data.hrsa.gov/data/data-explorer?paramServiceId=HPSA&paramFilterId=1&paramHPSAStatus=D&paramHPSADetail=Y) and [Data Explorer mental health](https://data.hrsa.gov/data/data-explorer?paramServiceId=HPSA&paramFilterId=7&paramHPSAStatus=D&paramHPSADetail=Y) reports. These links explicitly request designated status. They were not opened. The topic also distinguishes [address lookup](https://data.hrsa.gov/tools/shortage-area/by-address) from a county or component listing. The address lookup is not a replacement for either listing.
- [HRSA Federal Register Notice](https://data.hrsa.gov/topics/health-workforce/shortage-areas/frn) links two county and county-equivalent snapshot workbooks. For each discipline, an XLSX is the smallest dated bulk file verified by publisher-advertised size on this page. It also links PDFs. The notice says the lists cover geographic areas, population groups and facilities designated or proposed for withdrawal as of October 15, 2024. No file body or header was tested; file contents, payload sizes, and continued availability are unverified.
- [HRSA GIS Developer Tools](https://data.hrsa.gov/tools/gis-developer-tools) is a link on the [HRSA Shortage Areas](https://data.hrsa.gov/topics/health-workforce/shortage-areas) page. The candidate [ArcGIS directory](https://gisportal.hrsa.gov/arcgis/rest/services?f=pjson) returned HTTP 404. No public query endpoint or service-specific terms were verified. Use the official GIS Developer Tools link rather than guessing another directory.
- [Federal Register search response](requests/fr-inventory.json) is notice metadata, not a designation data route. The [HHS catalog search response](requests/hhs-catalog.json) identifies the warehouse and address tool. Several other hits are state-specific or unrelated products. [Data.gov API search](requests/catalog-search.json) and [Data.gov landing lead](requests/catalog-landing.json) both returned HTTP 404. Neither establishes a separate dataset license or releases.

| HRSA bulk download | Primary medical care | Mental health |
|---|---|---|
| All current Health Professional Shortage Areas | [CSV](https://data.hrsa.gov/DataDownload/DD_Files/BCD_HPSA_FCT_DET_PC.csv), [XLSX](https://data.hrsa.gov/DataDownload/DD_Files/BCD_HPSA_FCT_DET_PC.xlsx) | [CSV](https://data.hrsa.gov/DataDownload/DD_Files/BCD_HPSA_FCT_DET_MH.csv), [XLSX](https://data.hrsa.gov/DataDownload/DD_Files/BCD_HPSA_FCT_DET_MH.xlsx) |
| Area component boundaries | [SHP ZIP](https://data.hrsa.gov/DataDownload/DD_Files/HPSA_CMPPC_SHP.zip) | [SHP ZIP](https://data.hrsa.gov/DataDownload/DD_Files/HPSA_CMPMH_SHP.zip) |
| Area designation boundaries | [SHP ZIP](https://data.hrsa.gov/DataDownload/DD_Files/HPSA_PLYPC_SHP.zip) | [SHP ZIP](https://data.hrsa.gov/DataDownload/DD_Files/HPSA_PLYMH_SHP.zip) |
| Facility designations | [SHP ZIP](https://data.hrsa.gov/DataDownload/DD_Files/HPSA_PNTPC_SHP.zip) | [SHP ZIP](https://data.hrsa.gov/DataDownload/DD_Files/HPSA_PNTMH_SHP.zip) |
| Auto-HPSA scoring supplement | [CSV](https://data.hrsa.gov/DataDownload/DD_Files/SDMS_AUTO_HPSA_SITE_PC.csv), [XLSX](https://data.hrsa.gov/DataDownload/DD_Files/SDMS_AUTO_HPSA_SITE_PC.xlsx) | [CSV](https://data.hrsa.gov/DataDownload/DD_Files/SDMS_AUTO_HPSA_SITE_MH.csv), [XLSX](https://data.hrsa.gov/DataDownload/DD_Files/SDMS_AUTO_HPSA_SITE_MH.xlsx) |
| County and county-equivalent notice listing | [XLSX, approx. 284 KB](https://data.hrsa.gov/DataDownload/FRN/D_BCD_HPSA_H1_FederalRegister.xlsx), [PDF, approx. 1051 KB](https://data.hrsa.gov/DataDownload/FRN/D_BCD_HPSA_H1_FederalRegister.pdf) | [XLSX, approx. 280 KB](https://data.hrsa.gov/DataDownload/FRN/F_BCD_HPSA_H7_FederalRegister.xlsx), [PDF, approx. 2185 KB](https://data.hrsa.gov/DataDownload/FRN/F_BCD_HPSA_H7_FederalRegister.pdf) |

**Barrier:** The [download index](https://data.hrsa.gov/data/download) and linked pages show no advertised sign-in, token, application, payment or manual download for the public bulk links, form or Data Explorer. Opening public documentation does not establish permission for data publication. The terms finding blocks data tests. GIS endpoint availability and requirements are not stated. No terms acceptance was given.

## Terms and automated access

**Terms files:** The [HHS metadata](requests/hhs-catalog.json) and other links in this table are request sidecars containing the full source address, UTC retrieval time, HTTP status, byte count, SHA-256, and separately labeled public path. They link recorded replies, not claims that the pages were readable.

| Evidence | Request and exact provenance |
|---|---|
| HRSA Data Warehouse and address lookup license declarations | [HHS catalog search](requests/hhs-catalog.json), HTTP 200; catalog records [b9j7-b9an](https://healthdata.gov/d/b9j7-b9an) and [vjj5-ef62](https://healthdata.gov/d/vjj5-ef62) each name HRSA as publisher and list `https://opendatacommons.org/licenses/odbl/1.0/` in `Common-Core_License`. |
| Open Database License 1.0 text | [Reused original](../../row_09/evidence/odc-plain.txt), [provenance](../../row_09/evidence/odc-plain.txt.json); `https://opendatacommons.org/licenses/odbl/odbl-10.txt`, 2026-12-02T23:06:14+00:00, SHA-256 `607680718977f6f6c9607972afd98f208573f19251315ed1362a8589b51beaf5`. |
| Linked HHS policy | [HHS Disclaimers](requests/hhs-disclaimer.json), HTTP 403. The notice is unread, not silent. |
| HRSA policy leads | [Data portal disclaimer lead](requests/site-policy.json), HTTP 404; [agency policy lead](requests/agency-policy.json), HTTP 403. |
| Robots | [Data portal](requests/robots-data.hrsa.gov.json) 200; [HRSA main website](requests/robots-www.hrsa.gov.json) 403; [Bureau of Health Workforce](requests/robots-bhw.hrsa.gov.json) 403; [candidate GIS host](requests/robots-gisportal.hrsa.gov.json) 404; [HHS policy site](requests/robots-www.hhs.gov.json) 403; [HHS catalog](requests/robots-healthdata.gov.json) 200; [Data.gov catalog](requests/robots-catalog.data.gov.json) 200; [Federal Register](requests/robots-www.federalregister.gov.json) 200. |

**Terms result:** [Share-alike](https://opendatacommons.org/licenses/odbl/1.0/), applied to both designation files under [Q-016](../../../QUESTIONS.md#q-016-ruled). ODbL 1.0 §4.4(a) says:

> Any Derivative Database that You Publicly Use must be only under
> the terms of:
>
> i. This License;
>
> ii. A later version of this License similar in spirit to this
> License; or
>
> iii. A compatible license.

The data download page and notice page state no separate reuse terms for these particular files. The warehouse declaration is broader than a file-level license. It is not evidence that either particular file expressly carries ODbL. Nor does the directly linked, unread HHS policy settle that scope. The address tool declaration applies to a different route. Do not use it to assert a separate condition on all designation files. No owner approval of share-alike applies to row 27.

**Automated access:** The [HRSA data portal robots file](evidence/robots-data.hrsa.gov.body) uses `Disallow: /` for a group of named agents. That group has no wildcard or `SubstanceNet-collector` entry. The [HHS catalog robots file](evidence/robots-healthdata.gov.body) has `Crawl-delay: 1`. The [Data.gov catalog robots file](evidence/robots-catalog.data.gov.body) has `Crawl-Delay: 10`. The [Federal Register robots file](evidence/robots-www.federalregister.gov.body) disallows several document/search paths but not `/api/v1/documents.json`. All eight robots replies are recorded. HTTP 403 and 404 mean no robots rules for this test under Q-002. They do not establish terms. The read product pages are silent about a separate automation condition for the bulk files. No hidden endpoint or CAPTCHA was used.

**Attribution wording:** File-specific required wording is not stated on the [download index](https://data.hrsa.gov/data/download) or [notice page](https://data.hrsa.gov/topics/health-workforce/shortage-areas/frn). If ODbL applies, §4.3 gives this example: “Contains information from DATABASE NAME, which is made available here under the Open Database License (ODbL).” Cite HRSA and the applicable release; do not imply government endorsement.

**Rate limits:** The [two catalog crawl delays](#terms-and-automated-access) are quoted above. A data portal or Federal Register API request-rate limit is not stated in the inspected pages and replies.

## Test fetch and data facts

**Test fetch:** Ready. The two October 2024 workbooks contain 7,687 primary care and 7,690 mental health designation records. Earlier workbooks, 2025 coverage and component geometries remain unverified. [Q-016](../../../QUESTIONS.md#q-016-ruled). [Test evidence](../research_20261203T193537Z-9fe6a610_cfa7132117a3/supplement.md).

**Native geography:** The [HRSA product page](https://data.hrsa.gov/topics/health-workforce/shortage-areas) distinguishes geographic areas, population groups and facilities. The [metadata workbook](https://data.hrsa.gov/DataDownload/DD_Files/HPSA_DATAMART_METADATA.XLSX) says components share the HPSA Source Identification Number. Its first character identifies discipline, with `1` for primary care and `7` for mental health. The geography code is text. The workbook documents separate geography code and geography type fields and five-character state-county FIPS, plus examples of census tract and county subdivision codes. Its geography code examples span several HRSA products; they do not establish the observed components or vintages of these downloads. The [download index](https://data.hrsa.gov/data/download) separates area component boundaries from designation boundaries and facility points. A component need not be a whole county. A facility or population group does not designate the full enclosing county. The county and tract boundary years used in these two products are not stated in the pages inspected.

**Area covered:** The [HRSA product page](https://data.hrsa.gov/topics/health-workforce/shortage-areas) describes nationwide designations. The [dictionary](https://data.hrsa.gov/DataDownload/DD_Files/HPSA_DATAMART_METADATA.XLSX) state vocabulary includes all states, the District of Columbia, American Samoa, Guam, the Northern Mariana Islands, Puerto Rico, the U.S. Virgin Islands and other jurisdictions. That vocabulary is not an inventory of observations. Observed state, District of Columbia and territory coverage is not stated separately for these two products.

**Native time step:** The [download index](https://data.hrsa.gov/data/download) says `Refresh Cycle: Daily` and `Updated: 12/2/2026` for Shortage Areas. The [dictionary](https://data.hrsa.gov/DataDownload/DD_Files/HPSA_DATAMART_METADATA.XLSX) defines the warehouse record create date as the snapshot refresh date. Daily current-state refresh is not a retained daily time series. [HRSA Federal Register Notice](https://data.hrsa.gov/topics/health-workforce/shortage-areas/frn) links a dated snapshot. The [topic page](https://data.hrsa.gov/topics/health-workforce/shortage-areas) links a separate quarterly summary, not a county snapshot inventory. This refines the candidate's “Continuous” lead.

**First and last period:** First and last available observation dates are not stated for either daily download. The earliest annual list in the bounded [Federal Register search](requests/fr-inventory.json) is the September 1, 2011 status published November 3, 2011. The latest list identified by that search is the October 15, 2024 status published November 5, 2024. These are search bounds, not proof of a first or last release. The linked 2024 snapshot and December 2026 daily index are different products.

**Collection period held:** The agency notice site links October 15, 2024 data for both products. The following [Federal Register search](requests/fr-inventory.json) matches document 10 in-period notices and the latest matching preceding notice. The older linked workbooks and actual designation membership have not been verified. The search found no matching 2025 list. December 2025 coverage is not established, and this search does not prove that a 2025 release did not exist.

| Publication | Status as of | Official notice |
|---|---|---|
| 2016-07-01 | 2016-05-13 | [2016-15678](https://www.federalregister.gov/documents/2016/07/01/2016-15678/lists-of-designated-primary-medical-care-mental-health-and-dental-health-professional-shortage-areas) |
| 2017-06-26 | 2017-05-01 | [2017-13313](https://www.federalregister.gov/documents/2017/06/26/2017-13313/lists-of-designated-primary-medical-care-mental-health-and-dental-health-professional-shortage-areas) |
| 2018-07-02 | 2018-05-01 | [2018-14115](https://www.federalregister.gov/documents/2018/07/02/2018-14115/lists-of-designated-primary-medical-care-mental-health-and-dental-health-professional-shortage-areas) |
| 2019-06-25 | 2019-05-01 | [2019-13395](https://www.federalregister.gov/documents/2019/06/25/2019-13395/lists-of-designated-primary-medical-care-mental-health-and-dental-health-professional-shortage-areas) |
| 2020-06-15 | 2020-05-01 | [2020-12832](https://www.federalregister.gov/documents/2020/06/15/2020-12832/lists-of-designated-primary-medical-care-mental-health-and-dental-health-professional-shortage-areas) |
| 2021-07-07 | 2021-04-30 | [2021-14408](https://www.federalregister.gov/documents/2021/07/07/2021-14408/lists-of-designated-primary-medical-care-mental-health-and-dental-health-professional-shortage-areas) |
| 2022-07-07 | 2022-04-29 | [2022-14501](https://www.federalregister.gov/documents/2022/07/07/2022-14501/lists-of-designated-primary-medical-care-mental-health-and-dental-health-professional-shortage-areas) |
| 2023-07-03 | 2023-04-28 | [2023-14092](https://www.federalregister.gov/documents/2023/07/03/2023-14092/lists-of-designated-primary-medical-care-mental-health-and-dental-health-professional-shortage-areas) |
| 2024-01-02 | 2023-12-02 | [2023-28844](https://www.federalregister.gov/documents/2024/01/02/2023-28844/lists-of-designated-primary-medical-care-mental-health-and-dental-health-professional-shortage-areas) |
| 2024-07-01 | 2024-04-15 | [2024-14477](https://www.federalregister.gov/documents/2024/07/01/2024-14477/lists-of-designated-primary-medical-care-mental-health-and-dental-health-professional-shortage-areas) |
| 2024-11-05 | 2024-10-15 | [2024-25624](https://www.federalregister.gov/documents/2024/11/05/2024-25624/lists-of-designated-primary-medical-care-mental-health-and-dental-health-professional-shortage-areas) |

**Release schedule:** Daily refresh for the current download, with lag from a designation decision not stated. [The 2024 notice page](https://data.hrsa.gov/topics/health-workforce/shortage-areas/frn) refers to annual review. The observed notice publication delays vary; the October 15, 2024 list was published 21 days after the snapshot date. The next expected release is not stated.

**Revisions:** The [November 2024 notice page](https://data.hrsa.gov/topics/health-workforce/shortage-areas/frn) says it supersedes July 2024. The [January 2024 notice](https://www.federalregister.gov/documents/2024/01/02/2023-28844/lists-of-designated-primary-medical-care-mental-health-and-dental-health-professional-shortage-areas) says the agency reevaluated submissions and withdrew designations that still failed requirements at the December pull. The [dictionary](https://data.hrsa.gov/DataDownload/DD_Files/HPSA_DATAMART_METADATA.XLSX) distinguishes, among others, current statuses `D` designated, `P` proposed for withdrawal, and `W` withdrawn. These are designation statuses, not labels for provisional or final statistical estimates. No systematic daily revision history or provisional/final flag is stated.

**History kept:** The [current download page](https://data.hrsa.gov/data/download) presents a refresh, not a date-indexed archive. The [notice page](https://data.hrsa.gov/topics/health-workforce/shortage-areas/frn) links only one named notice vintage. It passes no vintage parameter in its workbook addresses. Retained historical component files, date-indexed backups, and archive retention rules are not stated. A notice abstract is not its underlying file. Do not reconstruct historical designations from current designation dates or status.

**Suppression:** Not stated in the [product page](https://data.hrsa.gov/topics/health-workforce/shortage-areas), [metadata workbook](https://data.hrsa.gov/DataDownload/DD_Files/HPSA_DATAMART_METADATA.XLSX) or [notice page](https://data.hrsa.gov/topics/health-workforce/shortage-areas/frn) as a disclosure rule for the two files. Dictionary nullability and the historical status `N` (`No Data Provided`) are not evidence of suppression. No sample was parsed to check actual missing markers.

**Definition breaks:** The [July 2022 notice](https://www.federalregister.gov/documents/2022/07/07/2022-14501/lists-of-designated-primary-medical-care-mental-health-and-dental-health-professional-shortage-areas) extended the transition for proposed withdrawals following COVID-19. The [July 2023 notice](https://www.federalregister.gov/documents/2023/07/03/2023-14092/lists-of-designated-primary-medical-care-mental-health-and-dental-health-professional-shortage-areas) extended it again pending the next review. The [January 2024 notice](https://www.federalregister.gov/documents/2024/01/02/2023-28844/lists-of-designated-primary-medical-care-mental-health-and-dental-health-professional-shortage-areas) documents the subsequent withdrawals. This is a documented change in the handling of designations pending withdrawal. A change in scoring formulas or county boundary definitions is not stated in the inspected sources.

**Size:** The [notice index](https://data.hrsa.gov/topics/health-workforce/shortage-areas/frn) advertises approximately 564 KB combined for the two in-period XLSX tests and approximately 3236 KB combined for the two PDFs. The largest single file shown for these two notice listings is approximately 2185 KB. The [live download index](https://data.hrsa.gov/data/download) does not state sizes for the current tables and boundary files. Overall collection-period size and largest bulk file size are not stated. If selected, check data headers before choosing a test body.

**Needs from Luke:** None for the tested route. [Q-016](../../../QUESTIONS.md#q-016-ruled). [Test evidence](../research_20261203T193537Z-9fe6a610_cfa7132117a3/supplement.md).

## Checks before import

[Offline validation](check_results.txt) checked request and body counts, response status and size, all hashes, that the dictionary is an intact documentation workbook and the two matched catalog records state the quoted license, and that the notice dates are present in the Federal Register response. All five sanitized HTML files contain two exact-value redactions each after offline review. The response bytes before redaction remain in account-only private quarantine. The [request sidecars](requests/) distinguish the original and public hashes and sizes. No designation table or feature was saved or altered. The validation scans every file in this artifact directory and every internal dictionary member for credential indicators. It also checks that the private originals' detected values do not occur in any public artifact. Global candidate inventory, index, summary and question checks belong to the coordinator; this worker did not alter or certify them.
