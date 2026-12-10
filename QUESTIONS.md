# Questions

No questions are open. The ruled entries below retain Luke’s rulings verbatim. The full records preserve the original alternatives, recommendations, evidence and action dates. Historical file links in rulings identify the handoffs as supplied; see [current handoff locations](docs/history/paths.json).

## Q-001 (ruled)

Question: Are the separate [Census Data API terms](https://www.census.gov/data/developers/about/terms-of-service.html) acceptable for the alternate API route to row 2, Census county population estimates?

Option (a) keeps row 2 on the Census bulk route.

Ruling:(a). If a vintage in the collection period exists only through the API, write a new question.


Three rules for every source:
1. When one route passes and needs nothing from me, the source is Ready. Record every other route and its terms in the access record. Write a question about another route only when it holds data that the passing route lacks.
2. When a request carries a key or a token, record the request with the name of the environment variable in place of the value. A key in the request address does not block a route.
3. When a robots request returns no robots file, record the reply. A reply with status 404 means the host sets no robots rule. After any other reply, use another route of the source if one passes. Write a question if none does.

Acted on: 2026-12-02, b59f741.

[Full record](docs/history/questions-001-037.md#q-001-ruled).

## Q-002 (ruled)

Question: Will you check the public HUD User access instructions in a browser to establish a permitted route to the HUD-USPS ZIP Code Crosswalk in row 4?

Ruling: Neither option. I registered at HUD User and accept the HUD User API Terms of Service. HUD_API_TOKEN is the variable it is saved under. Test the API route for row 4. Send the token in the Authorization header. Leads: the endpoint is https://www.huduser.gov/hudapi/public/usps, the documentation is https://www.huduser.gov/portal/dataset/uspszip-api.html, and the terms are https://www.huduser.gov/portal/dataset/api-terms-of-service.html. If the droplet cannot read the documentation or the terms, write a question, and I will save those pages by hand.

Two rules for every source. The first replaces rule 3 of Q-001.
1. Read a robots reply as RFC 9309 does. Follow a robots file that the host serves. Status 400 to 499, or a reply that holds no robots rules, means the host sets no robots rule. Status 500 to 599, or a failed connection, blocks the host until a later request succeeds. Record every reply.
2. Send this User-Agent header with every request: SubstanceNet-collector (research dataset; University of Missouri-Kansas City). 

Acted on: 2026-12-02, 40dd342.

[Full record](docs/history/questions-001-037.md#q-002-ruled).

## Q-003 (ruled)

Question: Will you request a current public HUD file index for the later Continuum of Care boundaries in row 5 that the working HUD GIS services lack?

Ruling:(a), changed. I did not contact the helpdesk. I opened https://www.hudexchange.info/programs/coc/gis-tools/ in a browser on 12/2/2026 17:06. National boundary files: https://files.hudexchange.info/resources/documents/CoC_GIS_National_Boundary_2023.zip, [[2024 link]](https://files.hudexchange.info/resources/documents/CoC_GIS_National_Boundary_2024.zip), [[2025 link]](https://files.hudexchange.info/resources/documents/CoC_GIS_National_Boundary_2025.zip). Test them.

Acted on: 2026-12-03, 5671724.

[Full record](docs/history/questions-001-037.md#q-003-ruled).

## Q-004 (ruled)

Question: Will you check the public access instructions for row 7, NCHS Urban-Rural Classification Scheme for Counties, in a browser?

Ruling:Neither option. Request these leads yourself. Page: https://www.cdc.gov/nchs/data-analysis-tools/urban-rural.html. 2023 file: https://ftp.cdc.gov/pub/Health_Statistics/NCHS/Datasets/OAE/urbanrural/NCHSUR2023_3156.csv. 2013 file: https://ftp.cdc.gov/pub/Health_Statistics/NCHS/Datasets/OAE/urbanrural/NCHSURCodes2013-Past-Version.xlsx. Reuse policy: https://www.cdc.gov/other/agencymaterials.html. If CDC refuses, write a question that lists the manual steps. Do not substitute classes from a health outcome table.

Acted on: 2026-12-03, 02a4ef0.

[Full record](docs/history/questions-001-037.md#q-004-ruled).

## Q-005 (ruled)

Question: Will you obtain the current public terms and route documentation for the county exports in row 9, CDC WONDER multiple cause of death, before deciding whether SubstanceNet can publish them?

Ruling: Authorized. Accept CDC's data-use terms and conduct the county-level test fetches for overdose deaths by drug type, alcohol-induced deaths, and suicides through the documented web-form route.

I authorize SubstanceNet's use of the released mortality data for health statistical analysis, forecasting, and machine-learning research. My interpretation is that the robots.txt AI-training language addresses training on website content and does not prohibit these uses of the released data. Do not keep this source blocked or reopen this question solely because of that language.

Public redistribution is authorized subject to CDC's data-use conditions. Preserve suppression and reliability flags, source citations, footnotes, and caveats. Do not reconstruct or disclose suppressed counts. Record each release's coverage and provisional or final status. Apply the documented CDC terms; do not infer an ODbL requirement solely from catalog metadata.

Record Q-005 as authorized. Report the actual test results and any remaining technical access failure in STATUS.md and the access-test record. Continue other unblocked work if the county route remains technically inaccessible.

Acted on: 2026-12-03, a7bc75d.

[Full record](docs/history/questions-001-037.md#q-005-ruled).

## Q-006 (ruled)

Question: Will you supply public browser copies of the HUD User API Terms of Service and crosswalk API documentation for row 4, as provided in Q-002?

Ruling: Approved. My existing registration and acceptance of HUD's terms satisfy the required owner approval. Use HUD_API_TOKEN from the environment and proceed with the smallest ZIP Code-and-quarter API test and the quarterly coverage check. I authorize SubstanceNet's use and public redistribution of the returned crosswalk data.

Record the unavailable terms and documentation pages as documentation gaps. Do not require browser copies or another permission request solely because those pages returned empty responses. Record the actual API response, available attribution and rate-limit information, and remaining technical access problems.

Acted on: 2026-12-03, 2a309aa.

[Full record](docs/history/questions-001-037.md#q-006-ruled).

## Q-007 (ruled)

Question: Will you check the public HUD Exchange notices for the three later national boundary archives in row 5, HUD Continuum of Care boundary files?

Ruling: Approved for the 2023, 2024 and 2025 national boundary archives. I authorize their access, use and public redistribution in SubstanceNet. Proceed using the official file addresses already identified. The unavailable HUD Exchange pages do not block this approval.

Record the existing successful header checks and available source notices. Apply the existing rule for test files larger than 10 MB; full archive downloads belong to the collection phase. No additional permission or manual browser copy is required to approve these three archives.

Acted on: 2026-12-03, 4da1d8b.

[Full record](docs/history/questions-001-037.md#q-007-ruled).

## Q-008 (ruled)

Question: Will you save the public CDC reuse and classification documentation for row 7, NCHS Urban-Rural Classification Scheme for Counties, in a browser?

Ruling: Approved for the 2013 workbook and 2023 CSV. I authorize their download, use and public redistribution in SubstanceNet. Proceed with the county-assignment file tests, validate the files, and record their classification years, coverage, citations and release information.

Record the HTTP 403 documentation failures as documentation gaps. Do not require browser copies or another permission request before fetching these approved files.

Acted on: 2026-12-03, b7a434b.

[Full record](docs/history/questions-001-037.md#q-008-ruled).

## Q-009 (ruled)

Question: May SubstanceNet publish row 10, CDC provisional county overdose counts, under the non-endorsement condition linked from the dataset's public-domain declaration?

Ruling: Approved. I authorize SubstanceNet to access, analyze, redistribute
and publish row 10, CDC VSRR Provisional County-Level Drug Overdose
Death Counts, dataset gb4e-yj24.

Comply with the non-endorsement condition: do not imply that CDC,
NCHS or another government agency endorses SubstanceNet or its
findings. Include the source citation and preserve the provisional
labels, suppression markers, completeness information and caveats.

Proceed with the one-county, one-12-month-ending-period access test
and the coverage check. Attribution and non-endorsement are accepted
conditions and do not require another permission request. Record
the actual results in STATUS.md and the row-10 access record.

Acted on: 2026-12-03, d35c4c7.

[Full record](docs/history/questions-001-037.md#q-009-ruled).

## Q-010 (ruled)

Question: Will you make the three small row 9 CDC WONDER test exports in a browser since the droplet cannot open the county query forms?

Ruling: Approved. Use the supplied three original CDC WONDER exports and
their provenance in access_test/row_09/q010_browser_20261203/ as
external browser access-test evidence under Q-005.

Validate the files and SHA-256 hashes, register them in the row-9
access record, update STATUS.md, and close Q-010. No owner-performed
browser export is needed for these three tests. The county, year
and drug-type selections are test inputs only.

Retain the droplet's earlier HTTP 403 results as technical failures
of that route. The browser success does not establish unattended
collection from the droplet or complete 2017–2025 coverage. Record
those remaining technical tasks separately and continue other
unblocked work. Do not reopen Q-005 or request the same authorization
again.

Acted on: 2026-12-03, d1935f7.

[Full record](docs/history/questions-001-037.md#q-010-ruled).

## Q-011 (ruled)

Question: Will you check the table-specific reuse notices and public links in a browser for row 14, CDC opioid dispensing rates?

Ruling: Approved. I authorize access, analysis, machine-learning use, and redistribution of CDC’s published county opioid dispensing aggregates for SubstanceNet. Accept the supplied browser documentation and proceed with the row-14 access test. Official CDC Archive pages are authorized for historical editions, with their archive status recorded.

Preserve the original values, definitions, units, geography, and caveats. Retain CDC/IQVIA attribution, the nonendorsement disclaimer, and notice that the originals are available free from CDC. Label derived outputs as SubstanceNet calculations and retain the source observations separately.

Record the geographic-attribution change in 2019. Resolve the conflicting year labels before using the archived 2019 table. That issue does not block testing the current edition or other verified years.

Register the documentation, perform the access test, and record results and technical failures in STATUS.md and the access record. Do not reopen this permission question solely because IQVIA is credited, a separate IQVIA license is absent from the page, or the droplet cannot read a documentation page.

Acted on: 2026-12-03, 1454baf.

[Full record](docs/history/questions-001-037.md#q-011-ruled).

## Q-012 (ruled)

Question: Will you check the public table notices and access links for row 15, CDC buprenorphine and naloxone dispensing rates, in a signed-out browser?

Ruling: Approved. I authorize access, analysis, machine-learning use, and redistribution of CDC’s published state buprenorphine and naloxone dispensing aggregates for SubstanceNet. Accept the supplied browser documentation and perform the two access tests separately.

Preserve the original values, definitions, units, geography, and caveats. Retain CDC/IQVIA attribution, the nonendorsement disclaimer, and notice that the originals are available free from CDC. Label derived outputs as SubstanceNet calculations and retain the source observations separately.

Preserve state-level and prescriber-location attribution, the exclusion of pain-specific buprenorphine formulations, and the exclusion of over-the-counter naloxone. Do not represent a state observation as an independently measured county value.

Register the documentation and record test results and technical failures in STATUS.md and the access record. Do not reopen this permission question solely because IQVIA is credited or a separate IQVIA license is absent from the page.

Acted on: 2026-12-03, 1454baf.

[Full record](docs/history/questions-001-037.md#q-012-ruled).

## Q-013 (ruled)

Question: May SubstanceNet redistribute the signed-out DEA NFLIS-Drug public data publications in row 21 at no charge while retaining DEA’s condition on distribution for a fee?

Ruling:Approved, option (a). SubstanceNet may reproduce and redistribute the signed-out NFLIS-Drug public archives without charge. Retain the DEA citation and restriction on distribution for a fee with the files; do not grant broader downstream rights. The held 2022 ZIP may be published after the ordinary evidence checks. This authorizes the public archive route, not the registered query system.

Acted on: 2026-12-03, 4a56c46.

[Full record](docs/history/questions-001-037.md#q-013-ruled).

## Q-014 (ruled)

Question: Will you provide the two older CBP nationwide drug seizures releases and their data dictionary by hand if row 23 is selected for collection?

Ruling:Approved, option (a). If row 23 is selected for collection, I will provide the original FY19–FY22 and FY20–FY23 CSVs and the December 2022 data dictionary, with public addresses and retrieval times. Record this as a conditional manual task. No download is required now. Preserve the existing Ready finding and continue other work.

Acted on: 2026-12-03, 4a56c46.

[Full record](docs/history/questions-001-037.md#q-014-ruled).

## Q-015 (ruled)

Question: May SubstanceNet use and publish the released row 24 CDC AtlasPlus county HIV diagnosis and state acute hepatitis C exports under CDC’s substantive-content and free-source notice conditions?

Ruling:Approved, option (a). Authorize the county-year HIV diagnosis and state-year acute hepatitis C export tests and publication of their released values. Preserve the original observations, geography, periods, labels, suppression and unavailability markers, and caveats. Retain attribution, nonendorsement, and the notice that the originals are available free from CDC. Identify derived outputs separately as SubstanceNet calculations. Proceed without another permission request for these same conditions.

Acted on: 2026-12-03, 4a56c46.

[Full record](docs/history/questions-001-037.md#q-015-ruled).

## Q-016 (ruled)

Question: May SubstanceNet use the primary care and mental health shortage designation files in row 27 under the Open Database License 1.0 identified in the HRSA Data Warehouse catalog record?

Option (a) covers the two HRSA primary care and mental health shortage designation listings.

Ruling:(a) Apply the [warehouse license](https://healthdata.gov/d/b9j7-b9an) to these files, retain its notices and comply with its share-alike condition where applicable.

Acted on: 2026-12-03, 4a56c46.

[Full record](docs/history/questions-001-037.md#q-016-ruled).

## Q-017 (ruled)

Question: Should row 36 retain BEA's discontinued county table CAINC35 as a candidate for personal current transfer receipts by type?

Ruling:Approved, option (a). Retain CAINC35 as a historical candidate in the fixed-source-list proposal. Investigate a permitted official archive route and verify its actual coverage. Leave unpublished later periods absent. Do not substitute total transfers for transfer-type detail. This retains the candidate; it does not approve the complete source list or begin collection.

Acted on: 2026-12-03, c8c95db.

[Full record](docs/history/questions-001-037.md#q-017-ruled).

## Q-018 (ruled)

Question: Will you check the county-file inventory and reuse notices for row 45, Eviction Lab, in a signed-out browser?

Ruling:Approved, option (a). I will provide a signed-out browser capture of the county-file inventory and public reuse notices. Treat this as a documentation task, not acceptance of an unknown license or authorization to download data. Keep the documentation handoff pending until the capture is received and registered. Review it when supplied and continue other sources meanwhile. Saved page: https://raw.githubusercontent.com/LukeJamesMiller/SubstanceNet/refs/heads/main/Eviction%20Lab%20Data%20Downloads.html

Acted on: 2026-12-03, 5ba3049.

[Full record](docs/history/questions-001-037.md#q-018-ruled).

## Q-019 (ruled)

Question: May the row 46 FBI Crime Data Explorer tests follow the download service’s temporary signed links in memory and record the storage addresses without their credential values?

Ruling:Approved, option (a). Follow temporary download links issued by the official FBI download service for the specified Arrest Master File and Vermont incident-archive tests. Handle signed query values only in memory. Record the unsigned broker request, destination host and path, retrieval time, and a redaction label. Keep the 10 MB test limit. Do not publish live signed links or use the website’s embedded API key.

Acted on: 2026-12-03, c8c95db.

[Full record](docs/history/questions-001-037.md#q-019-ruled).

## Q-020 (ruled)

Question: Will you perform one guestbook download by hand to test the row 51 MIT Election Lab county presidential returns?

Ruling:Approved, option (a), subject to my personal acceptance of the displayed guest terms. I will complete the guestbook myself and supply the original version 17 returns CSV, file ID 13256842, if it is at most 10 MB, together with the public terms and retrieval provenance. Do not submit personal information on my behalf. Keep the file test pending until the original is received and validated. No account registration or separate API agreement is authorized. File is at: https://github.com/LukeJamesMiller/SubstanceNet/blob/main/dataverse_files.zip

License/Data Use Agreement
Our Community Norms as well as good scientific practices expect that proper credit is given via citation. Please use the data citation shown on the dataset page.

Creative Commons CC0 1.0 Universal Public Domain Dedication.  CC0 1.0

Name
Luke James Miller
Email
ljmbm5@umsystem.edu
Institution
University of Missouri--Kansas City
Position
NSF NRT Fellow


Version 17 is here: https://raw.githubusercontent.com/LukeJamesMiller/SubstanceNet/refs/heads/main/countypres_2000-2024.tab

accessed 202612031415

Acted on: 2026-12-03, 01517e8.

[Full record](docs/history/questions-001-037.md#q-020-ruled).

## Q-021 (ruled)

Question: May the row 53 Opportunity Insights Social Capital Atlas documentation test follow temporary signed storage redirects in memory without publishing their query strings?

Ruling:Approved, option (a). Follow the official package’s signed redirects for its license and README after checking the destination rules. Keep signed query values in memory only. Record the unsigned public request, destination host and path, retrieval time, response hash, and a withheld-query label. Read and report the actual terms. This ruling does not accept an unknown license or authorize county-data downloads.

Acted on: 2026-12-03, 5ba3049.

[Full record](docs/history/questions-001-037.md#q-021-ruled).

## Q-022 (ruled)

Question: May SubstanceNet test and distribute the row 59 FHWA National Highway System data with each vintage’s original metadata included unchanged in every transfer?

Ruling: Approved, option (a). Authorize testing and distribution of the May 2024 and August 2025 NHS vintages. Include each vintage’s complete original metadata, unchanged, with every full or partial distribution. Preserve the required acknowledgment. A citation alone does not replace the metadata requirement. Proceed with the one-feature access test.

Acted on: 2026-12-03, c8c95db.

[Full record](docs/history/questions-001-037.md#q-022-ruled).

## Q-023 (ruled)

Question: May the row 60 Meta Social Connectedness Index header test follow the January 2026 county file’s temporary signed redirect in memory without publishing its query string?

Ruling:Approved, option (a). Follow the January 2026 file’s temporary signed redirect for a HEAD request only, after checking the destination rules. Keep the signed query in memory and record sanitized provenance. Do not download the data body or include 2026 observations. Preserve the separate historical-route failures and do not repeat the already failed October 2021 request without a new lead.

Acted on: 2026-12-03, 12fff67.

[Full record](docs/history/questions-001-037.md#q-023-ruled).

## Q-024 (ruled)

Question: If row 56 is selected, how should SubstanceNet preserve the LEHD origin-destination files given their size?

Ruling:Approved, option (c), modified to use GitHub Release assets for the original compressed files. Keep the collector, file manifest, source and release URLs, sizes, checksums, and provenance in the Git repository.

Inventory the files, calculate the total size, and prepare automated downloading and publication now. Once the source list is approved, download, verify, and publish the selected files automatically. Organize releases within GitHub’s asset limits. Preserve the original files without filtering job types or replacing observations with aggregates.

No manual downloads or separate storage-provider decision are required. Record any concrete capacity or platform failure in STATUS.md, identifying the affected operation and required remedy. Continue unaffected work.

Acted on: 2026-12-03, 12fff67.

[Full record](docs/history/questions-001-037.md#q-024-ruled).

## Q-025 (ruled)

Question: Should row 58 remain a candidate as a historical ACS county-to-county migration series ending with the 2016–2020 estimates?

Ruling:Approved, option (a). Retain the original county-to-county migration product in the fixed-source-list proposal through the final 2016–2020 estimates. Leave later county-pair observations absent. Do not substitute previous-state identifiers or carry historical values forward. This retains the candidate; it does not approve the full source list or start collection.

Acted on: 2026-12-03, 4a56c46.

[Full record](docs/history/questions-001-037.md#q-025-ruled).

## Q-026 (ruled)

Question: May SubstanceNet test and publish the original row 48 CDC Social Vulnerability Index county files under CDC’s substantive-content and free-source notice conditions?

Ruling:Approved, option (a). Authorize the direct county-file test and publication under the stated CDC conditions. Preserve original observations, geography, notices, and edition-specific attribution, including applicable LandScan attribution. State that the originals are available free from CDC and identify derived outputs separately as SubstanceNet calculations. Proceed with the small 2022 District of Columbia test. This does not authorize systematic Esri retrieval or extend LandScan’s license to the entire file.

Acted on: 2026-12-03, 4a56c46.

[Full record](docs/history/questions-001-037.md#q-026-ruled).

## Q-027 (ruled)

Question: Will you test BEA’s listed historical CAINC35 county transfer receipts archive for row 36 by hand?

Option (a) is a signed-out manual test only. Record the CAINC35 address, time, notices and size. Accept no agreement. Request only headers and notices above 10 MB.

Ruling: option a.  It's here: https://github.com/LukeJamesMiller/SubstanceNet/blob/main/CAINC35.zip

Acted on: 2026-12-03, f1a3db8.

[Full record](docs/history/questions-001-037.md#q-027-ruled).

## Q-028 (ruled)

Question: Will you test the row 45 Eviction Lab county modeled-estimates CSV by hand?

Option (a) tests the unchanged county modeled-estimates CSV from the signed-out Eviction Lab directory. Check the README and codebook. Stop for additional restrictions or above 10 MB. Do not use the legacy email form.

Ruling: option a.  It's here: https://raw.githubusercontent.com/LukeJamesMiller/SubstanceNet/refs/heads/main/county_eviction_estimates_2000_2018.csv

Acted on: 2026-12-03, f1a3db8.

[Full record](docs/history/questions-001-037.md#q-028-ruled).

## Q-029 (ruled)

Question: May SubstanceNet test and redistribute the row 53 Opportunity Insights Social Capital Atlas county file subject to Meta’s license?

Option (a) requires the Meta license with every redistribution of the Atlas county data, both citations, lawful use, no implied endorsement and no use that could identify an individual. Check destination rules and handle signed redirects in memory under Q-021.

Ruling:option a

Acted on: 2026-12-03, f1a3db8.

[Full record](docs/history/questions-001-037.md#q-029-ruled).

## Q-030 (ruled)

Question: If row 18 is selected, how should SubstanceNet preserve the CMS Medicare Part D prescriber files given their size?

Option (a) publishes the unchanged CMS Medicare Part D prescriber originals as public GitHub Release assets. Keep addresses, sizes, hashes and provenance in Git.

Ruling: option a

Acted on: 2026-12-03, 01517e8.

[Full record](docs/history/questions-001-037.md#q-030-ruled).

## Q-031 (ruled)

Question: If row 47 is selected, how should SubstanceNet preserve the ACS 5-year county tables given the size of the national originals?

Option (a) publishes original ACS Summary Files as public GitHub Release assets. Split oversized files losslessly. Keep ordered part manifests, reassembly code, hashes, addresses and provenance in Git.

Ruling: option a

Acted on: 2026-12-03, 01517e8.

[Full record](docs/history/questions-001-037.md#q-031-ruled).

## Q-032 (ruled)

Question: If row 29 is selected, how should SubstanceNet preserve the CMS Provider of Services file?

Option (a) publishes the unchanged CMS Provider of Services originals as public GitHub Release assets. Retain addresses, sizes, hashes and manifests in Git. Split oversized assets losslessly if needed.

Ruling:a

Acted on: 2026-12-03, 8fdd5c6.

[Full record](docs/history/questions-001-037.md#q-032-ruled).

## Q-033 (ruled)

Question: If row 50 is selected, how should SubstanceNet preserve the historical FCC Form 477 fixed broadband deployment releases?

Option (a) publishes unchanged historical FCC Form 477 deployment originals as public GitHub Release assets. Split oversized files losslessly. Keep source and asset addresses, sizes, hashes and reassembly instructions in Git. This does not cover later Broadband Data Collection files.

Ruling:a

Acted on: 2026-12-03, 8fdd5c6.

[Full record](docs/history/questions-001-037.md#q-033-ruled).

## Q-034 (ruled)

Question: Which initial source list do you approve, including the disposition of the eight technically Deferred candidates in the [fixed-source-list proposal](access_test/FIXED_SOURCE_PROPOSAL.md)?

Ruling: Under the owner decision in `288902b`, collect the 52 Ready rows and any of the eight recovery rows that meet Ready criteria in one bounded pass. Keep unresolved rows outside this collection without rejecting them permanently. Keep row 31 Out. Record the exact list in section 3 and begin collection without another approval.

Acted on: 2026-12-03, owner decision `288902b`.

[Full record](docs/history/questions-001-037.md#q-034-ruled).

## Q-035 (ruled)

Question: Will you supply the 19 remaining depositor originals for row 51, MIT Election Lab county presidential returns, through the Harvard Dataverse guestbook?

Ruling: Use the three validated version 17 originals only. Cancel the request for the 19 files from versions 1–16. Do not replace version 17 with version 20 or a later release.

Acted on: 2026-12-03, 29ffead.

[Full record](docs/history/questions-001-037.md#q-035-ruled).

## Q-036 (ruled)

Question: Will you supply the second county CSV listed by Eviction Lab for row 45 through the signed-out browser route?

Ruling:Approved, option (a). I will supply county_proprietary_2000_2018.csv, county_eviction_estimates_codebook.xlsx, and README_estimating_eviction.txt from Eviction Lab’s public directory, with their public addresses and retrieval times. Record this as an approved manual handoff. Once supplied, register the originals and collect the second county product under the applicable existing authorization, preserving its distinction from the modeled estimates. Continue other authorized work while the files are pending.

[Full record](docs/history/questions-001-037.md#q-036-ruled).

## Q-037 (ruled)

Question: Will you supply the CDC county opioid dispensing CSV export for 2019–2024 in row 14 through the public browser control?

Ruling:Approved with a different official retrieval route. Use the unchanged CDC county-map JSON supplied in SubstanceNet_Collection_Handoff.zip, together with its source page and provenance. Its public address is https://www.cdc.gov/overdose-prevention/modules/rx-dispensing/county-opioid-dispensing.json. This covers the requested 2019–2024 county observations under Q-011. Preserve the original JSON, actual publication and retrieval dates, source notes, and unavailable-data markers. Any CSV generated from it must be labeled derived. Register the supplied originals and close the manual CSV handoff; no duplicate browser export or version comparison is required.

[Full record](docs/history/questions-001-037.md#q-037-ruled).
## Q-038 (ruled)

Asked: 2026-12-04

Question: Will you supply a repository-scoped GitHub Release credential through `SUBSTANCENET_RELEASE_TOKEN` for the already approved Release uploads?

Options: (a) Supply a token with Contents write access limited to `LukeJamesMiller/SubstanceNet` in the collector environment; do not put it in Git, a question response, or a command line. (b) Defer supplying the credential; staging can continue but no Release assets can be published through the prepared uploader.

Recommendation: Choose (a). The supervisor publishes Git commits, but the collector has no environment credential for the separate Release API.

Blocked: Automated Release publication for rows 18, 29, 47, 50 and 56. This does not reopen their storage decisions.

Done meanwhile: Staged and verified all 12 Alabama 2017 LEHD origin-destination files (38,734,133 compressed bytes) from Census. Other sources and further staging can proceed.

Ruling:Authorized. Reuse my existing GitHub API credential for the already
approved Release uploads. A newly created or separately dedicated token
is not required if the existing credential has the necessary access to
LukeJamesMiller/SubstanceNet.

Use SUBSTANCENET_RELEASE_TOKEN when supplied through the environment.

Once the credential is available, proceed with the approved publication
for rows 18, 29, 47, 50 and 56. Preserve the existing storage rulings.
Mark Q-038 resolved after successful authenticated publication.

If publication fails, report the exact technical failure in STATUS.md,
distinguishing a missing credential from an authentication failure or
insufficient repository permission where the response establishes that
distinction. Continue all other unblocked work.

## Q-039 (ruled)

Asked: 2026-12-09

Question: How should SubstanceNet handle public distribution of row 9 CDC WONDER originals containing explicit zero counts while retaining the approved zero-inclusive collection?

Options: (a) Keep affected originals private pending written CDC clarification on publication of explicit zeros; publish only collection code, settings, hashes and non-disclosing coverage meanwhile. (b) Keep the affected originals private and authorize a separately labeled public derivative that withholds all cells representing nine or fewer deaths and associated rates or statistics, without distinguishing zero from other withheld counts; document the exception to whole-original publication.

Recommendation: Choose (a) until CDC clarifies the scope. The 2018 national annual export contains 1,169 explicit zero death counts, and the [accepted D176 agreement](collection_records/wonder/d176-agreement.txt) says: “Not present or publish statistics representing nine or fewer births or deaths, including rates based on counts of nine or fewer births or deaths, in figures, graphs, maps, tables etc.”

Blocked: Public distribution of affected originals or derivatives. This does not reopen authorization to use CDC WONDER or collect the approved data.

Done meanwhile: Validated the droplet browser route and a two-row annual pilot. Staged the national 2018 annual drug-overdose and alcohol-induced export privately. Continue remaining jobs without reconstructing suppressed values.

Ruling:  Adopt option (c): apply CDC's documented, dataset-specific suppression
policy effective May 2023 and preserve explicit zeros released by CDC.

I authorize public distribution of row 9 original exports containing
explicit zero death counts returned by CDC WONDER, while retaining all
source-applied suppression, reliability flags, citations, and caveats.

Basis:

- The D176 documentation states that suppression changed in May 2023
  to counts of one through nine, and that zero counts were suppressed
  before that change.
- The MCOD 1999–2020 documentation describes the same policy change.
- WONDER's FAQ permits redistribution of its public-use information
  and directs users to dataset-specific suppression documentation.

Read the general agreement's "nine or fewer" wording in light of
that explicit dataset-specific policy. Record the wording inconsistency
and this owner interpretation. Do not describe it as a separate CDC
clarification or waiver.

Preserve zeros only where CDC explicitly returned a zero. Never infer
zero from a missing row, blank value, or suppression marker. Preserve
all source-suppressed cells without reconstructing their values.

Do not replace CDC-released zeros with missing or withheld values
solely because of the general agreement wording already considered
in this ruling.

Continue the approved annual and monthly collection and publish
completed originals under the existing storage decisions. Preserve
the original bytes and existing provenance.

Retain the supporting documentation in the source record:
https://wonder.cdc.gov/wonder/help/mcd-provisional.html
https://wonder.cdc.gov/wonder/help/mcd.html
https://wonder.cdc.gov/wonder/help/faq.html
https://wonder.cdc.gov/datause.html

Update STATUS.md and the collection progress table to reflect this
ruling. Do not reopen Q-039 on the same evidence. Bring materially new
CDC guidance that contradicts this interpretation back to me.

Acted on: 2026-12-09, b0ab0f3e.

## Q-040 (ruled)

Asked: 2026-12-10

Question: May row 46, FBI Crime Data Explorer, extend Q-019’s in-memory handling of temporary signed download links from the two access tests to collection of the selected Arrest Master Files and incident archives?

Options: (a) Use the official FBI broker to size and retrieve selected whole originals, including a predecessor once verified. Check destination access rules. Keep signed queries in memory only. Record the unsigned broker request, destination host and path, withheld-query label, retrieval time, byte count and digest. Do not use the embedded API key. (b) Keep Q-019 limited to its named tests. Seek unsigned originals or authorized archival copies; unverified or inaccessible files stay absent.

Recommendation: Choose (a). The [inventory](collection_records/fbi-crime/selector-inventory/FINDINGS.md) identifies nine national arrest and 428 state/DC incident choices for 2017–2025, but only the broker has demonstrated access to these ZIPs.

Blocked: Sizing and collecting originals through the signed route. This decision does not select a predecessor or authorize a new storage location.

Done meanwhile: Verified the two known lengths (41,427,661 bytes combined) and reproduced the inventory. The other 435 sizes are unknown. No broker collection request was made. Other sources continue.

Ruling: (a) Use the official FBI broker to size and retrieve selected whole originals, including a predecessor once verified. Check destination access rules. Keep signed queries in memory only. Record the unsigned broker request, destination host and path, withheld-query label, retrieval time, byte count and digest. Do not use the embedded API key.

Acted on: 2026-12-10, 15f8434a.

## Q-041 (ruled)

Asked: 2026-12-10

Question: Do you accept the Internet Archive access agreement, including its indemnification condition, for using Wayback-recovered HRSA health center site files in the public row 28 snapshot?

Options: (a) Accept the archive access conditions for this research use and publish the HRSA originals and derived tables under the existing HRSA direct-file notice, citing the Internet Archive as the recovery route. (b) Do not proceed under these conditions; keep the two files out of the public snapshot and seek copies through another authorized route. The [saved agreement](collection_records/hrsa-sites/archive-recovery/ia-terms-metadata-response.json) states: “Access to the Archive’s Collections is provided at no cost to you and is granted for scholarship and research purposes only.” It also states: “You agree to indemnify and hold harmless the Internet Archive and its parents, subsidiaries, affiliates, agents, officers, directors, and employees from and against any and all liability, loss, claims, damages, costs, and/or actions (including attorneys’ fees) arising from your use of the Archive’s services, the site, or the Collections.” These are archive access conditions, not an Internet Archive license to HRSA data.

Recommendation: I have no basis to decide whether you can accept the indemnity. The decision affects 15,022 March 2021 and 18,640 November 2025 site records; no manual transfer is requested.

Blocked: Public registration of the two Wayback copies and further row 28 retrievals under these archive terms. The general authorization to seek historical publisher files at archives remains in force.

Done meanwhile: Verified both original hashes and reconstructed all native fields of the two address tables and the workbook dictionary privately. Other approved sources and independent archive routes can proceed.

Ruling:(a) Accept the archive access conditions for this research use and publish the HRSA originals and derived tables under the existing HRSA direct-file notice, citing the Internet Archive as the recovery route.

Acted on: 2026-12-10, 78ee794e.

## Q-042 (ruled)

Asked: 2026-12-10

Question: Do you accept the Internet Archive access agreement for retrieving archived CDC provisional county overdose counts in row 10 for this research use?

Options: (a) Accept the agreement for this source and test the [December 7, 2022 capture of the CDC CSV](https://web.archive.org/web/20221207211649id_/https://data.cdc.gov/api/views/gb4e-yj24/rows.csv?accessType=DOWNLOAD) for the 36 missing ending months. (b) Do not use Wayback for row 10; pursue a permitted independent copy or leave those months absent. The [saved agreement](collection_records/hrsa-sites/archive-recovery/ia-terms-metadata-response.json) says: “You agree to indemnify and hold harmless the Internet Archive and its parents, subsidiaries, affiliates, agents, officers, directors, and employees from and against any and all liability, loss, claims, damages, costs, and/or actions (including attorneys’ fees) arising from your use of the Archive’s services, the site, or the Collections.” Q-041 covered the HRSA health center sites, not the CDC table.

Recommendation: I have no basis to decide whether you can accept indemnification for this use. The index identifies the publisher CSV, not its internal dates.

Blocked: Wayback retrieval for row 10 only. Q-009 continues to authorize publication of the released CDC values under CDC’s conditions.

Done meanwhile: Verified 72 of the 108 requested ending months in the saved original. Located an independent DataLumos project; its public project page returned HTTP 403. No archive payload was collected.

Ruling:(a) Accept the agreement for this source and test the [December 7, 2022 capture of the CDC CSV](https://web.archive.org/web/20221207211649id_/https://data.cdc.gov/api/views/gb4e-yj24/rows.csv?accessType=DOWNLOAD) for the 36 missing ending months.

Acted on: 2026-12-10, 2d1fed8c.

## Q-043 (ruled)

Asked: 2026-12-10

Question: Do you accept the Internet Archive access agreement for recovering historical HRSA primary care and mental health shortage designation listings in row 27?

Options: (a) Accept for this research use. Test the [indexed HRSA listings](collection_records/hrsa-shortage-areas/archive-recovery/replay-candidates.json), starting with the two September 2024 PDF captures, and register only verified publisher observations under Q-016. (b) Do not use Wayback for these listings. Seek permitted independent copies and leave unrecovered dates absent. The [saved agreement](collection_records/hrsa-shortage-areas/archive-recovery/evidence/archive-published-terms-metadata.body) states: “You agree to indemnify and hold harmless the Internet Archive and its parents, subsidiaries, affiliates, agents, officers, directors, and employees from and against any and all liability, loss, claims, damages, costs, and/or actions (including attorneys’ fees) arising from your use of the Archive’s services, the site, or the Collections.”

Recommendation: I have no basis to decide whether you can accept this obligation. Q-041 applies to health center sites, not shortage designations.

Blocked: Wayback payload retrieval for row 27. The existing October 2024 HRSA listings and their publisher license remain unaffected.

Done meanwhile: Verified 11 distinct indexed targets at four HRSA file addresses. Their capture dates do not establish the internal reporting dates. No archive payload was requested.

Ruling: (a) Accept for this research use. Test the [indexed HRSA listings](collection_records/hrsa-shortage-areas/archive-recovery/replay-candidates.json), starting with the two September 2024 PDF captures, and register only verified publisher observations under Q-016. 

Acted on: 2026-12-10, 2d1fed8c.

## Q-044 (ruled)

Asked: 2026-12-10

Question: Do you accept the Internet Archive access agreement for recovering dated HUD Comprehensive Housing Affordability Strategy county files for row 43?

Options: (a) Accept for this research use and test the [2016–2020 county ZIP capture](https://web.archive.org/web/20241113044921id_/https://www.huduser.gov/portal/datasets/cp/2016thru2020-050-csv.zip), checking its internal notices and coverage before publication. (b) Do not use Wayback for row 43; seek a permitted publisher copy and leave unverified periods absent. The [saved agreement](collection_records/hrsa-sites/archive-recovery/ia-terms-metadata-response.json) says: “You agree to indemnify and hold harmless the Internet Archive and its parents, subsidiaries, affiliates, agents, officers, directors, and employees from and against any and all liability, loss, claims, damages, costs, and/or actions (including attorneys’ fees) arising from your use of the Archive’s services, the site, or the Collections.” This is an archive access condition, not a license to HUD data.

Recommendation: I have no basis to decide whether you can accept this obligation. The header advertises a 16,737,383-byte ZIP but does not establish which observations it contains.

Blocked: Retrieving dated row 43 county files through Wayback. No manual transfer is requested.

Done meanwhile: Verified the [HUD selector and header evidence](collection_records/hud-chas/archive-recovery/HANDOFF.md). The 3,221 previously collected county features remain undated.

Ruling: I accept the Internet Archive Access aggreement for all queries related to substance net.

Acted on: 2026-12-10, owner decision `9efd0b48`.
