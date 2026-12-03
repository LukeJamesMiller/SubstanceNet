# CDC WONDER multiple cause of death

**Needs Luke for a browser test, not for permission.** [Q-005](../../QUESTIONS.md#q-005-ruled) authorizes the three county tests and public redistribution subject to CDC's conditions. The [post-authorization requests](requests-q005.json) reached neither an agreement nor a form: all eight returned HTTP 403. No county query was submitted. [Q-010](../../QUESTIONS.md#q-010-open) gives the manual steps. Under [Luke’s override](../../OVERRIDES.md), the unread documentation is a gap, not a barrier to approval. The technical barrier is the refusal at the form itself.

| Field | Finding |
|---|---|
| Row | [9 in the candidate list](../../protocols/candidate_sources.md#deaths). |
| Source | [CDC WONDER multiple cause of death](../../protocols/candidate_sources.md#deaths). The [CDC mortality record][old09] names the National Center for Health Statistics as producer. |
| Official pages | [Multiple cause of death index][index], [data-use restrictions][agreement], [mortality help][help], [provisional database page][provisional-entry], [API help][api] and [CDC materials guidance][materials]. The [first ledger](requests.json) gives the discovery addresses. The [second](requests-q002.json) and [third](requests-q005.json) record the direct checks, including the form addresses. |
| Routes | **Web form:** the [CDC distribution record][old06] lists the query tool at the [multiple cause of death index][index]. Tested three [database entry addresses](#county-form-tests-after-authorization). **API:** the [API record][api-record] describes county-level databases. That description does not establish that the API returns county results. The [API help][api] was refused. **Bulk file:** the [2022 mortality record file][bulk] is not documented there as an export of the county query table. Neither was used in place of the authorized form. |
| Barrier | **Consent to terms** on the [web form][index] is authorized by [Q-005](../../QUESTIONS.md#q-005-ruled). The [form addresses](requests-q005.json) returned HTTP 403 before consent. **Download by hand** is proposed under [Q-010](../../QUESTIONS.md#q-010-open), not established as a CDC requirement. No credential, payment or sign-in was requested. |
| Terms files | [Earlier policy inventory](#policy-evidence) and [new replies with addresses, times and hashes](#county-form-tests-after-authorization). The [three catalog declarations](#license-scope) link to a license. The replies from the [CDC materials page][materials], [WONDER agreement][agreement] and [form entries](requests-q005.json) are refusals, not the terms accepted by a user. No agreement was accepted or saved as such. |
| Terms result | **Other conditions on use and publication; authorized under [Q-005](../../QUESTIONS.md#q-005-ruled).** Preserve suppression and reliability flags, citations, footnotes and caveats. Do not reconstruct or disclose suppressed counts. The [agreement][agreement] returned 403, so its exact current wording could not be quoted. The [share-alike license](#license-scope) named in the old catalog records does not establish a share-alike requirement for these exports. |
| Automated access | The [WONDER robots request](requests-q005.json) returned HTTP 403. Under [Q-002](../../QUESTIONS.md#q-002-ruled) this sets no robots rule for the probe. It does not override the form refusals. Under [Q-005](../../QUESTIONS.md#q-005-ruled) the robots AI-training language is not a bar to using released data for health statistical analysis, forecasting or machine-learning research. The droplet did not receive that language or any form-specific automation rules. No alternative identity, API data request or form submission was used. |
| Attribution wording | [Q-005](../../QUESTIONS.md#q-005-ruled) requires preserving CDC's citations, footnotes and caveats. No export or [current CDC agreement][agreement] was available from which to quote the citation. The [historical catalog license][license] is not a source of wording for a current CDC county export. |
| Test fetch | Zero county exports. The [form entry checks](#county-form-tests-after-authorization) used GET before any query. All three entries returned 403 HTML. No consent button was reached or clicked. No data POST was sent for [any of the three measures](#main-product-and-suggested-extension). There is no mortality response or data-file header. |
| Native geography | County of residence, as distinct from county of occurrence, in the [CDC mortality description][old09]. Total U.S., region and state are also named there. County identifier format and county definition year for each study-period release: not stated in the [available documentation][api-record]. |
| Area covered | Death certificates for U.S. residents in the [historical description][old09]. The state list, inclusion of the District of Columbia, and treatment of each territory are not stated there. Current coverage could not be checked at the [index][index]. |
| Native time step | Year and month **of death** are tabulation fields in the [1999–2009 description][old09]. That record also names day of week, not a weekly time series. Feasible county cross-tabulations by month for each of the three requested measures are not established by the [current route check](requests-q005.json). |
| First and last period | The [API catalog record][api-record] describes county multiple cause of death data since 1999. Two mortality records explicitly end in [2006][old06] and [2009][old09]. These are not end dates for WONDER as a whole. The latest month of death served by the [current databases][index] could not be verified. |
| Collection period held | A [CDC catalog entry][multiple] for the Diabetes State Burden Toolkit cites “Multiple Cause of Death 2021 from CDC WONDER Online Database.” This documents an in-period use, not a tested county export. The [release index][index] was refused. Coverage of January 2017 through December 2025 by database, the in-period releases and the latest release **dated** before January 2017 are unverified. The [older record's][old09] metadata modification date is not a mortality release date. |
| Release schedule | Frequency and lag for these county counts: not stated in the [available mortality record][old09]. A month of death is not a release date. |
| Revisions | [CDC catalog descriptions][provisional] link to the [provisional database page][provisional-entry]. They do not give the coverage of a current county export. Release-specific coverage and final/provisional status are recorded [below](#release-evidence); an unavailable status is not “final.” Revision frequency: not stated in the [available description][old09]. |
| History kept | Two [historical dataset descriptions][hhs-multiple] remain discoverable. The [CDC index][index] could not be read. Continued online availability of any earlier result, database version or release is not established by a catalog entry. |
| Suppression | The [candidate note](../../protocols/candidate_sources.md#deaths) reports a prohibition on publishing counts of nine or fewer, including on reuse. It is not the source's agreement. The precise small-cell rule, any exceptions, rate reliability rules, and literal export markers are not stated in the [historical description][old09]. The [current text][agreement] could not be verified. No suppressed count was sought, reconstructed or replaced. |
| Definition breaks | The [earlier CDC record][old06] distinguishes three race groups in 1999–2004 from four in 2005–2006. That break predates the study window. In-period changes in race classification, county boundaries, cause groupings and comparability across databases are not stated in the [historical documentation][old09] and could not be verified at the [release index][index]. No releases were joined. |
| Size | Estimated bytes for January 2017–December 2025 and largest result: not stated in the [distribution records][old09]. No county export could be measured. Neither a [form refusal](requests-q005.json) nor the size of the [2022 record file][bulk] measures these tables. |
| Rate limits | Numeric limits for the mortality form and API: not stated in the [catalog API description][api-record]. The [API help][api] returned HTTP 403. For metadata discovery only, the [CDC][catalog-robots] and [HHS][hhs-robots] robots files each specify “Crawl-delay: 1”. The [federal catalog][federal-robots] specifies “Crawl-Delay: 10”. |
| Needs from Luke | [Q-010](../../QUESTIONS.md#q-010-open): make one browser test for each measure, or leave the exports unverified. The question lists the public pages, exact steps and notices to retain. No credential is needed. [Q-005](../../QUESTIONS.md#q-005-ruled) settled use and redistribution. |
| Result | **Needs Luke.** An official [query tool][old06] exists. The [technical tests](requests-q005.json) could not open it from the droplet. A [browser test](../../QUESTIONS.md#q-010-open), not another license ruling, could establish what it returns. |

## Main product and suggested extension

| Product | Evidence checked | Data test outcome |
|---|---|---|
| Main: overdose deaths by drug type | The [historical mortality description][old09] includes underlying and multiple causes, ICD-10 codes, and drug-related causes. The [CDC “drug type” search][drug] returned 23 titles, including national rates by drug type (`95ax-ymtc`). A national rate is not a county count by drug involvement. | [Form entries](requests-q005.json) refused before a drug type could be selected. No count or export obtained. |
| Extension: alcohol-induced deaths | The [historical mortality description][old09] names alcohol-related causes. It does not identify a current alcohol-induced-death grouping. The [CDC “alcohol-induced” search][alcohol] returned zero matches. The [HHS search][hhs-alcohol] returned four, none a WONDER county export. | [Form entries](requests-q005.json) refused before the cause menu. No query submitted; no equivalence assumed between “related” and “induced.” |
| Extension: suicides | The [historical description][old09] names injury intent. The [CDC suicide search][suicide] returned 20 titles. One county product (`psx4-wq38`) reports suicide counts by year and trailing twelve months. It is a separate publication, not the WONDER query tool. | [Form entries](requests-q005.json) refused before cause selection. No suicide query submitted or other product substituted. |

## County form tests after authorization

The [request log](requests-q005.json) records eight GETs with the User-Agent in [Q-002](../../QUESTIONS.md#q-002-ruled). Three were direct attempts to open database entry pages, not requests for three different causes. The first step for each cause is the same: open a database, read and accept its conditions, then choose the county, period and causes. Not one of the three entries returned the form. The droplet did not send undocumented query parameters, open an API session or click through an unseen agreement.

| Exact address | UTC | HTTP | HTML bytes | Saved reply | SHA-256 of reply |
|---|---|---:|---:|---|---|
| <https://wonder.cdc.gov/robots.txt> | `2026-12-03T00:19:16+00:00` | 403 | 382 | [q005-wonder-robots.html](evidence/q005-wonder-robots.html) | `b3cc2f423c902d5f0cdede438cb5b6d56c8981eec612f9792ca0182d5b1de53b` |
| <https://wonder.cdc.gov/datause.html> | `2026-12-03T00:19:22+00:00` | 403 | 384 | [q005-wonder-terms.html](evidence/q005-wonder-terms.html) | `f783ac336d3ce0543a22bad36e8a8a8c36087d28ef32313ccbb7d93c4a7c3011` |
| <https://wonder.cdc.gov/mcd.html> | `2026-12-03T00:19:24+00:00` | 403 | 380 | [Request metadata only](requests-q005.json) | `942ee397eb57f8124f8a81f1fb7e5f51940e6934461f097652771c9ab195577e` |
| <https://wonder.cdc.gov/wonder/help/mcd.html> | `2026-12-03T00:19:25+00:00` | 403 | 400 | [Request metadata only](requests-q005.json) | `97fb6ae29aa806b121dc3d0522a053e0aeea308d1ce282ccbcf028ed0d6a3591` |
| <https://wonder.cdc.gov/controller/datarequest/D77> | `2026-12-03T00:19:26+00:00` | 403 | 402 | [q005-form-d77.html](evidence/q005-form-d77.html) | `1ab40a549bf581af3446f891661912bdc0e0a47f9998f954d3f4fac9a0e06fea` |
| <https://wonder.cdc.gov/controller/datarequest/D157> | `2026-12-03T00:19:27+00:00` | 403 | 403 | [q005-form-d157.html](evidence/q005-form-d157.html) | `61f6698bffb8bd154da44d05159a2f56ee39eb243ce372c53416959b9421dcd8` |
| <https://wonder.cdc.gov/controller/datarequest/D176> | `2026-12-03T00:19:28+00:00` | 403 | 403 | [q005-form-d176.html](evidence/q005-form-d176.html) | `fdc66ceb93035a262845ed947ea6674167946304de834dea4dcab151660a3388` |
| <https://wonder.cdc.gov/mcd-icd10-provisional.html> | `2026-12-03T00:20:00+00:00` | 403 | 406 | [Request metadata only](requests-q005.json) | `28cd37b3500914f3ce4902a5f500fa5f2d9372c813c2bcd322764079db37c7eb` |

## Release evidence

| Release or page inspected | Coverage supported by the source | Status supported by the source |
|---|---|---|
| [Historical CDC record through 2006][old06] | Two datasets: 1999–2004 and 2005–2006. Both precede the collection period. | Final/provisional not stated. |
| [Historical CDC record through 2009][old09] | 1999–2009. Not evidence of a file released in 2016. | Final/provisional not stated. |
| [CDC citation to a 2021 WONDER table][multiple] | 2021 is cited. No first or last period for the underlying release is given there. | Final/provisional not stated. |
| [Provisional database page][provisional-entry] | A [CDC catalog referral][provisional] identifies this database. Its entry page returned 403. The first and last dates and the cutoff for incomplete reporting were not available. | Identified as provisional, not verified for a specific county cell. |
| [D77][form77], [D157][form157], [D176][form176] | HTTP 403 at each entry. No release title or period label was returned. | Not verified for any of the three entries. |

This is not an inventory of all study-period releases. The [release index][index] returned 403. [Q-010](../../QUESTIONS.md#q-010-open) asks for the release names, coverage and status that the browser actually shows. No provisional period was counted as a final one.

## License scope

The [1999–2006 record][old06], [1999–2009 record][old09] and [web service record][api-record] all set `license` to `https://opendatacommons.org/licenses/odbl/1.0/`. Section 4.4(a) of the [linked license][license] reads:

> Any Derivative Database that You Publicly Use must be only under the terms of:
>
> i. This License;
>
> ii. A later version of this License similar in spirit to this License; or
>
> iii. A compatible license.

For public conveyance, section 4.2(c) says: “Keep intact any copyright or Database Right notices and notices that refer to this License.” For content rights, the [preamble][license] distinguishes the database from the contents individually. [Q-005](../../QUESTIONS.md#q-005-ruled) directs SubstanceNet to apply CDC’s conditions to current exports, not to infer this license from catalog metadata. A license field on an old catalog record cannot stand in for the agreement presented to someone exporting county results today.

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

To repeat the documentation check, run `python3 access_test/row_09/probe.py wonder-robots --run-directory /tmp/wonder-review` with a new directory. Inspect the reply. If robots permit, use the same directory for `wonder-terms`, `wonder-mcd`, `mcd-help`, `provisional-entry`, `form-d77`, `form-d157` and `form-d176`. Inspect the reply after each request. The [probe](probe.py) opens only the public page and metadata addresses named in [resources.json](resources.json). It cannot request mortality data.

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

[help]: https://wonder.cdc.gov/wonder/help/mcd.html
[provisional-entry]: https://wonder.cdc.gov/mcd-icd10-provisional.html
[form77]: https://wonder.cdc.gov/controller/datarequest/D77
[form157]: https://wonder.cdc.gov/controller/datarequest/D157
[form176]: https://wonder.cdc.gov/controller/datarequest/D176
