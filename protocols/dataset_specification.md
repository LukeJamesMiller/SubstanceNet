# SubstanceNet dataset specification

> **Current phase — December 30, 2026:** The owner reported completion of the private portable master backup. Reader development and bounded actual-master acceptance are the current stage; scientific dataset construction remains separate. The source list, scientific requirements, and applicable source conditions below remain binding. Earlier collection, conversion, and publication procedures are retained historical evidence in the [master-conversion archive](../history/README.md). They do not authorize operational restarts.

This file defines scientific source and dataset-construction requirements. The current master preserves native data for later builders; it does not silently apply county attribution, temporal allocation or other future scientific choices. `protocols/candidate_sources.md` remains part of this specification and is unchanged. [Standing rules](standing_rules.md) provide supporting conventions.

Historical phase sections below retain the original evidence and requirements. Their procedural sequence is historical where later owner directions supersede it.

## 1. Scope

- **Purpose.** SubstanceNet exists to show patterns of drug use across U.S. counties, and possibly to forecast them.
- **Unit.** The unit is the U.S. county. A source may be coarser than the county.
- **Dataset period.** The dataset period is January 2019 to December 2025. The class takes the period as a parameter.
- **Collection period.** The collection period is January 2017 to December 2025. The two extra years supply lagged values for the first months of the dataset period.
- **Sources published at intervals.** For such a source, the collection also takes the latest release dated before January 2017.
- **Whole files.** A file that holds periods outside the collection period stays whole.
- **Late sources.** Some sources will not have published 2025 when the first snapshot is taken. That is expected. Record the last period each source holds.

## 2. Access test

### 2.1 Purpose

The access test finds every route, every barrier, and every data issue before any collection. It ends when Luke fixes the source list.

### 2.2 Input

- The candidate sources are the 61 numbered rows of `protocols/candidate_sources.md`.
- Every note in that file is a lead and not a fact. Verify each one. Record where a note was wrong.
- A row may name more than one product. Write one record for the row and cover each product in it.
- Rows 2, 9, 36, and 46 each name a suggested extension. Test each one, and record it apart from the main product of its row.
- Use the source's own site. A mirror or an archive copy is a different source. If only a mirror holds the data, write a question.

### 2.3 Steps for each source

1. Find the source's own pages and every official route to the data. A route is a bulk file, an API, a web form, or a download by hand.
2. Read and save the terms of use, the license statement, and the robots file. Sort the terms by the terms table in the standing rules.
3. Name the barrier on each route. The barriers are listed in 2.5.
4. Make a test fetch if 2.4 allows it.
5. Gather the facts that 2.5 lists.
6. Write the access record.
7. Write a question for each thing the source needs from Luke.

For every source ([Q-001](../history/master-conversion/QUESTIONS.md#q-001-ruled)):

- When one route passes and needs nothing from Luke, the source is Ready. Record every other route and its terms. Ask about another route only when it holds data that the passing route lacks.
- When a request carries a key or a token, record the name of the environment variable in place of the value. A key in the request address does not block a route.

For every source ([Q-002](../history/master-conversion/QUESTIONS.md#q-002-ruled), replacing the third rule of Q-001):

- Read robots replies under RFC 9309. Follow the rules the host serves. Status 400 through 499, or a reply with no robots rules, means the host sets no robots rule. Status 500 through 599 or a failed connection blocks the host until a later request succeeds. Record every reply.
- Send `SubstanceNet-collector (research dataset; University of Missouri-Kansas City)` as the User-Agent with every request.

For row 2, do not authorize the alternate Census Data API agreement. If a vintage in the collection period exists only through the API, write a new question ([Q-001](../history/master-conversion/QUESTIONS.md#q-001-ruled)).

For row 4, Luke registered at HUD User and accepted the HUD User API Terms of Service ([Q-002](../history/master-conversion/QUESTIONS.md#q-002-ruled)). His registration and acceptance satisfy the owner approval for the HUD-USPS ZIP Code Crosswalk API. Use `HUD_API_TOKEN` from the environment in the Authorization header. Make the smallest ZIP Code-and-quarter test and check quarterly coverage. Luke authorizes use and public redistribution of the returned crosswalk data. Treat the unavailable terms and documentation as documentation gaps; their empty replies do not require browser copies or another permission request. Record the actual API response, available attribution and rate-limit information, and any remaining technical access problems ([Q-006](../history/master-conversion/QUESTIONS.md#q-006-ruled)).

For row 5, test the three national HUD Continuum of Care boundary file links for 2023, 2024 and 2025 that Luke found on the HUD Exchange GIS Tools page ([Q-003](../history/master-conversion/QUESTIONS.md#q-003-ruled)). Luke authorizes access, use and public redistribution of those three archives at the identified addresses ([Q-007](../history/master-conversion/QUESTIONS.md#q-007-ruled)). Record the existing successful header checks and the available source notices. The unavailable HUD Exchange pages are documentation gaps; no further permission or manual page copy is required. Each archive exceeds 10 MB. Keep the access tests header-only. Full downloads belong to the collection phase.

For row 7, request the CDC classification page, the reuse policy, and the 2023 CSV and 2013 workbook named in [Q-004](../history/master-conversion/QUESTIONS.md#q-004-ruled). Luke authorizes download, use and public redistribution of the identified 2013 workbook and 2023 CSV ([Q-008](../history/master-conversion/QUESTIONS.md#q-008-ruled)). Test and validate the two county assignment files. Record their classification years, coverage, citations and release information. The HTTP 403 documentation failures are documentation gaps. No browser copies or further permission are needed before fetching these two files. Do not substitute classes from a health outcome table.

For row 9, accept CDC's data-use terms and test the county web form for overdose deaths by drug type, alcohol-induced deaths and suicides ([Q-005](../history/master-conversion/QUESTIONS.md#q-005-ruled)). Luke authorizes use of released mortality data for health statistical analysis, forecasting and machine-learning research. He interprets the robots.txt AI-training language as applying to website content, not those uses of released data. Public redistribution is authorized subject to CDC's data-use conditions. Preserve suppression and reliability flags, citations, footnotes and caveats. Never reconstruct or disclose suppressed counts. Record each release's coverage and provisional or final status. Do not infer an Open Database License requirement solely from catalog metadata. Report any technical failure in the access record and `STATUS.md` and continue other unblocked work.

For row 9, use the three supplied CDC WONDER exports and their provenance as external browser access-test evidence under Q-005 ([Q-010](../history/master-conversion/QUESTIONS.md#q-010-ruled)). Validate the files and their SHA-256 hashes and register them in the access record. No further owner export is needed for these tests. The county, year and drug type are test inputs only. Retain the droplet HTTP 403 results. Record unattended droplet access and complete 2017–2025 coverage as separate technical tasks, not conclusions of the browser test. Continue other unblocked work.

Under Q-039, publish unchanged CDC WONDER originals with explicitly released zero counts. The general agreement says “nine or fewer”; Luke interprets this in light of the May 2023 dataset-specific policy suppressing counts of one through nine. This is an owner interpretation, not a separate CDC clarification or waiver. Preserve source suppression, reliability flags, citations and caveats. Never infer zero from a blank, missing row or suppression marker or reconstruct suppressed values.

For row 10, Luke authorizes access, analysis, redistribution and publication of CDC table `gb4e-yj24`, VSRR Provisional County-Level Drug Overdose Death Counts ([Q-009](../history/master-conversion/QUESTIONS.md#q-009-ruled)). Include the source citation. Do not imply endorsement by CDC, NCHS or another government agency. Preserve provisional labels, suppression markers, completeness information and caveats. Test one county for one 12-month-ending period and check coverage. Record the results in `STATUS.md` and the row 10 access record. No further approval for attribution or non-endorsement is needed.

For row 14 ([Q-011](../history/master-conversion/QUESTIONS.md#q-011-ruled)), Luke ruled:

> Approved. I authorize access, analysis, machine-learning use, and redistribution of CDC’s published county opioid dispensing aggregates for SubstanceNet. Accept the supplied browser documentation and proceed with the row-14 access test. Official CDC Archive pages are authorized for historical editions, with their archive status recorded.

> Preserve the original values, definitions, units, geography, and caveats. Retain CDC/IQVIA attribution, the nonendorsement disclaimer, and notice that the originals are available free from CDC. Label derived outputs as SubstanceNet calculations and retain the source observations separately.

> Record the geographic-attribution change in 2019. Resolve the conflicting year labels before using the archived 2019 table. That issue does not block testing the current edition or other verified years.

> Register the documentation, perform the access test, and record results and technical failures in STATUS.md and the access record. Do not reopen this permission question solely because IQVIA is credited, a separate IQVIA license is absent from the page, or the droplet cannot read a documentation page.

For row 15 ([Q-012](../history/master-conversion/QUESTIONS.md#q-012-ruled)), Luke ruled:

> Approved. I authorize access, analysis, machine-learning use, and redistribution of CDC’s published state buprenorphine and naloxone dispensing aggregates for SubstanceNet. Accept the supplied browser documentation and perform the two access tests separately.

> Preserve the original values, definitions, units, geography, and caveats. Retain CDC/IQVIA attribution, the nonendorsement disclaimer, and notice that the originals are available free from CDC. Label derived outputs as SubstanceNet calculations and retain the source observations separately.

> Preserve state-level and prescriber-location attribution, the exclusion of pain-specific buprenorphine formulations, and the exclusion of over-the-counter naloxone. Do not represent a state observation as an independently measured county value.

> Register the documentation and record test results and technical failures in STATUS.md and the access record. Do not reopen this permission question solely because IQVIA is credited or a separate IQVIA license is absent from the page.

For row 21 ([Q-013](../history/master-conversion/QUESTIONS.md#q-013-ruled)): Publish the signed-out NFLIS-Drug public archives without charge. Retain the DEA citation and restriction on distribution for a fee. Grant no broader rights. The held 2022 ZIP may be published after evidence checks. Do not use the registered query system.

For row 23 ([Q-014](../history/master-conversion/QUESTIONS.md#q-014-ruled)): If selected, Luke will supply the original FY19–FY22 and FY20–FY23 CSVs and December 2022 dictionary with public addresses and retrieval times. No download is due during access testing.

For row 24 ([Q-015](../history/master-conversion/QUESTIONS.md#q-015-ruled)): Test the county-year HIV diagnosis and state-year acute hepatitis C exports and publish their released values. Preserve observations, geography, periods, labels, suppression and unavailability markers, and caveats. Retain attribution, nonendorsement and the notice of free originals from CDC. Label derived outputs separately as SubstanceNet calculations.

For row 27 ([Q-016](../history/master-conversion/QUESTIONS.md#q-016-ruled)): Apply the HRSA Data Warehouse Open Database License 1.0 to the primary care and mental health designation files. Retain its notices and comply with share-alike where applicable.

For row 48 ([Q-026](../history/master-conversion/QUESTIONS.md#q-026-ruled)): Test the small direct 2022 District of Columbia county file. Publication is authorized under the stated CDC conditions. Preserve observations, geography, notices and edition-specific attribution, including applicable LandScan attribution. Note that originals are available free from CDC. Identify derived outputs as SubstanceNet calculations. Do not retrieve systematically from Esri or extend LandScan’s license to the whole file.

For row 58 ([Q-025](../history/master-conversion/QUESTIONS.md#q-025-ruled)): Retain the original county-pair product through its final 2016–2020 edition for the fixed-list proposal. Leave later county pairs absent; do not substitute previous-state identifiers or carry values forward.

For row 36 ([Q-017](../history/master-conversion/QUESTIONS.md#q-017-ruled)): Retain discontinued CAINC35 as a historical candidate. Investigate permitted archive access and actual coverage. Leave unpublished later periods absent. Do not substitute total transfers.

For row 46 ([Q-019](../history/master-conversion/QUESTIONS.md#q-019-ruled)): For the specified Arrest Master File and Vermont incident archive tests, follow temporary links issued by the FBI download service. Keep signed queries in memory. Record the unsigned broker request, destination host and path, retrieval time and a redaction label. Do not use the embedded API key. The 10 MB limit applies.

For row 59 ([Q-022](../history/master-conversion/QUESTIONS.md#q-022-ruled)): Test and distribute the May 2024 and August 2025 vintages only with the complete original vintage metadata unchanged in each full or partial distribution. Preserve the required acknowledgment. Test one feature.

For row 45 ([Q-018](../history/master-conversion/QUESTIONS.md#q-018-ruled)): Accept the signed-out browser capture for the county inventory and public notices as documentation only. This does not accept an unknown license or authorize a data download.

For row 51 ([Q-020](../history/master-conversion/QUESTIONS.md#q-020-ruled)): Luke may perform the signed-out guestbook download personally if he accepts the displayed terms. Verify the original version 17 returns file ID 13256842 (at most 10 MB), terms and retrieval provenance. Keep the test pending until the correct original is received and validated. Do not submit personal information on his behalf, register an account or accept a separate API agreement.

For row 53 ([Q-021](../history/master-conversion/QUESTIONS.md#q-021-ruled)): Follow the official package redirects for its license and README only after checking destination rules. Keep signed queries in memory. Record the public request, destination host and path, time, hash and withheld-query label. Read and report the terms. This does not accept the license or authorize a county-data download.

For row 60 ([Q-023](../history/master-conversion/QUESTIONS.md#q-023-ruled)): Follow the January 2026 signed redirect in memory for a HEAD request only after checking destination rules. Record sanitized provenance. Do not download the body or include 2026 observations. Preserve historical failures. Do not repeat the failed October 2021 request without a new lead.

For row 56 ([Q-024](../history/master-conversion/QUESTIONS.md#q-024-ruled)): Inventory and size the original compressed files and prepare automated downloading and publication. If selected, verify and publish the originals automatically as GitHub Release assets within platform limits. Keep the collector, file manifest, source and release addresses, sizes, checksums and provenance in Git. Do not filter job types or replace observations with aggregates. No manual download or further storage decision is required. Record concrete capacity or platform failures and the required remedy in `STATUS.md`. Continue unaffected work.

For row 36 ([Q-027](../history/master-conversion/QUESTIONS.md#q-027-ruled)): Use the signed-out manual CAINC35 archive test in option (a). Record the public address, retrieval time, notices and size or the error. Request only headers and notices above 10 MB. Do not sign in, pay or accept an agreement.

For row 45 ([Q-028](../history/master-conversion/QUESTIONS.md#q-028-ruled)): Use the signed-out manual county modeled-estimates test in option (a). Inspect the README and codebook for notices. Record unsigned addresses, times, notices, status and exact size. Supply the unchanged original only if at most 10 MB and no additional restriction or agreement appears; otherwise report headers, notice or error. Do not use the legacy email form.

For row 53 ([Q-029](../history/master-conversion/QUESTIONS.md#q-029-ruled)): Test and redistribute the county file under Meta’s license. Include the license with redistributed Atlas data and retain both citations. Comply with applicable law, avoid implying endorsement and do not use the data in any way that could identify an individual. For this county file check destination rules and handle any signed redirect in memory as in Q-021.

For row 18 ([Q-030](../history/master-conversion/QUESTIONS.md#q-030-ruled)): If selected, publish the unchanged originals as public GitHub Release assets. Keep addresses, sizes, hashes and provenance in Git.

For row 47 ([Q-031](../history/master-conversion/QUESTIONS.md#q-031-ruled)): If selected, publish the original release files as public GitHub Release assets. Split oversized files losslessly. Keep the ordered parts manifest, reassembly program, hashes, source addresses and provenance in Git.

For row 29 ([Q-032](../history/master-conversion/QUESTIONS.md#q-032-ruled)): If selected, publish the unchanged CMS Provider of Services originals as public GitHub Release assets. Keep the manifest, addresses, sizes and hashes in Git. Split oversized assets losslessly if necessary.

For row 50 ([Q-033](../history/master-conversion/QUESTIONS.md#q-033-ruled)): If selected, publish unchanged historical FCC Form 477 fixed broadband deployment originals as public GitHub Release assets. Split oversized files losslessly. Keep source and asset addresses, sizes, hashes and reassembly instructions in Git. This does not establish access or rights to the later Broadband Data Collection files.

Under [Q-042](../history/master-conversion/QUESTIONS.md#q-042-ruled), Luke accepts the Internet Archive agreement for row 10. Test the December 7, 2022 capture of the CDC CSV for the 36 missing ending months.

Under [Q-043](../history/master-conversion/QUESTIONS.md#q-043-ruled), Luke accepts the Internet Archive agreement for row 27 for this research use. Test the indexed HRSA listings starting with the two September 2024 PDF captures. Register only verified publisher observations under Q-016.

Under [Q-044](../history/master-conversion/QUESTIONS.md#q-044-ruled), Luke accepts the Internet Archive access agreement for all queries related to SubstanceNet. This is acceptance of the archive access agreement, not a change to publisher use conditions.

### 2.4 Test fetch

- A test fetch is the smallest real request that proves a route returns the data. One file is enough. One API call for one county and one period is enough.
- Make a test fetch only when the terms pass and the route needs nothing from Luke.
- Save the response under `access_test/` with its address, the time, and its hash.
- If the smallest real piece is larger than 10 MB, do not download it. Request its headers and record its size.
- When Luke supplies a key or an account, make the test fetch on the next run.

These limits hold for the whole phase.

- Download nothing in bulk.
- Accept no terms for a source that has not passed.
- Sign in only to make a test fetch, and only with credentials that Luke supplied.
- Write no collector. The programs that make test fetches live under `access_test/`.

### 2.5 The access record

Write one record for each candidate row. Give every field a value. Where the source's pages do not say, write "not stated". Beside each fact, give the address of the page it came from.

| Field | What to record |
|---|---|
| Row | The row number in `protocols/candidate_sources.md`. |
| Source | The source name as the candidate list gives it. |
| Official pages | The address of each page of the source that you used. |
| Routes | Each official route to the data, with its kind and its address. |
| Barrier | The barrier on each route. It is one of these: none, a key or token, consent to terms, a sign-in, a signed agreement or application, a payment, a download by hand. |
| Terms files | The saved copy of the terms of use, the license statement, and the robots file. Give the path, the address, the time, and the hash of each. |
| Terms result | The row of the terms table that applies. Quote the sentence that decides it, or write that the pages were silent. |
| Automated access | What the terms and the robots file say about automated access. Quote it, or write that they are silent. |
| Attribution wording | Any notice or citation that the source requires, word for word. |
| Test fetch | The request, the time, the response status, the size, and the format. Give the path of the saved response. If you made no test fetch, give the reason. |
| Native geography | The geographic unit, the identifier it uses, and the year of the county definitions it follows. |
| Area covered | Which states, the District of Columbia, and which territories the source covers. |
| Native time step | The time step of the data as published. |
| First and last period | The first period and the last period the source has published. |
| Collection period held | Which parts of January 2017 to December 2025 the source holds. For a source published at intervals, name each release in that span and the latest release dated before January 2017. |
| Release schedule | How often the source publishes, and how long after a period ends. |
| Revisions | Whether the source revises past values. Whether it marks values as provisional or final. |
| History kept | Whether old periods or old releases drop out of what the source serves. |
| Suppression | Each suppression rule the source documents, and the marker it uses. |
| Definition breaks | Each documented change of method or definition inside the collection period. |
| Size | The estimated size of the collection period, and the size of the largest single file. |
| Rate limits | Any limit on requests that the source states. |
| Needs from Luke | Each key, account, agreement, or manual step. Give the question number, and the name of the environment variable that will hold each credential. |
| Result | One of the four results in 2.6. |

### 2.6 Results

Give each candidate row one result.

- **Ready.** The terms pass, a route works, and nothing is needed from Luke.
- **Needs Luke.** The source waits on a ruling, a key, an account, an agreement, or a download by hand.
- **Out.** The terms table puts the source out.
- **No route.** You found no official route to the data. Write a question.

### 2.7 Output

Put all output of this phase under `access_test/`.

- One access record for each candidate row.
- `access_test/SUMMARY.md`, with one line for each candidate row. The columns are the row number, the source, the kind of route, the barrier, the terms result, the outcome of the test fetch, the part of the collection period held, the size, the result, and the question numbers.
- A second table in `access_test/SUMMARY.md` that lists everything Luke must supply. The columns are the source, what is needed, where to get it, the environment variable, and the question number.
- The saved terms files and the saved test responses.

### 2.8 Checks

Run these checks before the run report. Report each one with its result.

1. Every candidate row has exactly one access record, and `access_test/SUMMARY.md` has 61 lines.
2. No field of any record is empty.
3. Every fact in a record has the address of the page it came from.
4. Every saved terms file has an address, a time, and a hash.
5. Every test fetch in a record has a saved response or a recorded header reply.
6. No source has a saved response unless its terms pass.
7. No saved response is larger than 10 MB.
8. Every row with the result "Needs Luke" or "No route" names an open question, and that question names the row.

### 2.9 End of the phase

1. When every row is "Ready" or "Out", or waits only on Luke, write the run report and stop.
2. After Luke rules and supplies credentials, test the routes that waited and update their records.
3. For each source whose size is too large for the repository, write a question. Its options are a filter, an aggregation, hosting outside the repository, and leaving the source out. Say what each option leaves out.
4. When no row waits on anything, write one question that proposes the fixed source list. The proposal is every row with the result "Ready".
5. After Luke rules on that question, write the fixed source list into section 3, and cite the question number.
6. Then begin the collection phase.

## 3. Fixed source list

[Q-034](../history/master-conversion/QUESTIONS.md#q-034-ruled) and the owner override at `288902b0442b021482931f3d4024a918114eaf20` selected 52 sources. The owner recovery instruction at `66a696c57d11d856d32b1c1c477823db78977f50` adds recovered row 15 for a total of 53. Use the permitted routes in the linked records and the source-specific rulings in section 2. No additional filter or aggregation is approved. Preserve whole originals. The same recovery instruction adds rows 34 and 35 through the Drive route authorized at `424286ed`, bringing the fixed list to 55. Rows 19, 20, 25, 30 and 60 remain Deferred outside this collection. Row 31 remains Out.

| Row | Source and access record | Collection route |
|---|---|---|
| 1 | [Census county lists, geography change records, and the Connecticut county-to-planning-region crosswalk](../history/master-conversion/access_test/row_01/record.md) | Bulk file |
| 2 | [Census county population estimates](../history/master-conversion/access_test/row_02/record.md) | Bulk files only (Q-001). |
| 3 | [OMB metropolitan and micropolitan delineation files](../history/master-conversion/access_test/row_03/record.md) | Bulk workbooks and bulletin PDFs |
| 4 | [HUD-USPS ZIP Code Crosswalk and Census ZCTA relationship files](../history/master-conversion/access_test/row_04/record.md) | HUD dated ZIP-to-county API and Census relationship files. |
| 5 | [HUD Continuum of Care boundary files](../history/master-conversion/access_test/row_05/record.md) | HUD GIS and the three approved national ZIP archives. |
| 6 | [Census Gazetteer county file](../history/master-conversion/access_test/row_06/record.md) | Bulk national ZIP or state text file |
| 7 | [NCHS Urban-Rural Classification Scheme for Counties](../history/master-conversion/access_test/row_07/record.md) | Two CDC bulk files |
| 8 | [HIDTA county designations](../history/master-conversion/access_test/row_08/record.md) | Federal Register files, congressional reports, agency releases |
| 9 | [CDC WONDER multiple cause of death](../history/master-conversion/access_test/row_09/record.md) | CDC WONDER county web form, including alcohol-induced deaths and suicides. |
| 10 | [CDC provisional county overdose counts](../history/master-conversion/access_test/row_10/record.md) | API |
| 11 | [NCHS model-based county overdose rates](../history/master-conversion/access_test/row_11/record.md) | County API |
| 12 | [CDC provisional overdose counts by drug class](../history/master-conversion/access_test/row_12/record.md) | Two public APIs and CSV exports |
| 13 | [NCHS provisional COVID-19 deaths by county](../history/master-conversion/access_test/row_13/record.md) | Public API and CSV export |
| 14 | [CDC opioid dispensing rates](../history/master-conversion/access_test/row_14/research_20261203T022819Z-35c5d659_76f17483a0d7/record.md) | Authorized CDC tables and official archive under Q-011. For 2019–2024 use the unchanged owner-supplied county-map JSON, source page and provenance under Q-037. Preserve dates, source notes and unavailable markers. Any CSV made from the JSON is derived. No duplicate CSV export is required. |
| 15 | [CDC buprenorphine and naloxone dispensing rates](../history/master-conversion/access_test/row_15/research_20261203T022819Z-35c5d659_adcdb67934bb/record.md) | Two official state-map JSON originals supplied under Q-012 and `66a696c5`; no duplicate CSV export. |
| 16 | [CMS Medicare Part D opioid prescribing rates by geography](../history/master-conversion/access_test/row_16/record.md) | Public API and CSV |
| 17 | [CMS Medicaid opioid prescribing rates by geography](../history/master-conversion/access_test/row_17/research_20261203T022819Z-35c5d659_ab406352a3c5/record.md) | API |
| 18 | [CMS Medicare Part D prescribers](../history/master-conversion/access_test/row_18/research_20261203T022819Z-35c5d659_70da8b8920f1/record.md) | Dated API |
| 21 | [DEA NFLIS-Drug public data](../history/master-conversion/access_test/row_21/research_20261203T022819Z-35c5d659_32f1cda76e12/record.md) | Signed-out annual ZIP archives only. |
| 22 | [DEA ARCOS retail drug summary reports](../history/master-conversion/access_test/row_22/research_20261203T022819Z-35c5d659_13c714513598/record.md) | Bulk PDF |
| 23 | [CBP nationwide drug seizures](../history/master-conversion/access_test/row_23/research_20261203T022819Z-35c5d659_e09f04be5661/record.md) | Bulk CSVs; manual historical attachments under Q-014. |
| 24 | [CDC AtlasPlus](../history/master-conversion/access_test/row_24/research_20261203T022819Z-35c5d659_105df0643213/record.md) | Table query and CSV form |
| 26 | [CMS NPPES provider registry](../history/master-conversion/access_test/row_26/research_20261203T022819Z-35c5d659_2880855c15ca/record.md) | Public API |
| 27 | [HRSA shortage area designations](../history/master-conversion/access_test/row_27/research_20261203T022819Z-35c5d659_5e9d2f028225/record.md) | Dated workbooks |
| 28 | [HRSA health center sites](../history/master-conversion/access_test/row_28/research_20261203T022819Z-35c5d659_498793f20be4/record.md) | Direct XLSX or CSV. Under [Q-041](../history/master-conversion/QUESTIONS.md#q-041-ruled), publish the two recovered HRSA originals and derived tables under the HRSA direct-file notice. Luke accepted the archive access conditions for this research use. Cite the Internet Archive as the recovery route. |
| 29 | [CMS Provider of Services file](../history/master-conversion/access_test/row_29/research_20261203T022819Z-35c5d659_c5757f3d645f/record.md) | Dated API and CSV |
| 32 | [CDC PLACES](../history/master-conversion/access_test/row_32/research_20261203T022819Z-35c5d659_61f630071b82/record.md) | Public API and CSV |
| 33 | [Census Small Area Health Insurance Estimates](../history/master-conversion/access_test/row_33/research_20261203T022819Z-35c5d659_87ca2ee69467/record.md) | Bulk ZIP |
| 34 | [BLS Local Area Unemployment Statistics](../history/master-conversion/access_test/row_34/research_20261203T022819Z-35c5d659_f0b6a9e2fcce/record.md) | BLS original files through the owner-authorized Drive handoff. |
| 35 | [BLS Quarterly Census of Employment and Wages](../history/master-conversion/access_test/row_35/research_20261203T022819Z-35c5d659_1089209081ad/record.md) | BLS original files through the owner-authorized Drive handoff. |
| 36 | [BEA county personal income](../history/master-conversion/access_test/row_36/research_20261203T022819Z-35c5d659_72465491415d/record.md) | Public iTable for personal income and GDP; manual CAINC35 archive. |
| 37 | [Census Small Area Income and Poverty Estimates](../history/master-conversion/access_test/row_37/research_20261203T022819Z-35c5d659_232b291b8bc1/record.md) | Annual files |
| 38 | [Census County Business Patterns](../history/master-conversion/access_test/row_38/research_20261203T022819Z-35c5d659_7b3dd73e37cb/record.md) | Bulk ZIP |
| 39 | [Census SNAP recipient estimates](../history/master-conversion/access_test/row_39/research_20261203T022819Z-35c5d659_34daddaa4e11/record.md) | County CSV and workbook |
| 40 | [HUD Fair Market Rents](../history/master-conversion/access_test/row_40/research_20261203T022819Z-35c5d659_592b2e656b75/record.md) | Official revision notices |
| 41 | [FHFA House Price Index](../history/master-conversion/access_test/row_41/research_20261203T022819Z-35c5d659_b07f3f7247b1/record.md) | Bulk workbook |
| 42 | [Census Building Permits Survey](../history/master-conversion/access_test/row_42/research_20261203T022819Z-35c5d659_992de5b12ed6/record.md) | Annual county file |
| 43 | [HUD Comprehensive Housing Affordability Strategy](../history/master-conversion/access_test/row_43/research_20261203T022819Z-35c5d659_a71e66695216/record.md) | HUD GIS query |
| 44 | [HUD Point-in-Time counts](../history/master-conversion/access_test/row_44/research_20261203T022819Z-35c5d659_f03954fab8a2/record.md) | Annual Continuum of Care PDF |
| 45 | [Eviction Lab](../history/master-conversion/access_test/row_45/research_20261203T022819Z-35c5d659_c9ed6c0211b8/record.md) | Authorized signed-out manual county file route. Under Q-036 register the supplied proprietary county counts, estimates codebook and README. Keep proprietary counts separate from modeled estimates. |
| 46 | [FBI Crime Data Explorer](../history/master-conversion/access_test/row_46/research_20261203T022819Z-35c5d659_26c5d9302160/record.md) | Under [Q-040](../history/master-conversion/QUESTIONS.md#q-040-ruled), use the official FBI broker to size and retrieve selected whole originals, including a predecessor once verified. Check destination access rules. Keep signed queries in memory only. Record the unsigned broker request, destination host and path, withheld-query label, retrieval time, byte count and digest. Do not use the embedded API key. |
| 47 | [ACS 5-year county tables](../history/master-conversion/access_test/row_47/research_20261203T022819Z-35c5d659_7d56790aca18/record.md) | Public Summary File |
| 48 | [CDC Social Vulnerability Index](../history/master-conversion/access_test/row_48/research_20261203T022819Z-35c5d659_52da2aba29f6/record.md) | Direct county files; no systematic Esri retrieval. |
| 49 | [USDA rural-urban continuum codes](../history/master-conversion/access_test/row_49/research_20261203T022819Z-35c5d659_eb8f5910591a/record.md) | Bulk workbooks |
| 50 | [FCC broadband data](../history/master-conversion/access_test/row_50/research_20261203T022819Z-35c5d659_04bab0d9fa1c/record.md) | Historical Form 477 only; no rights inferred for later files. |
| 51 | [MIT Election Lab county presidential returns](../history/master-conversion/access_test/row_51/research_20261203T022819Z-35c5d659_7c8699b13d42/record.md) | Only the three validated version 17 originals under Q-020 and Q-035. Versions 1–16 and version 20 are outside scope. |
| 52 | [Joint Economic Committee social capital index](../history/master-conversion/access_test/row_52/research_20261203T022819Z-35c5d659_f57f008f87cd/record.md) | Senate workbook and interactive maps |
| 53 | [Opportunity Insights Social Capital Atlas](../history/master-conversion/access_test/row_53/research_20261203T022819Z-35c5d659_dd1b5a43bce0/record.md) | Official county file with unchanged license. |
| 54 | [Census county adjacency file](../history/master-conversion/access_test/row_54/research_20261203T022819Z-35c5d659_844314f43248/record.md) | National text files |
| 55 | [ACS county-to-county commuting flows](../history/master-conversion/access_test/row_55/research_20261203T022819Z-35c5d659_7aa9bc56f9c5/record.md) | Public XLSX files |
| 56 | [LEHD origin-destination files](../history/master-conversion/access_test/row_56/research_20261203T022819Z-35c5d659_f745f545cc0e/record.md) | Bulk gzip CSV |
| 57 | [IRS county-to-county migration](../history/master-conversion/access_test/row_57/research_20261203T022819Z-35c5d659_219f17b22c9a/record.md) | Excel, CSV and ZIP |
| 58 | [ACS county-to-county migration flows](../history/master-conversion/access_test/row_58/research_20261203T022819Z-35c5d659_9d41da024169/record.md) | Bulk workbooks and fixed-width files |
| 59 | [FHWA National Highway System](../history/master-conversion/access_test/row_59/research_20261203T022819Z-35c5d659_29babc761c0d/record.md) | Authorized May 2024 and August 2025 feature distributions with original metadata. |
| 61 | [NOAA county climate series (nClimDiv)](../history/master-conversion/access_test/row_61/research_20261203T022819Z-35c5d659_94c4d14ac47e/record.md) | Official fixed-width bulk files |

## 4. Collection

### 4.1 Purpose

Collection takes the first snapshot of every source on the fixed source list. It also builds the tools that take later snapshots. Start collection only when section 3 holds the fixed source list.

### 4.2 Snapshots

- A snapshot is the full set of files downloaded in one collection, with their sidecars and their derived tables.
- A snapshot has a label, a date, and an end month. The end month of the first snapshot is December 2025.
- A collector requests periods from January 2017 through the end month. Section 1 gives the rules for sources published at intervals and for whole files.
- Never change or delete a snapshot once it is complete.
- Each snapshot has a manifest. The manifest lists every file in the snapshot with its hash.
- How snapshots are stored is your method. A file that did not change between two snapshots may be stored once, if each manifest still lists it.

### 4.3 Collectors

- Write one collector for each source on the fixed source list.
- A collector fetches by the route in the source's access record.
- A collector takes the snapshot label and the end month as its inputs. Nothing else about a run is typed by hand.
- A collector can run again at any later date and take a new snapshot.
- A collector filters or aggregates only where section 3 says so for that source.
- A collector stops with an error when the source returns something it does not expect. It does not skip the item and continue.

### 4.4 Sidecars

Every downloaded file gets a sidecar. The sidecar is a JSON file beside the downloaded file, with the same name plus `.sidecar.json`. Give every field a value.

| Field | Contents |
|---|---|
| `source_row` | The row number in `protocols/candidate_sources.md`. |
| `source_name` | The source name as the candidate list gives it. |
| `source_address` | The exact address that was fetched. |
| `request` | The exact query or form values that were sent, when the route is an API or a web form. |
| `retrieved_utc` | The time of the download, in UTC. |
| `sha256` | The hash of the downloaded file. |
| `file_name` and `file_bytes` | The saved file and its size. |
| `release` | The release or vintage label that the source assigns. |
| `status_in_source` | Whether the source marks the file as provisional or final. |
| `terms_file` | The path and the hash of the saved terms that applied, and whether the collector accepted them. |
| `native_geography` | The geographic unit of the file. |
| `native_time_step` | The time step of the file. |
| `coverage_start` and `coverage_end` | The first period and the last period in the file. |
| `collector` | The name of the collector and the commit it ran from. |
| `snapshot` | The snapshot label. |
| `manual_steps` | Each step that Luke took by hand, if any. |
| `notes` | Anything unusual, such as a changed column name or a block of footnotes in the file. |

### 4.5 Derived tables

- Give each source at least one derived table. A derived table holds the source's values in the long form below.
- A derived table reshapes and renames. It does not change, drop, or fill a value.
- Each derived table records the hash of every downloaded file it read.

| Column | Contents |
|---|---|
| `geo_type` | The native unit in lowercase words, such as county, state, zip, zcta, metro, coc, substate_region, agency, county_pair, or point. |
| `geo_code` | The native code as text, with leading zeros kept. A county pair is two codes joined by an underscore. |
| `geo_vintage` | The year of the geographic definitions that the source used. |
| `period_start` | The first day the value covers, as an ISO date. |
| `period_end` | The last day the value covers, as an ISO date. A 12-month-ending count spans 12 months. A 5-year estimate spans 5 years. |
| `variable` | The variable name from the variable dictionary. |
| `value_as_published` | The cell exactly as the source wrote it, as text. A suppression marker stays as the source wrote it. |
| `value` | The same cell as a number. It is empty when the published cell is not a number. |
| `value_flag` | One flag from the list below. |
| `source_release` | The release label from the sidecar. |

The value flags are these.

- `observed`. The source reported the value with no qualifier.
- `suppressed_by_source`. The source withheld the value, for example a count of 9 or fewer.
- `missing_in_source`. The source has no value and gives no reason.
- `provisional`. The source marks the value as provisional or incomplete.
- `modeled_by_source`. The source produced the value with a model.
- `margin_reported`. The source gives a margin of error, which is stored as its own variable.

You may add a flag that a source needs. Record each added flag, with its meaning, in the data issue list of that source.

Write a variable dictionary for each source. It lists every variable with its name, the source's own name and definition in the source's words, the unit, and any note.

A source of addresses gets one row for each address, with every address field the source gives. Assigning an address to a county is the work of the class.

### 4.6 Data issue lists

Write a data issue list for each source. An issue is any fact about the data that will force a choice in the class. Give counts. These are examples.

- Suppressed cells, and their share of all cells.
- A geography other than the county.
- A time step other than the month.
- Pooled periods or rolling periods.
- County definitions that differ from those of other sources.
- Values that a later release revises.
- A break in definition, or a gap in coverage.

### 4.7 Updates

- An update takes a new snapshot with the same collectors. One command reruns one collector. One command reruns all of them.
- An update refetches the whole collection period.
- Before an update downloads from a source, the collector compares the source's terms with the saved copy. If they differ, the collector skips the source, and you write a question.
- Under the owner ruling at `7e44ce8`, do not collect revisions solely for comparison, build revision histories or compute cross-version differences. Collect distinct files needed for observation periods, selected products, required predecessors and geographic definitions. Future authorized updates record provenance without a cross-version difference report.
- An update never changes or deletes an earlier snapshot.

### 4.8 Checks

Run these checks before the run report. Report each one with its result.

1. Every source on the fixed source list has a collector, a place in the snapshot, a derived table, a variable dictionary, and a data issue list.
2. Every downloaded file has a sidecar, and no sidecar field is empty.
3. The hash of every downloaded file, computed again, equals the hash in its sidecar and in the manifest.
4. The manifest lists every file in the snapshot, and the snapshot holds no file that the manifest omits.
5. A program rebuilds each parsed source table from its derived table and compares the two. They are equal.
6. The count of suppression markers in each downloaded file equals the count of `suppressed_by_source` flags in its derived table.
7. Every `geo_code` is text. Every county code appears in the county lists of row 1 for the year in `geo_vintage`. List every code that does not.
8. Every variable in a derived table appears in the variable dictionary of its source.
9. A file that was split rejoins to the recorded hash of the whole file.
10. No file in the repository contains the value of any credential.
11. The repository documents every credential and every manual step that a source needs.
12. Verify parsing and coverage locally against the saved originals. Do not redownload or create comparison snapshots solely for verification (owner ruling `7e44ce8`).

### 4.9 End of the phase

When the checks pass, record in `STATUS.md` that collection is finished. Then begin the class phase.

## 5. Class

### 5.1 Purpose

The SubstanceNet dataset class is the single interface to a snapshot. A user calls the class with a snapshot and a set of parameters. That call builds one dataset, in tabular form or in graph form.

### 5.2 Requirements

- The class is named `SubstanceNet`.
- The class reads only the derived tables of the snapshot it is given. It never downloads. It never writes to a snapshot.
- Every construction decision is a parameter. Every parameter is an argument of the call to the class. No parameter has a default until Luke designates the base parameters. A missing parameter is an error that names the parameter.
- A set of parameters that cannot be built is an error that says why.
- The same snapshot and the same parameters always give byte-identical output.
- Every build writes a manifest. The manifest holds every parameter value, the snapshot label, the hash of every derived table that was read, the commit of the class, and the hash of every output file.
- The class offers no normalization that uses statistics from more than one time step. Such a statistic would carry later values into earlier steps.
- In graph form, the built dataset holds PyTorch Geometric objects.
- A build in tabular form does not need PyTorch or PyTorch Geometric to be installed.

### 5.3 Starting parameters

This table is the start. You may add a parameter or an option, as the standing rules allow. Draw them from the data issue lists. Build every option. If an option cannot be built for a source, record the reason in `PARAMETERS.md`.

| Parameter | Decision it controls | Starting options |
|---|---|---|
| Snapshot | Which snapshot the dataset is built from. | Any snapshot label in the repository. |
| Dataset period | The first month and the last month of the dataset. | Any two months. |
| Time step | The length of one step. | Month, quarter, or year. |
| Output form | The form of the dataset. | Tabular, or graph. |
| Area covered | Which states and territories are in the dataset. | The 50 states and the District of Columbia. The contiguous states and the District of Columbia. A list of states. |
| County definitions | Which year's county list the dataset uses. | Each year in the county lists of row 1. |
| County changes | How a value on another year's county definitions moves to the chosen ones. | Options come from the data issue lists. |
| Variables | Which variables are in the dataset. | Any subset of the variable dictionaries. |
| Time alignment, set for each source | How a value is placed when its period differs from the time step. | Native periods only. Spread the value across the steps it covers. Carry the last value forward. Linear interpolation. |
| Coarser geography, set for each source | How a value for an area larger than a county reaches the counties. | Give every county in the area the value of the area. Split a count by population share. Keep the source out of the county table and return it as its own table. |
| ZIP codes | How a ZIP-level value reaches counties. | The HUD residential ratio. The HUD business ratio. The HUD other ratio. The HUD total ratio. The Census ZCTA relationship file. |
| Continuum of Care areas | How a value for a Continuum of Care reaches counties. | Area share, or population share. |
| Addresses | How address-level records become county values. | Count per county. Count per 100,000 residents. Both. |
| Suppressed values, set for each source | What stands in for a value that the source suppressed. | Leave it missing with a flag. Substitute a modeled source, such as row 11 for overdose deaths. |
| Missing values, set for each source | What stands in for a value that the source does not have. | Leave it missing with a flag. Carry the last value forward. Linear interpolation. |
| Provisional values | Whether values that the source marks provisional are used. | Use them, or leave them out. |
| Population denominators | Which release of the population estimates divides counts. | Each release in row 2. |
| Normalization | Whether and how values are scaled. | None. Per capita. Standardized within each time step. |
| Edge types, graph form only | Which relations between counties become edges. | Any subset of shared border, commuting, migration, highway, and social ties. |
| Edge weights, graph form only | What number an edge carries. | One for every edge. The raw flow. The flow divided by the total of the origin county. |
| Edge direction, graph form only | Whether an edge has a direction. | Directed, or made symmetric. |
| Edge threshold, graph form only | The smallest weight that is kept as an edge. | Any number. |
| Edge timing, graph form only | Whether the edges change from step to step. | One edge set for every step. The release in force at each step. |

### 5.4 Output

- **Tabular form.** One long table with a row for each county, period, and variable. Each row holds the value and its flags.
- **Graph form.** The output is one PyTorch Geometric object for each time step. Each object holds a node feature matrix, a flag matrix of the same shape, the ordered county list, the ordered variable list, and one edge list with weights for each edge type. The build writes the same contents to disk as plain arrays and tables. A plain file opens without Python and without PyTorch. The class makes the objects from those files. The choice of PyTorch Geometric class is your method.
- **Tables at native level.** A source kept out of the county table is returned as its own table.
- **Manifest.** Every build writes the manifest that 5.2 describes.

### 5.5 Output flags

Every output value carries at least one flag. A value that passed through more than one step carries each flag.

- `native`. The value comes unchanged from a derived table with a matching period and geography.
- `aligned`. A time alignment option placed the value.
- `attributed`. The value moved from another geography.
- `interpolated`. The value was interpolated.
- `substituted`. The value was replaced by a value from another source.
- `missing`. There is no value.
- The value flag from the derived table also stays on the value.

### 5.6 Checks

Run these checks before the run report. Report each one with its result.

1. A build with a missing parameter fails, and the error names the parameter.
2. Two builds with the same snapshot and the same parameters give byte-identical output.
3. Every output value has a flag. Report the count of values under each flag.
4. With native periods only, no attribution, no substitution, no filling, and no normalization, every output value equals the value in the derived table it came from. Run this check in tabular form and in graph form. In graph form, check the values inside the PyTorch Geometric objects.
5. Every option of every parameter has been built at least once. List the builds.
6. When a count is split across counties, the parts sum to the original count within rounding error.
7. In graph form, every edge joins two counties in the county list. A graph made symmetric is symmetric. No edge is below the threshold.
8. The hashes in every manifest match the files.
9. A build makes no network request.
10. `PARAMETERS.md` lists every parameter and every option in the code, and nothing else.
11. A build in tabular form succeeds in an environment where PyTorch and PyTorch Geometric are not installed.

### 5.7 End of the phase

When the checks pass, record in `STATUS.md` that the class is finished. Then begin the exploration phase.

## 6. Exploration

### 6.1 Purpose

Exploration measures how the dataset changes when a parameter changes. Luke uses the measurements to designate the base parameters.

### 6.2 Reference parameter set

- The comparisons need one fixed point. Before any comparison, write one question that proposes a reference parameter set.
- In the proposal, give each parameter the option that alters the data least, where such an option exists. Elsewhere, propose an option and give the reason.
- The reference parameter set is only the fixed point for the comparisons. It is not the base.

### 6.3 Comparisons

- For each parameter, build the dataset once for each option. Hold every other parameter at the reference.
- For a parameter that takes any number, choose values that span the data, and record them.
- You may add a comparison that changes two parameters together. Say why.

### 6.4 Measures

Compare each build with the reference build. Report these measures.

- The count and the share of cells that hold a value, for each variable.
- The count of cells under each flag.
- The counties and the time steps that are present.
- For each variable, the mean, the median, the 5th and 95th percentiles, and the share of zeros.
- The share of cells whose value differs from the reference, and the median size of the difference.
- The rank correlation with the reference across counties, within each time step.
- In graph form, the number of edges, the density, the total weight, the number of connected components, and the share of edges shared with the reference.

Also profile each variable under the reference. Report its coverage by period, its share of suppressed cells, its share of missing cells, and every other variable that correlates with it above 0.95.

Train no model.

### 6.5 Output

- `exploration/REPORT.md`, with one section for each parameter. Each section holds a table of the measures for each option, and a few sentences that state what each option changes, with numbers.
- The manifest of every build.
- One question for each parameter. The question asks Luke to designate the base option. It carries the measures and your recommendation.

### 6.6 After Luke designates

1. Set each designated option as the default of its parameter. The snapshot keeps no default.
2. Record the base parameters in `PARAMETERS.md`.
3. Build the base dataset from the first snapshot with no other parameter given.
4. Run the checks of 5.6 on the base build.
5. Show in `README.md` how to build the base dataset.
6. Write the run report and stop.

### 6.7 Checks

1. Every option of every parameter appears in `exploration/REPORT.md` with its measures, or with the reason it could not be built.
2. A program in the repository produces every number in the report. Rerunning the program gives the same numbers.
3. Every build of the exploration has a manifest.
4. The base build matches its manifest and repeats byte for byte.

