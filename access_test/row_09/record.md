# CDC WONDER multiple cause of death

**Needs Luke.** The [historical CDC description][old09] distinguishes the underlying cause of death from as many as twenty additional causes. That distinction matters for counting overdoses involving a particular drug. It does not establish permission to republish county counts. The [current agreement][agreement] itself returned HTTP 403. No agreement was accepted. No deaths were queried. [Q-005](../../QUESTIONS.md#q-005-open) asks for the public documentation, not an export.

| Field | Finding |
|---|---|
| Row | [9 in the candidate list](../../protocols/candidate_sources.md#deaths). |
| Source | [CDC WONDER multiple cause of death](../../protocols/candidate_sources.md#deaths). The [CDC mortality record][old09] names the National Center for Health Statistics as producer. |
| Official pages | [Multiple cause of death index][index], [data-use restrictions][agreement], [API help][api] and [CDC materials guidance][materials]. The [first ledger](requests.json) gives all discovery addresses. The [second ledger](requests-q002.json) records the direct policy and documentation checks under Q-002. |
| Routes | **Web form:** the [CDC distribution record][old06] points to the multiple cause of death query tool. **API:** the [separate API record][api-record] points to service help. Its description of county-level *databases* does not say that the API releases county-level *results*. County export by form only is a [candidate lead](../../protocols/candidate_sources.md#deaths), not a verified API test. **Bulk file:** a [2022 mortality record file][bulk] is not documented there as an export of the county query table. No equivalent bulk route verified. |
| Barrier | **Consent to terms** is the [candidate lead](../../protocols/candidate_sources.md#deaths) for the form. The [agreement][agreement] and [API instructions][api] could not be read. A manual check of the documentation is needed. No requirement for an account, key, fee or manual *data* download was established by the [route checks](requests-q002.json). |
| Terms files | [Inventory with addresses, UTC times and hashes](#policy-evidence). Three CDC catalog declarations link to the [Open Database License][license]. The replies from the [CDC materials page][materials] and [WONDER agreement][agreement] contain denial notices, not the applicable text. |
| Terms result | **Share-alike** in the [license][license] named by the [two][old06] [historical records][old09] and the [API record][api-record]; see the [exact condition](#license-scope). **Unresolved** for study-period county exports. The [candidate list](../../protocols/candidate_sources.md#deaths) reports other conditions on small counts and downstream use. We could not verify or quote those conditions from the [agreement][agreement]. Not silent, not a pass, and not a ruling that the source is Out. |
| Automated access | The [robots GETs and direct requests](requests-q002.json) each returned HTTP 403. Under [Q-002](../../QUESTIONS.md#q-002-ruled) the robots replies impose no robots rule; the direct page refusals still stand. The [API documentation][api] was not readable. Terms for automated mortality queries are not stated in the [historic catalog descriptions][old09]. No bypass, form submission or API data request was attempted. |
| Attribution wording | Current CDC citation requirements: not verified from the [agreement][agreement]. The [catalog license][license] gives an **example**, not a CDC-prescribed citation: “Contains information from DATABASE NAME, which is made available here under the Open Database License (ODbL).” Its section 4.3 specifies the name and links that replace the placeholders. |
| Test fetch | No data test. Direct GETs for the [agreement, index and API help](requests-q002.json) failed. The terms did not pass for **any** of the [three requested measures](#main-product-and-suggested-extension). No export or data headers were requested. |
| Native geography | County of residence, as distinct from county of occurrence, in the [CDC mortality description][old09]. Total U.S., region and state are also named there. County identifier format and county definition year for each study-period release: not stated in the [available documentation][api-record]. |
| Area covered | Death certificates for U.S. residents in the [historical description][old09]. The state list, inclusion of the District of Columbia, and treatment of each territory are not stated there. Current coverage could not be checked at the [index][index]. |
| Native time step | Year and month **of death** are tabulation fields in the [1999–2009 description][old09]. That record also names day of week, not a weekly time series. Feasible county cross-tabulations by month for each of the three requested measures are not established by the [current route check](requests-q002.json). |
| First and last period | The [API catalog record][api-record] describes county multiple cause of death data since 1999. Two mortality records explicitly end in [2006][old06] and [2009][old09]. These are not end dates for WONDER as a whole. The latest month of death served by the [current databases][index] could not be verified. |
| Collection period held | A [CDC catalog entry][multiple] for the Diabetes State Burden Toolkit cites “Multiple Cause of Death 2021 from CDC WONDER Online Database.” This documents an in-period use, not a tested county export. The [release index][index] was refused. Coverage of January 2017 through December 2025 by database, the in-period releases and the latest release **dated** before January 2017 are unverified. The [older record's][old09] metadata modification date is not a mortality release date. |
| Release schedule | Frequency and lag for these county counts: not stated in the [available mortality record][old09]. A month of death is not a release date. |
| Revisions | [CDC catalog descriptions][provisional] point readers to a provisional multiple cause of death database. They do not say which months in the requested county extracts are provisional or final, or how often those values change. The revision policy for those extracts was not verified at the [index][index]. |
| History kept | Two [historical dataset descriptions][hhs-multiple] remain discoverable. The [CDC index][index] could not be read. Continued online availability of any earlier result, database version or release is not established by a catalog entry. |
| Suppression | The [candidate note](../../protocols/candidate_sources.md#deaths) reports a prohibition on publishing counts of nine or fewer, including on reuse. It is not the source's agreement. The precise small-cell rule, any exceptions, rate reliability rules, and literal export markers are not stated in the [historical description][old09]. The [current text][agreement] could not be verified. No suppressed count was sought, reconstructed or replaced. |
| Definition breaks | The [earlier CDC record][old06] distinguishes three race groups in 1999–2004 from four in 2005–2006. That break predates the study window. In-period changes in race classification, county boundaries, cause groupings and comparability across databases are not stated in the [historical documentation][old09] and could not be verified at the [release index][index]. No releases were joined. |
| Size | Estimated bytes for January 2017–December 2025 and largest result: not stated in the [distribution records][old09]. No permissible county export was available to measure. Neither a [documentation response](requests-q002.json) nor the size of the [2022 record file][bulk] measures these tables. |
| Rate limits | Numeric limits for the mortality form and API: not stated in the [catalog API description][api-record]. The [API help][api] returned HTTP 403. For metadata discovery only, the [CDC][catalog-robots] and [HHS][hhs-robots] robots files each specify “Crawl-delay: 1”. The [federal catalog][federal-robots] specifies “Crawl-Delay: 10”. |
| Needs from Luke | [Q-005](../../QUESTIONS.md#q-005-open): retrieve the public agreement, database-specific notices and route documentation in a browser, including the rules on small counts, reuse, citation and automation. Supply the addresses and retrieval times. No credentials, acceptance or data download requested. |
| Result | **Needs Luke.** The [CDC records][old09] identify a real product. Neither the [direct route checks](requests-q002.json) nor the [catalog license][license] establish a passing county export route for the collection period. |

## Main product and suggested extension

| Product | Evidence checked | Data test outcome |
|---|---|---|
| Main: overdose deaths by drug type | The [historical mortality description][old09] includes underlying and multiple causes, ICD-10 codes, and drug-related causes. The [CDC “drug type” search][drug] returned 23 titles, including national rates by drug type (`95ax-ymtc`). A national rate is not a county count by drug involvement. | Blocked at the [agreement][agreement]. No count, code set or export obtained. |
| Extension: alcohol-induced deaths | The [historical mortality description][old09] names alcohol-related causes. It does not identify a current alcohol-induced-death grouping. The [CDC “alcohol-induced” search][alcohol] returned zero matches. The [HHS search][hhs-alcohol] returned four, none a WONDER county export. | Blocked at the [agreement][agreement]. No query submitted; no equivalence assumed between “related” and “induced.” |
| Extension: suicides | The [historical description][old09] names injury intent. The [CDC suicide search][suicide] returned 20 titles. One county product (`psx4-wq38`) reports suicide counts by year and trailing twelve months. It is a separate publication, not the WONDER query tool. | Blocked at the [agreement][agreement]. No suicide definition selected; no other product substituted. |

## License scope

The [1999–2006 record][old06], [1999–2009 record][old09] and [web service record][api-record] all set `license` to `https://opendatacommons.org/licenses/odbl/1.0/`. Section 4.4(a) of the [linked license][license] reads:

> Any Derivative Database that You Publicly Use must be only under the terms of:
>
> i. This License;
>
> ii. A later version of this License similar in spirit to this License; or
>
> iii. A compatible license.

For public conveyance, section 4.2(c) says: “Keep intact any copyright or Database Right notices and notices that refer to this License.” For content rights, the [preamble][license] distinguishes the database from the contents individually. [Q-005](../../QUESTIONS.md#q-005-open) refers the scope and current restrictions to Luke. A license field on an old catalog record cannot stand in for the agreement presented to someone exporting county results today.

## Policy evidence

The [earlier requests](requests.json) include 44 replies. The [six later requests](requests-q002.json) used the User-Agent in [Q-002](../../QUESTIONS.md#q-002-ruled). Only robots were requested at the National Library of Medicine hosts. The HTTP 403 bodies are preserved refusals. They do not contain the requested policies.

| Exact address | UTC | HTTP | Bytes | Saved body | SHA-256 |
|---|---|---:|---:|---|---|
| <https://www.cdc.gov/robots.txt> | `2026-12-02T23:01:32+00:00` | 403 | 379 | [web-robots.html](evidence/web-robots.html) | `ab4da38537c8fe7cd23ab167b6b87e27f4037e216120116d69f6f52631ca5868` |
| <https://healthdata.gov/robots.txt> | `2026-12-02T23:01:32+00:00` | 200 | 1,745 | [hhs-robots.txt](evidence/hhs-robots.txt) | `89abbe87b9ce8754a6cc60266c07569fe2a108aadf0be29af6fbcd90ee31c8e0` |
| <https://wonder.cdc.gov/robots.txt> | `2026-12-02T23:01:32+00:00` | 403 | 382 | [wonder-robots.html](evidence/wonder-robots.html) | `29567cc3d0941c8af534da5b61faed1ad67b16d5a15c87598e4ebd90e09b0b68` |
| <https://data.cdc.gov/robots.txt> | `2026-12-02T23:01:33+00:00` | 200 | 1,743 | [catalog-robots.txt](evidence/catalog-robots.txt) | `934839c9662d4a494493659112786f936b7b342af35f3f7036977aa79c41803e` |
| <https://catalog.data.gov/robots.txt> | `2026-12-02T23:01:33+00:00` | 200 | 157 | [federal-robots.txt](evidence/federal-robots.txt) | `8c5ed3bd234a802efe10349b17749c514dd58315d5b7c1a8197cd589af93517d` |
| <https://opendatacommons.org/robots.txt> | `2026-12-02T23:02:56+00:00` | 200 | 1,248 | [odc-robots.txt](evidence/odc-robots.txt) | `8fa3036c68bfcbd32365f6225d24333264093b7cd38d306e106b4dbdc934fd5b` |
| <https://opendatacommons.org/licenses/odbl/odbl-10.txt> | `2026-12-02T23:06:14+00:00` | 200 | 25,278 | [odc-plain.txt](evidence/odc-plain.txt) | `607680718977f6f6c9607972afd98f208573f19251315ed1362a8589b51beaf5` |
| <https://catalog.data.gov/harvest_record/b1492b63-50a5-4c22-b1dc-7f7e375b6123/raw> | `2026-12-02T23:06:24+00:00` | 200 | 2,400 | [federal-record06-statement.txt](evidence/federal-record06-statement.txt) | `31fa3a1ec722b6424719390b1d0dab30da7968822cff719f32caa43ae6c472cd` |
| <https://catalog.data.gov/harvest_record/b84980f2-2d6d-4e2a-be77-a4a0081fa5e0/raw> | `2026-12-02T23:06:34+00:00` | 200 | 2,360 | [federal-record09-statement.txt](evidence/federal-record09-statement.txt) | `10fcd296eb0bd872a4557c36a978c22c50495ce9d3d81965cdf19939a53669b5` |
| <https://catalog.data.gov/harvest_record/e7e469e8-27c9-4601-be4f-526f8128b78d/raw> | `2026-12-02T23:06:45+00:00` | 200 | 2,496 | [federal-api-notice-statement.txt](evidence/federal-api-notice-statement.txt) | `45cb200585e4065eb4ab46900336f965ca2aff5b4a5f52e94050e40e3f1ed7fa` |
| <https://www.ncbi.nlm.nih.gov/robots.txt> | `2026-12-02T23:07:00+00:00` | 200 | 10,819 | [books-robots.txt](evidence/books-robots.txt) | `22843ad179efc5f6f6f71f5fd4f05dd49312274d906741227d354f32b56f42f0` |
| <https://eutils.ncbi.nlm.nih.gov/robots.txt> | `2026-12-02T23:07:01+00:00` | 200 | 178 | [literature-robots.txt](evidence/literature-robots.txt) | `ead5515bac4e17bafb45312b93ca74f15ea098086a1c678f42a8319f3b369ac8` |
| <https://wonder.cdc.gov/robots.txt> | `2026-12-02T23:51:21+00:00` | 403 | 380 | [q002-wonder-robots.html](evidence/q002-wonder-robots.html) | `194d22f77e08f8b9fa226ca79650b64a098c09e4dc6bba33cf50b90bf1f5bc2c` |
| <https://www.cdc.gov/robots.txt> | `2026-12-02T23:51:22+00:00` | 403 | 379 | [q002-web-robots.html](evidence/q002-web-robots.html) | `c581649c15e6c0af4f6063a9fabde75c79f0b1897687143227a46ecf6be32d5d` |
| <https://wonder.cdc.gov/datause.html> | `2026-12-02T23:51:23+00:00` | 403 | 382 | [q002-wonder-terms.html](evidence/q002-wonder-terms.html) | `d8343b14baf4007d108fa3c55b849e5997a3ec0aeb48e53557e92e1eec8660f4` |
| <https://www.cdc.gov/other/agencymaterials.html> | `2026-12-02T23:51:27+00:00` | 403 | 399 | [q002-cdc-materials.html](evidence/q002-cdc-materials.html) | `66db0a1c647b22b7b7e9ee3476c8a34849f17d23c479889a2edb2e835a60c1a1` |

To repeat the documentation check, run `python3 access_test/row_09/probe.py wonder-robots --run-directory /tmp/wonder-review` with a new directory. Inspect the reply. Use the same directory and `wonder-terms` for the agreement if permitted. The [probe](probe.py) requests only the public documentation named in [resources.json](resources.json). It cannot request mortality data.

[index]: https://wonder.cdc.gov/mcd.html
[agreement]: https://wonder.cdc.gov/datause.html
[api]: https://wonder.cdc.gov/wonder/help/WONDER-API.html
[api-record]: https://catalog.data.gov/harvest_record/e7e469e8-27c9-4601-be4f-526f8128b78d/raw
[materials]: https://www.cdc.gov/other/agencymaterials.html
[old06]: https://catalog.data.gov/harvest_record/b1492b63-50a5-4c22-b1dc-7f7e375b6123/raw
[old09]: https://catalog.data.gov/harvest_record/b84980f2-2d6d-4e2a-be77-a4a0081fa5e0/raw
[license]: https://opendatacommons.org/licenses/odbl/odbl-10.txt
[multiple]: https://data.cdc.gov/api/catalog/v1?search_context=data.cdc.gov&q=%22Multiple+Cause+of+Death%22&limit=100
[drug]: https://data.cdc.gov/api/catalog/v1?search_context=data.cdc.gov&q=%22drug+type%22&limit=100
[alcohol]: https://data.cdc.gov/api/catalog/v1?search_context=data.cdc.gov&q=%22alcohol-induced%22&limit=100
[suicide]: https://data.cdc.gov/api/catalog/v1?search_context=data.cdc.gov&q=%22suicide%22&limit=100
[hhs-alcohol]: https://healthdata.gov/api/catalog/v1?search_context=healthdata.gov&q=%22alcohol-induced%22&limit=100
[hhs-multiple]: https://healthdata.gov/api/catalog/v1?search_context=healthdata.gov&q=%22Multiple+Cause+of+Death%22&limit=100
[provisional]: https://data.cdc.gov/api/catalog/v1?search_context=data.cdc.gov&q=%22wonder.cdc.gov%2Fmcd%22&limit=100
[bulk]: https://catalog.data.gov/dataset/mort2022us
[catalog-robots]: https://data.cdc.gov/robots.txt
[hhs-robots]: https://healthdata.gov/robots.txt
[federal-robots]: https://catalog.data.gov/robots.txt
