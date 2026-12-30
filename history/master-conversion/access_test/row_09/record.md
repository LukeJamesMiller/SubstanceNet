# CDC WONDER multiple cause of death

**Ready on the external browser route.** Three original [CDC WONDER county exports](#external-browser-test) passed validation under [Q-010](../../QUESTIONS.md#q-010-ruled). The [droplet form checks](#county-form-tests-after-authorization) still show HTTP 403 before consent. Browser success for one county-year establishes neither unattended access nor complete coverage. [Q-005](../../QUESTIONS.md#q-005-ruled) governs use and public redistribution.

| Field | Finding |
|---|---|
| Row | [9 in the candidate list](../../protocols/candidate_sources.md#deaths). |
| Source | [CDC WONDER multiple cause of death](../../protocols/candidate_sources.md#deaths). The [CDC mortality record][old09] names the National Center for Health Statistics as producer. |
| Official pages | [Multiple cause of death index][index], [data-use restrictions][agreement], [mortality help][help], [provisional database page][provisional-entry], [API help][api] and [CDC materials guidance][materials]. The [first ledger](requests.json) gives the discovery addresses. The [second](requests-q002.json) and [third](requests-q005.json) record the direct checks, including the form addresses. The [external browser evidence](#external-browser-test) covers the [final database entry][expanded-entry], [public form][form157], [index][index] and [general restrictions][agreement]. |
| Routes | **Web form:** the [CDC distribution record][old06] lists the query tool at the [multiple cause of death index][index]. Three external browser exports from [D157][form157] succeeded. On the droplet, tested three [database entry addresses](#county-form-tests-after-authorization). **API:** the [API record][api-record] describes county-level databases. That description does not establish that the API returns county results. The [API help][api] was refused. **Bulk file:** the [2022 mortality record file][bulk] is not documented there as an export of the county query table. Neither was used in place of the authorized form. |
| Barrier | **Consent to terms.** The [CDC database entry][expanded-entry] required agreement. The [browser provenance](q010_browser_20261203/provenance.json) records a successful agreement click followed by three downloads in an external browser. No sign-in or credential. The droplet’s [entry requests](requests-q005.json) were refused before consent. Manual interaction is the tested method, not an established CDC prohibition on automation. |
| Terms files | [Browser policy captures, addresses, times and hashes](#browser-policy-evidence). The [rendered agreement](q010_browser_20261203/data_use_agreement.txt) is the text captured before consent at the [CDC database entry][expanded-entry]. The [droplet policy inventory](#policy-evidence) and [later 403 replies](#county-form-tests-after-authorization) remain separate. No acceptance occurred on the droplet. |
| Terms result | **Other conditions on use and publication; approved under [Q-005](../../QUESTIONS.md#q-005-ruled).** At the [CDC database entry][expanded-entry]: “Use these data for health statistical reporting and analysis only.” Follow the full [rendered agreement](q010_browser_20261203/data_use_agreement.txt) and [general restrictions][agreement]. Do not reconstruct or disclose suppressed counts. Do not infer a share-alike requirement for the exports from the [historical catalog declarations](#license-scope). |
| Automated access | The [WONDER robots request](requests-q005.json) returned HTTP 403. Under [Q-002](../../QUESTIONS.md#q-002-ruled) this sets no robots rule for the probe. It does not override the form refusals. Under [Q-005](../../QUESTIONS.md#q-005-ruled) the robots AI-training language is not a bar to using released data for health statistical analysis, forecasting or machine-learning research. The droplet did not receive that language or any form-specific automation rules. The droplet did not try another identity, request API data or submit a form. |
| Attribution wording | Each of the [three original exports](#external-browser-test) from the [public form][form157] includes its own suggested citation and query date. The [wording below](#export-citation) is from the heroin-involved overdose export. Keep the corresponding citation, footnotes, caveats, suppression and reliability flags with each result under [Q-005](../../QUESTIONS.md#q-005-ruled). No endorsement by CDC or NCHS is implied. |
| Test fetch | The [external browser downloads](#external-browser-test) returned three TSV files from the [public form][form157]. One Los Angeles County observation for 2019 in each. The handoff does not state the HTTP status. The [droplet GETs](#county-form-tests-after-authorization) did not return a query form or mortality data. |
| Native geography | County of residence, grouped by county and year. The [public form][form157] returned the five-character County Code `06037` for Los Angeles County, California in all [three original exports](#external-browser-test). County-definition vintage: not stated. The [current index][index] also describes county of occurrence for provisional mortality; this test did not use it. |
| Area covered | The [CDC database entry][expanded-entry] describes “all U.S. counties” and death certificates for U.S. residents. The [index][index] describes national, state and county results. Separate inclusion lists for states, the District of Columbia and territories: not stated on those pages. Only one California county was tested. |
| Native time step | Year and month of death are fields in both final databases on the [current index][index]. The provisional database also lists week of death. The [three original exports](#external-browser-test) are annual. Monthly county cross-tabulations were not tested. |
| First and last period | The [index][index] lists 1999–2020 and 2018–2024 as current final databases and “2018 - Last Week” as provisional. The last exact week is not stated there. See the [browser release inventory](#release-evidence); only 2019 was returned in a test. |
| Collection period held | The [index][index] documents a final database covering 2017–2020, a second final database covering 2018–2024 and provisional data spanning 2018 through last week, including 2025. Only one county in 2019 was queried. The [browser release inventory](#release-evidence) distinguishes overlap from measured coverage. A dated pre-2017 release inventory is not stated. No release preference was chosen. |
| Release schedule | The [index][index] labels the provisional series “2018 - Last Week”; the exact publication frequency and lag for final and provisional county results are not stated there. The [2019 test citation](#export-citation) names a 2026 release, not a schedule. |
| Revisions | Two current final databases and one provisional database appear on the [index][index]. Caveat 4 in the [three original exports](#external-browser-test) from the [public form][form157] documents post-closure cause updates for over 900 North Carolina certificates for 2023. CDC says: “These deaths will not be updated on the final mortality datasets.” Keep the caveat, not an adjustment. The provisional revision schedule is not stated. |
| History kept | The [index][index] lists the two current final databases and two archive final databases for 1999–2004 and 2005–2006. It does not promise to retain every past release or provisional vintage. Archive access was not tested. |
| Suppression | The [CDC database entry][expanded-entry] says: “Do not present or publish death counts of 9 or fewer or death rates based on counts of nine or fewer (in figures, graphs, maps, tables, etc.).” Apply the [general policy][agreement] on reuse. All three [observations](#external-browser-test) were unsuppressed with no unreliable-rate flag. Show Suppressed was true; Show Zero Values was false. The literal suppression and reliability markers are not demonstrated. Do not equate absence with zero. |
| Definition breaks | The [index][index] distinguishes bridged race (4 groups; 1999–2020) from single race (6, 15 or 31 groups; 2018–2024). The series overlap in 2018–2020. The [three original exports](#external-browser-test) from the [public form][form157] describe changing population bases: April 2010 Census through Vintage 2020, Blended Base in 2021, Modified Blended Base in 2022–2024. The overdose export also points to ICD-10 changes; specific in-period code changes are not stated there. |
| Size | The [three original exports](#external-browser-test) from the [public form][form157] total 16,408 bytes. Largest test file: 5,723 bytes. The form includes totals and query-specific text in each file. Neither the whole-period size nor the largest possible result is stated. These three sizes do not measure a national collection. |
| Rate limits | Numeric limits for the mortality form and API: not stated in the [catalog API description][api-record]. The [API help][api] returned HTTP 403. For metadata discovery only, the [CDC][catalog-robots] and [HHS][hhs-robots] robots files each specify “Crawl-delay: 1”. The [federal catalog][federal-robots] specifies “Crawl-Delay: 10”. |
| Needs from Luke | None for the access test. [Q-010](../../QUESTIONS.md#q-010-ruled) accepts the supplied browser evidence under [Q-005](../../QUESTIONS.md#q-005-ruled). No additional manual export, credential or approval is requested. See the [technical tasks](#remaining-technical-work). |
| Result | **Ready.** The [public county form][form157] worked in an external browser for the main product and both extension measures. [Q-010](../../QUESTIONS.md#q-010-ruled) is satisfied. The [droplet failure](#county-form-tests-after-authorization) remains; no automated collection route has been demonstrated. |

## Main product and suggested extension

The table records the initial droplet attempts only. See the [external browser test](#external-browser-test) for the three successful exports.

| Product | Evidence checked | Data test outcome |
|---|---|---|
| Main: overdose deaths by drug type | The [historical mortality description][old09] includes underlying and multiple causes, ICD-10 codes, and drug-related causes. The [CDC “drug type” search][drug] returned 23 titles, including national rates by drug type (`95ax-ymtc`). A national rate is not a county count by drug involvement. | [Form entries](requests-q005.json) refused before a drug type could be selected. No count or export obtained. |
| Extension: alcohol-induced deaths | The [historical mortality description][old09] names alcohol-related causes. It does not identify a current alcohol-induced-death grouping. The [CDC “alcohol-induced” search][alcohol] returned zero matches. The [HHS search][hhs-alcohol] returned four, none a WONDER county export. | [Form entries](requests-q005.json) refused before the cause menu. No query submitted; no equivalence assumed between “related” and “induced.” |
| Extension: suicides | The [historical description][old09] names injury intent. The [CDC suicide search][suicide] returned 20 titles. One county product (`psx4-wq38`) reports suicide counts by year and trailing twelve months. It is a separate publication, not the WONDER query tool. | [Form entries](requests-q005.json) refused before cause selection. No suicide query submitted or other product substituted. |

## External browser test

[Q-010](../../QUESTIONS.md#q-010-ruled) accepts the supplied original exports under [Q-005](../../QUESTIONS.md#q-005-ruled). The external browser opened the [CDC database entry][expanded-entry], accepted its terms, grouped by county of residence and year, then used Export → TSV → Download on the [public form][form157]. All population groups remained combined. The [browser provenance](q010_browser_20261203/provenance.json) records the groupings, all selectors, query submission times, observation times and download completion times. HTTP response codes are not stated in the handoff. This was not a new request by the droplet.

| Product and cause selection on the [public form][form157] | Published deaths | Download completed (UTC) | Original TSV | Bytes | SHA-256 |
|---|---:|---|---|---:|---|
| Main: drug poisoning, categories D1–D4 (`X40–X44`, `X60–X64`, `X85`, `Y10–Y14`), with multiple cause `T40.1` (heroin) | 237 | `2026-12-03T00:27:23.752Z` | [heroin_overdose_los_angeles_2019.tsv](q010_browser_20261203/heroin_overdose_los_angeles_2019.tsv) | 5,723 | `5bcfaade0f4cdecdc2514d932a7cfd7bf099c9820b04eb3eb0ec0aee619c8462` |
| Extension: published Alcohol-induced causes category `A`; heroin filter cleared | 1261 | `2026-12-03T00:28:12.628Z` | [alcohol_induced_los_angeles_2019.tsv](q010_browser_20261203/alcohol_induced_los_angeles_2019.tsv) | 5,367 | `fb5f620e486de2f8951832b78739b36ea4b4b64b3667e028a113bd6d8efb772c` |
| Extension: Injury Intent: Suicide, value `2`; all mechanisms; drug/alcohol filter cleared | 865 | `2026-12-03T00:28:58.963Z` | [suicide_los_angeles_2019.tsv](q010_browser_20261203/suicide_los_angeles_2019.tsv) | 5,318 | `63a78c17d86b0ecc237fc82d538861e3bda1eb5c5162d3eaec35828e758ed593` |

Each export contains one ten-column observation for Los Angeles County, California (`06037`), year of death 2019, and two rows marked `Total`. Those total rows repeat measures; they are not additional county-year observations. Both totals and the full text after the data block remain in each original. The heroin count is for heroin-involved overdose, not overdose from all drugs. The county, year and drug type are test inputs, not construction decisions. The [hash manifest](q010_browser_20261203/SHA256SUMS.txt) covers the original TSV files, page captures, provenance and [handoff report](q010_browser_20261203/REPORT.md). Run `python3 -m access_test.row_09.validate_q010` from the repository root to repeat the offline checks.

### Export citation

The [heroin-involved overdose export](q010_browser_20261203/heroin_overdose_los_angeles_2019.tsv) from the [public form][form157] gives the following suggested citation. Line wrapping is removed here; each original retains its own query date and caveats.

> Centers for Disease Control and Prevention, National Center for Health Statistics. National Vital Statistics System, Mortality 2018-2024 on CDC WONDER Online Database, released in 2026. Data are from the Multiple Cause of Death Files, 2018-2024, as compiled from data provided by the 57 vital statistics jurisdictions through the Vital Statistics Cooperative Program. Accessed at http://wonder.cdc.gov/mcd-icd10-expanded.html on Dec 3, 2026 12:27:07 AM

### Browser policy evidence

| Public address | Time recorded (UTC) | Rendered text | Bytes | SHA-256 |
|---|---|---|---:|---|
| <https://wonder.cdc.gov/mcd-icd10-expanded.html> | `2026-12-03T00:24:23.979Z` (click initiated; text captured before click) | [rendered agreement](q010_browser_20261203/data_use_agreement.txt) | 3,662 | `3753effe87ab219e4ce79fc2e75870c56dc92845cd0ec5d2c6fb78e8be14738a` |
| <https://wonder.cdc.gov/mcd.html> | `2026-12-03T00:30:03.614Z` (page observed) | [mortality_index_page.txt](q010_browser_20261203/mortality_index_page.txt) | 3,918 | `1e129db96754765f8d223cbb17e426b103b906d2c3da1d3d30a5f9706e6fa882` |
| <https://wonder.cdc.gov/datause.html> | `2026-12-03T00:30:09.136Z` (page observed) | [public_datause_page.txt](q010_browser_20261203/public_datause_page.txt) | 3,422 | `36f013790f023d416d4657094ccde9def0f4ee9f6430d2606d0e878cd914070d` |

The [browser provenance](q010_browser_20261203/provenance.json) reports that the form opened after agreement. The general restrictions and index captures above were refreshed **after** the downloads. They are not the pre-click agreement. Neither the general nor dataset-specific rendered text states a form automation policy. See [policy evidence](#policy-evidence) for the droplet’s robots replies. [Q-005](../../QUESTIONS.md#q-005-ruled) authorizes the use under the CDC conditions; browser access adds evidence, not permission.

### Remaining technical work

The [three refused entries](#county-form-tests-after-authorization) did not establish unattended access. At the next technical route check, retry the public entry and inspect the returned form under the applicable robots and data-use rules. Do not substitute an unverified county API. If selected, check actual county and period coverage by release before claiming coverage for 2017–2025. Preserve final/provisional status and all published notices. The [browser test](#external-browser-test) neither exercised suppressed cells nor established the treatment of missing cells. Do not use additional queries to infer suppressed counts. No repeat owner export is needed.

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

| Earlier droplet evidence | Coverage supported by the source | Status supported by the source |
|---|---|---|
| [Historical CDC record through 2006][old06] | Two datasets: 1999–2004 and 2005–2006. Both precede the collection period. | Final/provisional not stated. |
| [Historical CDC record through 2009][old09] | 1999–2009. Not evidence of a file released in 2016. | Final/provisional not stated. |
| [CDC citation to a 2021 WONDER table][multiple] | 2021 is cited. No first or last period for the underlying release is given there. | Final/provisional not stated. |
| [Provisional database page][provisional-entry] | A [CDC catalog referral][provisional] identifies this database. Its entry page returned 403. The first and last dates and the cutoff for incomplete reporting were not available. | Identified as provisional, not verified for a specific county cell. |
| [D77][form77], [D157][form157], [D176][form176] | HTTP 403 at each entry. No release title or period label was returned. | Not verified for any of the three entries. |

The [index captured in the external browser](q010_browser_20261203/mortality_index_page.txt) adds the following release labels. These are documented periods, not county tests for every year. The [provenance](q010_browser_20261203/provenance.json) records the public entry addresses.

| CDC database | Status on the [mortality index][index] | In-scope years documented | Returned in this test |
|---|---|---|---|
| [1999–2020, bridged race](https://wonder.cdc.gov/mcd-icd10.html) | Current final | 2017–2020 | None |
| [2018–2024, single race][expanded-entry] | Current final | 2018–2024 | One county in 2019, all three measures |
| [2018–Last Week, single race][provisional-entry] | Provisional | 2018–2025 | None |

CDC also lists final archives for 1999–2004 and 2005–2006. The [index][index] does not date a complete history of publication. No query tested the provisional cutoff or the availability of each county and cause within the listed years.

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
[expanded-entry]: https://wonder.cdc.gov/mcd-icd10-expanded.html

## Publication ruling during collection

Under Q-039, publish unchanged CDC WONDER originals with explicitly released zero counts. The general agreement says “nine or fewer”; Luke interprets this in light of the May 2023 dataset-specific policy suppressing counts of one through nine. This is an owner interpretation, not a separate CDC clarification or waiver. Preserve source suppression, reliability flags, citations and caveats. Never infer zero from a blank, missing row or suppression marker or reconstruct suppressed values.

Documentation cited in the ruling: [D176](https://wonder.cdc.gov/wonder/help/mcd-provisional.html), [D77](https://wonder.cdc.gov/wonder/help/mcd.html), [FAQ](https://wonder.cdc.gov/wonder/help/faq.html), [general agreement](https://wonder.cdc.gov/datause.html).
