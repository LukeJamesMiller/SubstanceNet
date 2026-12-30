# Questions

## Q-001 (ruled)

Asked: 2026-12-02

Question: Are the separate [Census Data API terms](https://www.census.gov/data/developers/about/terms-of-service.html) acceptable for the alternate API route to row 2, Census county population estimates?

Options: (a) Do not authorize the API agreement for row 2. Both the county totals and the suggested county age, sex, and race files are available without it. (b) Authorize the agreement for row 2. It says, “You may not modify or falsely represent content accessed through the API and still claim the source is the Census Bureau.” It also says, “You agree to indemnify and hold harmless the Census Bureau, its contractors, employees, agents, and the like from and against any and all claims and expenses including attorney's fees, arising out of your use of the API, including but not limited to violation of this Agreement.” Approval would not itself make the API test possible. The [published route](https://www.census.gov/data/developers/data-sets/popest-popproj/popest.html) requires a personal key in the URL. The exact request address would disclose that key. No API request can be made that way. A test would still need a permitted credential transport, a readable robots policy, and a key from Luke in `CENSUS_API_KEY`.

Recommendation: (a). Two public file requests already returned the requested products. Neither file needs an agreement or a credential.

Blocked: Acceptance of the API agreement for row 2. No bulk file access or other candidate access test waits on this decision.

Done meanwhile: Verified both District of Columbia files for Vintage 2025. Saved the API terms without accepting them. Recorded the reply to the API robots request. Did not register for a key.

Ruling:(a). If a vintage in the collection period exists only through the API, write a new question.


Three rules for every source:
1. When one route passes and needs nothing from me, the source is Ready. Record every other route and its terms in the access record. Write a question about another route only when it holds data that the passing route lacks.
2. When a request carries a key or a token, record the request with the name of the environment variable in place of the value. A key in the request address does not block a route.
3. When a robots request returns no robots file, record the reply. A reply with status 404 means the host sets no robots rule. After any other reply, use another route of the source if one passes. Write a question if none does.

Acted on: 2026-12-02, b59f741.

## Q-002 (ruled)

Asked: 2026-12-02

Question: Will you check the public HUD User access instructions in a browser to establish a permitted route to the HUD-USPS ZIP Code Crosswalk in row 4?

Options: (a) Check the [HUD User robots address](https://www.huduser.gov/robots.txt), the [crosswalk file page](https://www.huduser.gov/portal/datasets/usps_crosswalk.html), and the [crosswalk API documentation](https://www.huduser.gov/portal/dataset/uspszip-api.html). Provide the public policy text, its address and retrieval time, and any official route that supplies the quarterly ZIP-to-county address ratios. If a page is unavailable, report that instead. Do not register, accept terms, provide credentials, or download data for this check. (b) Leave the HUD product blocked. The separate Census Bureau product remains accessible, but it measures decennial ZCTA intersections, not quarterly USPS address ratios.

Recommendation: (a). Two ordinary requests for the HUD User robots file returned HTTP 202 with zero bytes. Neither HUD metadata catalog identified another crosswalk route.

Blocked: The HUD-specific terms, redistribution check, release inventory, and test fetch for row 4. A token alone would not resolve the missing policy. If the only passing route needs an account and token, the credential to supply for an API test would be `HUD_USER_API_TOKEN` in the environment. It is not requested now.

Done meanwhile: Retrieved the 2010 Census Bureau relationship file with 44,410 distinct ZCTA–county pairs. Confirmed the separate 2020 file by its headers and its published layout. The Census Bureau route needs neither an account nor a ruling.

Ruling: Neither option. I registered at HUD User and accept the HUD User API Terms of Service. HUD_API_TOKEN is the variable it is saved under. Test the API route for row 4. Send the token in the Authorization header. Leads: the endpoint is https://www.huduser.gov/hudapi/public/usps, the documentation is https://www.huduser.gov/portal/dataset/uspszip-api.html, and the terms are https://www.huduser.gov/portal/dataset/api-terms-of-service.html. If the droplet cannot read the documentation or the terms, write a question, and I will save those pages by hand.

Two rules for every source. The first replaces rule 3 of Q-001.
1. Read a robots reply as RFC 9309 does. Follow a robots file that the host serves. Status 400 to 499, or a reply that holds no robots rules, means the host sets no robots rule. Status 500 to 599, or a failed connection, blocks the host until a later request succeeds. Record every reply.
2. Send this User-Agent header with every request: SubstanceNet-collector (research dataset; University of Missouri-Kansas City). 

Acted on: 2026-12-02, 40dd342.

## Q-003 (ruled)

Asked: 2026-12-02

Question: Will you request a current public HUD file index for the later Continuum of Care boundaries in row 5 that the working HUD GIS services lack?

Options: (a) Ask the HUD GIS Helpdesk, listed in [HUD's catalog](https://data.hud.gov/data.json), for the official annual boundary file locations and their reuse notices, including FY 2024 and any releases for FY 2023 and FY 2025. Supply the public links or report that none are available. No account, fee, terms acceptance, or data download is requested. (b) End the search for another route. Keep the passing HUD GIS services in the access record. Mark FY 2024 unavailable for collection by those routes, and FY 2023 and FY 2025 unverified as distinct boundary years. Do not substitute another year's polygons.

Recommendation: (a). HUD describes 387 FY 2024 polygons in its [published metadata](https://www.arcgis.com/sharing/rest/content/items/c930d736b1764c259371fc7111e02740/info/metadata/metadata.xml?format=default). The [HUD Exchange file index](https://www.hudexchange.info/programs/coc/gis-tools/) returned HTTP 404, and the hosted ArcGIS terms do not establish an unrestricted file route.

Blocked: Access to the later editions, not the row's Ready result on HUD's own GIS server. This question does not ask for an exception to the redistribution rules.

Done meanwhile: Tested two polygon queries for `DC-500`. The [Community Assessment Reporting Tool](https://egis.hud.gov/arcgis/rest/services/cart/CARTMapService/MapServer/4) serves 3,118 feature records labeled 2016 through 2022. Of the records labeled 2022, 384 carry a January 2023 vintage date. They were not recoded as FY 2023.

Ruling:(a), changed. I did not contact the helpdesk. I opened https://www.hudexchange.info/programs/coc/gis-tools/ in a browser on 12/2/2026 17:06. National boundary files: https://files.hudexchange.info/resources/documents/CoC_GIS_National_Boundary_2023.zip, [[2024 link]](https://files.hudexchange.info/resources/documents/CoC_GIS_National_Boundary_2024.zip), [[2025 link]](https://files.hudexchange.info/resources/documents/CoC_GIS_National_Boundary_2025.zip). Test them.

Acted on: 2026-12-03, 5671724.

## Q-004 (ruled)

Asked: 2026-12-02

Question: Will you check the public access instructions for row 7, NCHS Urban-Rural Classification Scheme for Counties, in a browser?

Options: (a) Open the [CDC robots address](https://www.cdc.gov/robots.txt) and the [National Center for Health Statistics classification page](https://www.cdc.gov/nchs/data-analysis-tools/urban-rural.html). If the latter has moved, start from the [address cited in CDC's catalog](https://www.cdc.gov/nchs/data_access/urban_rural.htm). On the public pages, look for the county assignment file links, edition and release dates, and notices about automated access, reuse and public redistribution. Supply the public addresses, exact policy text and retrieval time, or report which pages were unavailable. Do not sign in, accept terms, or download data. (b) Leave the county classification files blocked. Do not substitute classes extracted from a health outcome table.

Recommendation: (a). Three CDC hosts returned HTTP 403 for their robots files. The [CDC catalog search](https://data.cdc.gov/api/catalog/v1?search_context=data.cdc.gov&q=%22Classification+Scheme+for+Counties%22&limit=100) returned seven titles, all health outcome tables rather than county assignment files.

Blocked: Verification of the file license, the scheme editions held, and a permitted test fetch. The files would supply each county's published urbanization class, not a national death count by class. No credential is requested.

Done meanwhile: Recorded the robots replies and checked the CDC and HHS metadata catalogs. Confirmed that CDC reports provisional overdose deaths using the 2013 scheme. No classification or mortality data were downloaded.

Ruling:Neither option. Request these leads yourself. Page: https://www.cdc.gov/nchs/data-analysis-tools/urban-rural.html. 2023 file: https://ftp.cdc.gov/pub/Health_Statistics/NCHS/Datasets/OAE/urbanrural/NCHSUR2023_3156.csv. 2013 file: https://ftp.cdc.gov/pub/Health_Statistics/NCHS/Datasets/OAE/urbanrural/NCHSURCodes2013-Past-Version.xlsx. Reuse policy: https://www.cdc.gov/other/agencymaterials.html. If CDC refuses, write a question that lists the manual steps. Do not substitute classes from a health outcome table.

Acted on: 2026-12-03, 02a4ef0.

## Q-005 (ruled)

Asked: 2026-12-02

Question: Will you obtain the current public terms and route documentation for the county exports in row 9, CDC WONDER multiple cause of death, before deciding whether SubstanceNet can publish them?

Options: (a) Open the [data-use page](https://wonder.cdc.gov/datause.html) and the [multiple cause of death index](https://wonder.cdc.gov/mcd.html) in a browser. From the index, open the public help and agreement pages for databases covering January 2017 through December 2025. Check the [API help](https://wonder.cdc.gov/wonder/help/WONDER-API.html) for county access. Supply the public page text, addresses and retrieval times, including the rules for small counts, downstream reuse, attribution and automated access. Report any page you cannot read. Stop before agreeing, submitting a query or downloading data. (b) Leave the county overdose, alcohol-induced death and suicide exports untested. Do not substitute a national series or accept a license on the strength of a catalog entry.

Recommendation: (a). All three WONDER documentation requests returned HTTP 403. Two historical mortality records and one API record link to a [share-alike license](https://opendatacommons.org/licenses/odbl/odbl-10.txt); they do not establish which conditions apply to the county exports in the study period.

Blocked: Acceptance of any agreement and all three county test fetches. The catalog license says, “Any Derivative Database that You Publicly Use must be only under the terms of: i. This License; ii. A later version of this License similar in spirit to this License; or iii. A compatible license.” Neither option authorizes that condition or the unverified CDC data-use restrictions. If the retrieved terms require a publication decision, it returns to you before any data request. No credential is requested.

Done meanwhile: Checked the web-form and API leads. Found separate catalog evidence for drug-related causes, alcohol-related causes and injury intent. Preserved the publisher's three license declarations and the license text. No mortality data were requested or saved.

Ruling: Authorized. Accept CDC's data-use terms and conduct the county-level test fetches for overdose deaths by drug type, alcohol-induced deaths, and suicides through the documented web-form route.

I authorize SubstanceNet's use of the released mortality data for health statistical analysis, forecasting, and machine-learning research. My interpretation is that the robots.txt AI-training language addresses training on website content and does not prohibit these uses of the released data. Do not keep this source blocked or reopen this question solely because of that language.

Public redistribution is authorized subject to CDC's data-use conditions. Preserve suppression and reliability flags, source citations, footnotes, and caveats. Do not reconstruct or disclose suppressed counts. Record each release's coverage and provisional or final status. Apply the documented CDC terms; do not infer an ODbL requirement solely from catalog metadata.

Record Q-005 as authorized. Report the actual test results and any remaining technical access failure in STATUS.md and the access-test record. Continue other unblocked work if the county route remains technically inaccessible.

Acted on: 2026-12-03, a7bc75d.

## Q-006 (ruled)

Asked: 2026-12-02

Question: Will you supply public browser copies of the HUD User API Terms of Service and crosswalk API documentation for row 4, as provided in Q-002?

Options: (a) In a signed-out browser, open the [API Terms of Service](https://www.huduser.gov/portal/dataset/api-terms-of-service.html) and the [crosswalk API documentation](https://www.huduser.gov/portal/dataset/uspszip-api.html). Save the public wording of both pages, including any attribution, redistribution and rate-limit clauses and instructions for querying one ZIP Code and quarter. Give each page's address and retrieval time. Report any unavailable page. Do not send session details, credentials, an account page or a data download. (b) Leave the HUD API test on hold without these pages. The Census Bureau relationship files remain accessible but do not supply postal address ratios.

Recommendation: (a). The droplet received zero bytes from both pages. Public copies would allow the terms check and identify the smallest permitted request without exposing the token.

Blocked: The HUD-USPS ZIP Code Crosswalk API test and its quarterly coverage check. You already registered and accepted the terms. `HUD_API_TOKEN` is available in the environment; no new token or password is requested.

Done meanwhile: Applied the revised robots rule and User-Agent. The robots file, both requested pages and the crosswalk file guide all returned HTTP 202 with no body. No credential was sent and no HUD crosswalk data were fetched. The Census Bureau test already established 44,410 distinct ZCTA–county pairs in its 2010 file.

Ruling: Approved. My existing registration and acceptance of HUD's terms satisfy the required owner approval. Use HUD_API_TOKEN from the environment and proceed with the smallest ZIP Code-and-quarter API test and the quarterly coverage check. I authorize SubstanceNet's use and public redistribution of the returned crosswalk data.

Record the unavailable terms and documentation pages as documentation gaps. Do not require browser copies or another permission request solely because those pages returned empty responses. Record the actual API response, available attribution and rate-limit information, and remaining technical access problems.

Acted on: 2026-12-03, 2a309aa.

## Q-007 (ruled)

Asked: 2026-12-03

Question: Will you check the public HUD Exchange notices for the three later national boundary archives in row 5, HUD Continuum of Care boundary files?

Options: (a) Open the [GIS Tools page](https://www.hudexchange.info/programs/coc/gis-tools/) in a signed-out browser. Read the notices beside the 2023, 2024 and 2025 links and any linked reuse policy. Supply the public wording, page addresses and retrieval time. If the pages say nothing about reuse, report that; if a page fails, identify it. Do not download an archive, sign in, accept terms or contact the helpdesk. (b) Leave the later file route unapproved. Retain the three header results. The two passing HUD GIS services remain available but end at the 2022 year label.

Recommendation: (a). The file addresses work. What the droplet cannot read is the page that would show whether HUD's general public-domain rule has a file-specific exception or attribution notice.

Blocked: The terms finding for the 2023, 2024 and 2025 national ZIP files, not the Ready result on HUD's GIS server. No credential or manual data download is needed.

Done meanwhile: Tested all three addresses from Q-003. Each returned HTTP 200 with ZIP headers. They total 94,033,106 bytes. Each exceeds 10 MB, so none was downloaded. The [HUD Exchange policy address](https://www.hudexchange.info/website-privacy-policies/) and GIS Tools page both returned HTTP 404 on the droplet.

Ruling: Approved for the 2023, 2024 and 2025 national boundary archives. I authorize their access, use and public redistribution in SubstanceNet. Proceed using the official file addresses already identified. The unavailable HUD Exchange pages do not block this approval.

Record the existing successful header checks and available source notices. Apply the existing rule for test files larger than 10 MB; full archive downloads belong to the collection phase. No additional permission or manual browser copy is required to approve these three archives.

Acted on: 2026-12-03, 4da1d8b.


## Q-008 (ruled)

Asked: 2026-12-03

Question: Will you save the public CDC reuse and classification documentation for row 7, NCHS Urban-Rural Classification Scheme for Counties, in a browser?

Options: (a) In a signed-out browser, open the [CDC materials policy](https://www.cdc.gov/other/agencymaterials.html) and the [classification page](https://www.cdc.gov/nchs/data-analysis-tools/urban-rural.html). Save the public policy text and the text beside the 2013 workbook and 2023 CSV links. Include any linked file-specific terms, citation, and release dates. Give each page's address and retrieval time. Report any page you cannot read. Do not sign in, accept terms, or download either data file. (b) Leave the two county assignment files on hold. Keep the verified file addresses and sizes, but do not use classifications from a health outcome table.

Recommendation: (a). The file server answered at both addresses. Only the public documentation is needed to check whether the files may be fetched and republished.

Blocked: The terms finding and the first county assignment file download. If the terms require a publication decision, that decision returns to you before any data request. No credential is requested.

Done meanwhile: The two file header requests returned HTTP 200. The 2023 CSV was advertised at 160,645 bytes and the 2013 workbook at 180,735 bytes. The classification page and reuse policy both returned HTTP 403. No data file was downloaded.

Ruling: Approved for the 2013 workbook and 2023 CSV. I authorize their download, use and public redistribution in SubstanceNet. Proceed with the county-assignment file tests, validate the files, and record their classification years, coverage, citations and release information.

Record the HTTP 403 documentation failures as documentation gaps. Do not require browser copies or another permission request before fetching these approved files.

Acted on: 2026-12-03, b7a434b.


## Q-009 (ruled)

Asked: 2026-12-03

Question: May SubstanceNet publish row 10, CDC provisional county overdose counts, under the non-endorsement condition linked from the dataset's public-domain declaration?

Options: (a) Authorize use of the county table without implying federal endorsement. The [CDC dataset license](https://data.cdc.gov/api/views/gb4e-yj24.json) says “Public Domain U.S. Government.” Its [linked guidance](https://www.usa.gov/government-copyright) says, “You cannot use government materials in a way that implies endorsement by a government agency, official, or employee.” The next test would request one county and one 12-month-ending period without a token. (b) Decline use under this condition. Do not request county records from the API or export the table by file.

Recommendation: (a). The table has an explicit public-domain declaration. Publishing the source citation and making no claim of federal endorsement is consistent with the project's purpose.

Blocked: The row 10 data test. This decision concerns the named county table, not the separate CDC WONDER data-use agreement. No credential, signed agreement or manual data download is requested.

Done meanwhile: Verified the publisher's 17-column profile, technical notes and suggested citations. The current profile contains 235,800 records with ending dates from January 2020 through March 2026. The 2025 metadata cited January 2015, but it does not supply the missing county records. The CSV export answered a header request. No mortality values were requested from the data API.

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

## Q-010 (ruled)

Asked: 2026-12-03

Question: Will you make the three small row 9 CDC WONDER test exports in a browser since the droplet cannot open the county query forms?

Options: (a) Use the manual steps below for the access test only. (b) Leave the county exports unverified on technical grounds. Neither option changes the use authorization in [Q-005](#q-005-ruled).

1. Open the [multiple cause of death index](https://wonder.cdc.gov/mcd.html) and [data-use page](https://wonder.cdc.gov/datause.html). Record the listed databases covering 2017–2025, their stated coverage and whether CDC labels each final or provisional. Select a database covering 2019. Save the exact public agreement text, public page address and time of acceptance. Do not send cookies, session URLs or account details.
2. On the Request Form, choose Los Angeles County, California, as county of residence, 2019 as year of death, and deaths as the measure. Use CDC's documented overdose definition and one drug type identified by multiple cause. Submit that test alone and export the result as published. Record the exact selections, including the cause codes. The county, year and drug type are test inputs only.
3. For the same county and year, reset the cause filters and repeat once for the published alcohol-induced category. Reset them again and repeat once for suicide. Keep all other population groups together. If the form lacks a documented selection, report that instead of substituting one.
4. Supply the three original exports, each no larger than 10 MB, with the release label, public form address and retrieval time. Retain the citation, footnotes, suppression and reliability flags, and all caveats. Do not reconstruct a suppressed count or request extra cells to infer it. If access fails, report the step and message instead. No credential is requested.

Recommendation: (a). One county-year for each measure would show whether CDC returns county counts with the notices needed for publication.

Blocked: Verification of the county exports for overdose deaths by drug type, alcohol-induced deaths and suicides. No decision about machine learning, redistribution or catalog licensing is pending.

Done meanwhile: The [eight requests](../../access_test/row_09/requests-q005.json) all returned HTTP 403. The three form entry pages returned HTML denials before an agreement or a query could be submitted. No mortality data were obtained.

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

## Q-011 (ruled)

Asked: 2026-12-03

Question: Will you check the table-specific reuse notices and public links in a browser for row 14, CDC opioid dispensing rates?

Options: (a) Open the [CDC opioid dispensing maps](https://www.cdc.gov/overdose-prevention/data-research/facts-stats/opioid-dispensing-rate-maps.html) signed out. Under **County opioid dispensing rates**, inspect the source note, footnotes and any download link. Look for a link to the previous series. Check the notices for both editions, using the [CDC Archives 2018 county page](https://archive.cdc.gov/www_cdc_gov/drugoverdose/rxrate-maps/county2018.html) if needed. Record the exact public wording about IQVIA, reuse, redistribution, changes and citation. Include the public page and file addresses, the time, and whether an address is an archive copy. If a notice is absent or a page fails, say so. Do not sign in, accept an agreement, request permission from IQVIA or download county data. (b) Leave the county-table test on hold. No action is needed for other sources.

Recommendation: (a). The maps report rates derived from IQVIA data, not an independently licensed CDC data portal table. The [CDC policy excerpt](../../access_test/row_14/evidence/notice-rights.txt) distinguishes licensed material and says “You may not change the substantive content of the materials” and “You must state that the material is otherwise available on the agency website for no charge.” The table notices would show which conditions apply before any test or publication decision.

Blocked: The terms finding and first county-rate request. Ordinary citation and non-endorsement are already approved. A documentation check would not itself authorize an uncovered condition or substitution of an archive copy. No credential is requested.

Done meanwhile: CDC Search documents county maps for 2019–2024 covering approximately 98% of U.S. counties in each year. The CDC Archives sitemap lists county pages for 2006–2020, including 2016 and two years that overlap the current maps. The live map and both CDC website policy requests returned HTTP 403. No county table was requested.

Ruling: Approved. I authorize access, analysis, machine-learning use, and redistribution of CDC’s published county opioid dispensing aggregates for SubstanceNet. Accept the supplied browser documentation and proceed with the row-14 access test. Official CDC Archive pages are authorized for historical editions, with their archive status recorded.

Preserve the original values, definitions, units, geography, and caveats. Retain CDC/IQVIA attribution, the nonendorsement disclaimer, and notice that the originals are available free from CDC. Label derived outputs as SubstanceNet calculations and retain the source observations separately.

Record the geographic-attribution change in 2019. Resolve the conflicting year labels before using the archived 2019 table. That issue does not block testing the current edition or other verified years.

Register the documentation, perform the access test, and record results and technical failures in STATUS.md and the access record. Do not reopen this permission question solely because IQVIA is credited, a separate IQVIA license is absent from the page, or the droplet cannot read a documentation page.

Acted on: 2026-12-03, 1454baf.


## Q-012 (ruled)

Asked: 2026-12-03

Question: Will you check the public table notices and access links for row 15, CDC buprenorphine and naloxone dispensing rates, in a signed-out browser?

Options: (a) Open the [buprenorphine map](https://www.cdc.gov/overdose-prevention/data-research/facts-stats/buprenorphine-dispensing-maps.html) and the [naloxone map](https://www.cdc.gov/overdose-prevention/data-research/facts-stats/naloxone-dispensing-rate-maps.html). Under each state map, inspect the corresponding table, source notes and any link to documentation or a public export. Record the wording on reuse, changes, redistribution and source credit for each table, with the public addresses and time. If the wording or link is absent, or a page fails, say so. Do not sign in, accept terms or download data. (b) Leave both state-table tests on hold. Other candidates can proceed.

Recommendation: (a). CDC describes six years of retail pharmacy dispensing rates for 50 states and the District of Columbia for each medicine. The [agency materials policy excerpt](../../access_test/row_15/evidence/notice-rights.txt) says “You may not change the substantive content of the materials” and “You must state that the material is otherwise available on the agency website for no charge.” The two table notices are needed to establish the applicable conditions.

Blocked: Terms findings and numerical tests for these two state series. This is not a request for permission for ordinary attribution or non-endorsement. No credential, data export or change in geographic attribution is requested.

Done meanwhile: CDC Search identified both state maps and the national overview. No county table for either medicine was verified. Both map header requests returned HTTP 403. The CDC and HHS catalogs and CDC syndication lookup did not identify an alternate numerical route for these series. Q-011 concerns the separate opioid county tables.

Ruling: Approved. I authorize access, analysis, machine-learning use, and redistribution of CDC’s published state buprenorphine and naloxone dispensing aggregates for SubstanceNet. Accept the supplied browser documentation and perform the two access tests separately.

Preserve the original values, definitions, units, geography, and caveats. Retain CDC/IQVIA attribution, the nonendorsement disclaimer, and notice that the originals are available free from CDC. Label derived outputs as SubstanceNet calculations and retain the source observations separately.

Preserve state-level and prescriber-location attribution, the exclusion of pain-specific buprenorphine formulations, and the exclusion of over-the-counter naloxone. Do not represent a state observation as an independently measured county value.

Register the documentation and record test results and technical failures in STATUS.md and the access record. Do not reopen this permission question solely because IQVIA is credited or a separate IQVIA license is absent from the page.

Acted on: 2026-12-03, 1454baf.

## Q-013 (ruled)

Asked: 2026-12-03

Question: May SubstanceNet redistribute the signed-out DEA NFLIS-Drug public data publications in row 21 at no charge while retaining DEA’s condition on distribution for a fee?

Options: (a) Authorize no-fee publication of the public archives and retain the citation and fee condition with them. The [DEA citation guide](https://www.nflis.deadiversion.usdoj.gov/nflisdata/docs/2k17NFLISCitationsGuide.pdf) says, “However, publications may not be reproduced or distributed for a fee without the specific, written authorization of the DEA within the U.S. Department of Justice.” Do not grant downstream users a broader right or seek permission to charge. (b) Decline this use. Do not publish the retrieved archive or use the public archive route. Neither option authorizes the [separate registered query system](https://www.nflis.deadiversion.usdoj.gov/terms-of-use.xhtml).

Recommendation: (a). The project can provide the archives without charge and pass along DEA’s actual notice. The signed-out publication list contains 16 data years, including 2017 through 2022.

Blocked: Publication of the 2022 test ZIP and approval of the public file route. No credential, registration, payment or signed agreement is requested.

Done meanwhile: Recorded the archive inventory, guide, terms and header reply. A worker also retrieved the 2,298,037-byte 2022 ZIP before the fee condition was settled. It was withheld from publication. Its size, hash and archive integrity have been checked. No query account was used.

Ruling:Approved, option (a). SubstanceNet may reproduce and redistribute the signed-out NFLIS-Drug public archives without charge. Retain the DEA citation and restriction on distribution for a fee with the files; do not grant broader downstream rights. The held 2022 ZIP may be published after the ordinary evidence checks. This authorizes the public archive route, not the registered query system.

Acted on: 2026-12-03, 4a56c46.

## Q-014 (ruled)

Asked: 2026-12-03

Question: Will you provide the two older CBP nationwide drug seizures releases and their data dictionary by hand if row 23 is selected for collection?

Options: (a) Authorize a manual step for those editions. If selected, open the [CBP attachment list](https://www.cbp.gov/document/stats/nationwide-drug-seizures) in a signed-out browser. Save the original FY19–FY22 and FY20–FY23 CSVs and the December 2022 data dictionary PDF without resaving them. Record each public address and retrieval time, or the error if an attachment is unavailable. No login or payment is requested. (b) Use only the robot-permitted editions. This would leave out two distinct releases and the dictionary unless CBP publishes a permitted alternative. No permitted CSV is labeled as starting before FY2021.

Recommendation: (a). These two releases advertise earlier field-office and sector seizure observations not established by the tested release. Their dates must be checked from the files: the tested FY22–FY25 file actually starts in FY2023.

Blocked: Access to these two CSV editions and the dictionary at their listed paths. The [robots rules](https://www.cbp.gov/robots.txt) disallow automated access. The combined advertised size of the three attachments is 2,365,430 bytes. No download is requested during this access test.

Done meanwhile: Verified one permitted CSV with 7,337 rows. Registered six official CSV release links. Neither catalog search found an alternate route to the two older editions. The source is Ready by the tested route.

Ruling:Approved, option (a). If row 23 is selected for collection, I will provide the original FY19–FY22 and FY20–FY23 CSVs and the December 2022 data dictionary, with public addresses and retrieval times. Record this as a conditional manual task. No download is required now. Preserve the existing Ready finding and continue other work.

Acted on: 2026-12-03, 4a56c46.

## Q-015 (ruled)

Asked: 2026-12-03

Question: May SubstanceNet use and publish the released row 24 CDC AtlasPlus county HIV diagnosis and state acute hepatitis C exports under CDC’s substantive-content and free-source notice conditions?

Options: (a) Authorize the two export tests and publication of released values under the [CDC materials policy](https://www.cdc.gov/other/agencymaterials.html). The [saved CDC Search extract](../../access_test/row_14/evidence/notice-rights.txt) says “You may not change the substantive content of the materials” and “You must state that the material is otherwise available on the agency website for no charge.” Preserve the published indicators, geography, periods, labels and caveats. Identify any later derived output as a SubstanceNet calculation and keep it separate from CDC’s observations. (b) Decline use under those conditions. Do not request or publish the numerical exports.

Recommendation: (a). SubstanceNet can preserve the original exports and carry the free-source notice without presenting its calculations as CDC results. The [technical notes](https://gis.cdc.gov/api/AtlasPlus/getFootnotes) document county HIV diagnoses across all nine years in scope; state hepatitis C coverage still needs a numerical check.

Blocked: One county-year HIV diagnosis export and one state-year acute hepatitis C export. No credential, browser download or new ruling on ordinary attribution or non-endorsement is requested.

Done meanwhile: Verified the public table interface, indicator notes and separate treatment of suppressed HIV cells and unavailable hepatitis reports. No numerical export was requested. No suppressed value will be inferred.

Ruling:Approved, option (a). Authorize the county-year HIV diagnosis and state-year acute hepatitis C export tests and publication of their released values. Preserve the original observations, geography, periods, labels, suppression and unavailability markers, and caveats. Retain attribution, nonendorsement, and the notice that the originals are available free from CDC. Identify derived outputs separately as SubstanceNet calculations. Proceed without another permission request for these same conditions.

Acted on: 2026-12-03, 4a56c46.

## Q-016 (ruled)

Asked: 2026-12-03

Question: May SubstanceNet use the primary care and mental health shortage designation files in row 27 under the Open Database License 1.0 identified in the HRSA Data Warehouse catalog record?

Options: (a) Apply the [warehouse license](https://healthdata.gov/d/b9j7-b9an) to these files, retain its notices and comply with its share-alike condition where applicable. [Section 4.4(a)](https://opendatacommons.org/licenses/odbl/odbl-10.txt) says, “Any Derivative Database that You Publicly Use must be only under the terms of: i. This License; ii. A later version of this License similar in spirit to this License; or iii. A compatible license.” This would allow separate tests of the two [October 2024 listings](https://data.hrsa.gov/topics/health-workforce/shortage-areas/frn). (b) Do not accept that condition. Leave tests on hold unless more specific official terms establish a passing route. The two workbooks have no separate license on their listing page.

Recommendation: (b). The warehouse record does not establish a file-specific license, and share-alike could affect publication of a derivative database.

Blocked: Tests of primary care and mental health designation data under the warehouse terms. No fee, credential or manual download is requested.

Done meanwhile: Verified both file links in the publishing page, the component dictionary and ten in-period notice dates. The two workbooks are advertised at about 284 KB and 280 KB. Neither was requested.

Ruling:(a) Apply the [warehouse license](https://healthdata.gov/d/b9j7-b9an) to these files, retain its notices and comply with its share-alike condition where applicable.

Acted on: 2026-12-03, 4a56c46.

## Q-017 (ruled)

Asked: 2026-12-03

Question: Should row 36 retain BEA's discontinued county table CAINC35 as a candidate for personal current transfer receipts by type?

Options: (a) Retain the historical table as a candidate. Seek a permitted official archive route and verify the periods it actually holds. Leave later periods absent where BEA no longer publishes the detail. (b) Drop that table from consideration. Row 36 would still offer county personal income and the county GDP extension, but not the historical transfer breakdown from CAINC35.

Recommendation: (a). BEA's [discontinuation notice](https://www.bea.gov/itable/discontinued-data-tables) identifies the table by name, and its [archive listing](https://www.bea.gov/data/discontinued-or-delayed-statistics) identifies a historical edition. A total transfer amount does not distinguish the types of transfers counties received.

Blocked: Scope and further access testing of CAINC35 only. The published ZIP path is not permitted by the [host robots rules](https://apps.bea.gov/robots.txt). Neither option authorizes automated access to that path or substitution of another table. No credential or manual file is requested now.

Done meanwhile: Verified separate 2025 county personal income and real GDP values through BEA's signed-out form. Both selectors offered all nine years from 2017 through 2025. No CAINC35 archive body was requested.

Ruling:Approved, option (a). Retain CAINC35 as a historical candidate in the fixed-source-list proposal. Investigate a permitted official archive route and verify its actual coverage. Leave unpublished later periods absent. Do not substitute total transfers for transfer-type detail. This retains the candidate; it does not approve the complete source list or begin collection.

Acted on: 2026-12-03, c8c95db.

## Q-018 (ruled)

Asked: 2026-12-03

Question: Will you check the county-file inventory and reuse notices for row 45, Eviction Lab, in a signed-out browser?

Options: (a) Open the [national download index](https://data-downloads.evictionlab.org/#estimating-eviction-prevalance-across-us/). Find the county filing files. Record the public addresses, retrieval time, periods, which files are observed or modeled, sizes if listed, and the exact notices about analysis and redistribution. Report unavailable pages or absent notices. Do not download data, submit an email address, sign in or accept terms. (b) Leave the national county route untested unless a permitted automated route becomes available.

Recommendation: (a). The [download index](https://data-downloads.evictionlab.org/robots.txt) and [file host](https://eviction-lab-data-downloads.s3.amazonaws.com/robots.txt) both disallow automated access. The older FAQ warns against statistical analysis of its modeled estimates; it does not establish the conditions on the July 2022 edition.

Blocked: Verification of the county-file terms and route, not approval of a license or a manual data download. No credential is requested.

Done meanwhile: Verified the publisher’s documentation of the 2000–2018 national series, including two years in scope. No county file or header was requested. The separate weekly and monthly tracking files do not establish national county coverage for 2019–2025.

Ruling:Approved, option (a). I will provide a signed-out browser capture of the county-file inventory and public reuse notices. Treat this as a documentation task, not acceptance of an unknown license or authorization to download data. Keep the documentation handoff pending until the capture is received and registered. Review it when supplied and continue other sources meanwhile. Saved page: https://raw.githubusercontent.com/LukeJamesMiller/SubstanceNet/refs/heads/main/Eviction%20Lab%20Data%20Downloads.html

Acted on: 2026-12-03, 5ba3049.

## Q-019 (ruled)

Asked: 2026-12-03

Question: May the row 46 FBI Crime Data Explorer tests follow the download service’s temporary signed links in memory and record the storage addresses without their credential values?

Options: (a) Authorize this handling only for files selected through the [FBI download service](https://cde.ucr.cjis.gov/LATEST/webapp/#/pages/downloads). Record the exact unsigned broker request, the storage host and path, and a redaction label for the signed query. Never publish the live link. Keep the 10 MB test limit. (b) Do not follow the signed links. Leave the agency arrest and incident-file tests pending an unsigned official route. The legacy national table cannot verify either product.

Recommendation: (a). Both 2024 broker requests returned HTTP 200 without an account, but neither response contained data. The storage query authorizes a temporary download and cannot be recorded verbatim in public provenance.

Blocked: Header or numerical tests of the Arrest Master File and the Vermont incident archive. No credential, registration or manual download is requested. This does not authorize use of the website’s embedded API key.

Done meanwhile: Verified separate release selectors, FBI reuse notices and the definitions of suspected drug type and estimated quantity. Preserved sanitized link evidence. No agency arrest count or incident quantity was obtained.

Ruling:Approved, option (a). Follow temporary download links issued by the official FBI download service for the specified Arrest Master File and Vermont incident-archive tests. Handle signed query values only in memory. Record the unsigned broker request, destination host and path, retrieval time, and a redaction label. Keep the 10 MB test limit. Do not publish live signed links or use the website’s embedded API key.

Acted on: 2026-12-03, c8c95db.

## Q-020 (ruled)

Asked: 2026-12-03

Question: Will you perform one guestbook download by hand to test the row 51 MIT Election Lab county presidential returns?

Options: (a) Open the [official deposit](https://doi.org/10.7910/DVN/VOQCHQ) signed out. Select version 17, the last release in 2025. Read and save the public guest terms. Proceed only if you accept them and choose to provide your name, email, institution and position yourself. Select the original returns CSV, file ID `13256842` (8,614,032 advertised bytes). Save it without resaving or converting it, only if it is at most 10 MB. Supply the version, unsigned public file address and retrieval time, or the step and error. Do not send guestbook answers, cookies or temporary links. (b) Leave the file test pending. Neither option authorizes a separate API agreement or account registration.

Recommendation: (a). The deposit identifies the returns as CC0. This file would test both the 2020 and 2024 cycles without disclosing guestbook answers in public provenance.

Blocked: Verification of the county vote file, its geography and its markers. No credential is requested.

Done meanwhile: Verified 17 in-period versions from public metadata. Both current return-file headers and the methodology request returned HTTP 400. The [guestbook configuration](https://dataverse.harvard.edu/api/guestbooks/458) confirms four required identity fields. No guestbook was submitted.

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

## Q-021 (ruled)

Asked: 2026-12-03

Question: May the row 53 Opportunity Insights Social Capital Atlas documentation test follow temporary signed storage redirects in memory without publishing their query strings?

Options: (a) Authorize that handling for the license and README linked from the [official package](https://data.humdata.org/dataset/85ee8e10-0c66-4635-b997-79b6fad44c71). Check destination robots rules first. Record the exact public request, destination host and path, retrieval time and response hash; label the signed query as withheld. Do not retain the live URL in public evidence. (b) Leave the documentation test pending an unsigned source. Neither option accepts any license or authorizes a county data download.

Recommendation: (a). The license determines whether SubstanceNet can publish the county file. The public package identifier and document hashes can identify the evidence without disclosing temporary credentials.

Blocked: Reading the product license and codebook on the identified route. No credential, browser download or agreement is requested from you.

Done meanwhile: Verified the August 2022 county resource listing (717,799 advertised bytes). The license and README returned HTTP 302 to signed destinations. Neither destination was contacted. The package labels the license “Other”; that is not evidence that redistribution is either permitted or forbidden.

Ruling:Approved, option (a). Follow the official package’s signed redirects for its license and README after checking the destination rules. Keep signed query values in memory only. Record the unsigned public request, destination host and path, retrieval time, response hash, and a withheld-query label. Read and report the actual terms. This ruling does not accept an unknown license or authorize county-data downloads.

Acted on: 2026-12-03, 5ba3049.

## Q-022 (ruled)

Asked: 2026-12-03

Question: May SubstanceNet test and distribute the row 59 FHWA National Highway System data with each vintage’s original metadata included unchanged in every transfer?

Options: (a) Authorize that use for the May 2024 and August 2025 vintages. The [August 2025 item](https://www.arcgis.com/sharing/rest/content/items/dce9f09392eb474c8ad8e6a78416279b?f=json) says, “The NHS Version 2025.08.08 database, or any portion thereof, can be freely distributed as long as this metadata entry is included with each distribution. The original metadata entry cannot be modified or deleted from any data transfer.” The [May 2024 item](https://www.arcgis.com/sharing/rest/content/items/21b8fa95d93d4669b15f73178f32545c?f=json) sets the same condition for that vintage. (b) Decline this use. Do not request geometry from these distributions.

Recommendation: (a). SubstanceNet can include the original metadata whenever it distributes all or part of the designated network. A citation alone would not meet the condition.

Blocked: A one-feature access test and publication under the metadata condition. No credential, fee or manual download is requested.

Done meanwhile: Verified the two vintage labels and the polyline schema. The archive returned HTTP 403. No geometry was requested and no county intersection was made.

Ruling: Approved, option (a). Authorize testing and distribution of the May 2024 and August 2025 NHS vintages. Include each vintage’s complete original metadata, unchanged, with every full or partial distribution. Preserve the required acknowledgment. A citation alone does not replace the metadata requirement. Proceed with the one-feature access test.

Acted on: 2026-12-03, c8c95db.

## Q-023 (ruled)

Asked: 2026-12-03

Question: May the row 60 Meta Social Connectedness Index header test follow the January 2026 county file’s temporary signed redirect in memory without publishing its query string?

Options: (a) Allow a HEAD request after checking the storage host’s robots rules. Record the exact [public file request](https://data.humdata.org/dataset/e9988552-74e4-4ff4-943f-c782ac8bca87/resource/97dc352f-c9c5-47d6-a6ef-88709e14006c/download/us_counties.csv), destination host and path, time and reply. Label the query as withheld. Never save the live link. (b) Leave the current route untested pending an unsigned file address. Neither option places a January 2026 observation in the dataset.

Recommendation: (a). The CC0 catalog lists a 245,352,210-byte file. Its HTTP 302 reply identifies a storage location but does not verify that the file is served there.

Blocked: Verification of the current file’s final headers only. No data download, new account or credential is requested.

Done meanwhile: Verified separate August 2020 and October 2021 releases in the publisher’s catalog history. Both historical file addresses tested returned HTTP 404. A different October 2021 resource identifier remains a technical lead.

Ruling:Approved, option (a). Follow the January 2026 file’s temporary signed redirect for a HEAD request only, after checking the destination rules. Keep the signed query in memory and record sanitized provenance. Do not download the data body or include 2026 observations. Preserve the separate historical-route failures and do not repeat the already failed October 2021 request without a new lead.

Acted on: 2026-12-03, 12fff67.

## Q-024 (ruled)

Asked: 2026-12-03

Question: If row 56 is selected, how should SubstanceNet preserve the LEHD origin-destination files given their size?

Options: (a) Keep only the all-jobs files (`JT00`), including both same-state and cross-state flows. This omits five separately published job types and still takes about 2.16 GB in the six measured jurisdictions. (b) Publish county-pair aggregates instead of originals. This loses block-pair detail and would require an exception to the snapshot rule and a later decision on aggregation. (c) Host the original compressed files in public storage outside GitHub. Publish their addresses, hashes, sizes and collector in GitHub. This loses no published values. (d) Leave the source out. This removes its block-to-block job flows entirely.

Recommendation: (c). The [six measured directories](../../access_test/row_56/research_20261203T022819Z-35c5d659_f745f545cc0e/record.md#size-evidence) alone list about 7.89 GB across 576 files. Splitting files would not reduce that total.

Blocked: The storage or scope choice for collection, not the Ready access finding. No host has been selected and no data have been filtered or aggregated.

Done meanwhile: Verified one Wyoming file against its publisher checksum. It contains 25,321 directed block pairs. The national total size remains unmeasured.

Ruling:Approved, option (c), modified to use GitHub Release assets for the original compressed files. Keep the collector, file manifest, source and release URLs, sizes, checksums, and provenance in the Git repository.

Inventory the files, calculate the total size, and prepare automated downloading and publication now. Once the source list is approved, download, verify, and publish the selected files automatically. Organize releases within GitHub’s asset limits. Preserve the original files without filtering job types or replacing observations with aggregates.

No manual downloads or separate storage-provider decision are required. Record any concrete capacity or platform failure in STATUS.md, identifying the affected operation and required remedy. Continue unaffected work.

Acted on: 2026-12-03, 12fff67.

## Q-025 (ruled)

Asked: 2026-12-03

Question: Should row 58 remain a candidate as a historical ACS county-to-county migration series ending with the 2016–2020 estimates?

Options: (a) Retain the original county-pair product through its final edition. Leave later county-pair estimates absent. (b) Leave the source out, losing the historical county migration edges as well. Neither option adds a new source or substitutes previous-state identifiers for previous counties.

Recommendation: (a). The [Census Bureau transition notice](https://www2.census.gov/programs-surveys/demo/tables/geographic-mobility/2021/state-to-county-migration-2017-2021/state-to-county-migration-flows/migration-flows-transition-note.pdf) confirms that the next release identifies a previous state rather than a previous county. That change does not invalidate the historical observations.

Blocked: Inclusion of the discontinued county-pair product in the fixed-list proposal. No permission or manual download is requested.

Done meanwhile: Verified HTTP 200 headers for seven county-pair workbooks and one fixed-width file. Each exceeds 10 MB; no numerical file was downloaded.

Ruling:Approved, option (a). Retain the original county-to-county migration product in the fixed-source-list proposal through the final 2016–2020 estimates. Leave later county-pair observations absent. Do not substitute previous-state identifiers or carry historical values forward. This retains the candidate; it does not approve the full source list or start collection.

Acted on: 2026-12-03, 4a56c46.

## Q-026 (ruled)

Asked: 2026-12-03

Question: May SubstanceNet test and publish the original row 48 CDC Social Vulnerability Index county files under CDC’s substantive-content and free-source notice conditions?

Options: (a) Authorize the direct county file route under the [CDC materials policy](https://www.cdc.gov/other/agencymaterials.html). The [saved CDC Search extract](../../access_test/row_14/evidence/notice-rights.txt) says “You may not change the substantive content of the materials” and “You must state that the material is otherwise available on the agency website for no charge.” Preserve the original observations, notices and geography. Identify derived outputs separately. (b) Decline use under those conditions. Leave the direct county files untested. Neither option authorizes systematic retrieval from Esri or extends the LandScan license to the whole file.

Recommendation: (a). The original county file can remain unchanged, with the free-source notice and edition-specific attribution. The [selector](https://www.atsdr.cdc.gov/place-health/php/svi/svi-data-documentation-download.html) offers a small 2022 District of Columbia file to test.

Blocked: The original county file test and publication under these two conditions. No account, credential or manual download is requested.

Done meanwhile: Verified the 2016, 2018, 2020 and 2021 LandScan USA daytime metadata and the publisher’s attribution license. Daytime population is an adjunct field, not part of the vulnerability ranking. No numerical county file was requested.

Ruling:Approved, option (a). Authorize the direct county-file test and publication under the stated CDC conditions. Preserve original observations, geography, notices, and edition-specific attribution, including applicable LandScan attribution. State that the originals are available free from CDC and identify derived outputs separately as SubstanceNet calculations. Proceed with the small 2022 District of Columbia test. This does not authorize systematic Esri retrieval or extend LandScan’s license to the entire file.

Acted on: 2026-12-03, 4a56c46.

## Q-027 (ruled)

Asked: 2026-12-03

Question: Will you test BEA’s listed historical CAINC35 county transfer receipts archive for row 36 by hand?

Options: (a) Open the [discontinued statistics list](https://www.bea.gov/data/discontinued-or-delayed-statistics) signed out. Locate CAINC35 and record the public ZIP address, retrieval time, file notices and size from the headers or listing. If the size is confirmed at most 10 MB and the notices permit publication, supply the original ZIP unchanged. Otherwise supply only the notices, size and headers, or the observed error. Do not sign in, pay or accept an agreement. (b) Leave the historical archive untested until BEA provides a permitted automated path. Keep it as a candidate under Q-017 without assuming any years are available.

Recommendation: (a). The archive contains transfer-type detail not offered by the passing income and GDP routes. The published archive path is excluded from automated requests.

Blocked: Verification of CAINC35 access, size and coverage. No credential is requested. A header alone will not verify year columns or geographic identifiers.

Done meanwhile: Checked the permitted archive index, 77-entry iTable menu and same-release county workbook. The archive index redirected to an excluded path. The workbook contains per capita income, not CAINC35. The county income and real GDP tests remain valid.

Ruling: option a.  It's here: https://github.com/LukeJamesMiller/SubstanceNet/blob/main/CAINC35.zip

Acted on: 2026-12-03, f1a3db8.

## Q-028 (ruled)

Asked: 2026-12-03

Question: Will you test the row 45 Eviction Lab county modeled-estimates CSV by hand?

Options: (a) Open the [national download directory](https://data-downloads.evictionlab.org/#estimating-eviction-prevalance-across-us/) signed out. Inspect the linked README and county estimates codebook for file notices. Locate `county_eviction_estimates_2000_2018.csv`. Record the unsigned addresses, retrieval times, notices, status and exact size. If the file is at most 10 MB and no additional restriction or agreement appears, supply the unchanged original. Otherwise stop before downloading and report the headers, notice or error. Do not use the legacy email form. (b) Leave both county files untested until a permitted automated route appears.

Recommendation: (a). The folder declares ODC-BY 1.0 and lists the county estimates at 4 MB. One file could establish the county identifiers, filing measures and flags for a series that overlaps 2017 and 2018.

Blocked: A real county file test. Both first-party bulk hosts exclude automated access. No credential, registration or separate agreement is requested.

Done meanwhile: Verified the signed-out directory capture under Q-018. It lists 15 objects, including two county CSVs. The separate proprietary series was not tested.

Ruling: option a.  It's here: https://raw.githubusercontent.com/LukeJamesMiller/SubstanceNet/refs/heads/main/county_eviction_estimates_2000_2018.csv

Acted on: 2026-12-03, f1a3db8.

## Q-029 (ruled)

Asked: 2026-12-03

Question: May SubstanceNet test and redistribute the row 53 Opportunity Insights Social Capital Atlas county file subject to Meta’s license?

Options: (a) Authorize the county test and use under the [actual license](../../access_test/row_53/research_20261203T193537Z-9fe6a610_aeed8d4d4d9f/evidence/license.pdf). It says, “Redistribution of the Dataset (or any portion of) must include and be subject to this License.” It also says, “You agree not to use the Dataset in any way (including combining the Data with other data sources) that could lead to the identification of any individual.” Keep the license with redistributed Atlas data, retain both citations, comply with applicable law and do not imply endorsement. For the one county file in the official package, handle any signed redirect as in Q-021: check destination rules, keep query values in memory and record sanitized provenance. (b) Decline use under these conditions. Do not request or redistribute the county file.

Recommendation: (a). The county measures can be used at county level without identifying individuals. The license must travel with the Atlas data; ordinary citation alone is insufficient.

Blocked: The numerical county test and publication under these restrictions. No sign-in, payment or owner download is requested.

Done meanwhile: Retrieved and verified the two documentation PDFs under Q-021. The README reports that seven counties were excluded under disclosure restrictions. The advertised 717,799-byte CSV was not requested.

Ruling:option a

Acted on: 2026-12-03, f1a3db8.

## Q-030 (ruled)

Asked: 2026-12-03

Question: If row 18 is selected, how should SubstanceNet preserve the CMS Medicare Part D prescriber files given their size?

Options: (a) Publish the unchanged originals as public GitHub Release assets, with addresses, byte counts, hashes and provenance in Git. The [eight current CSVs for 2017–2024](../../access_test/row_18/research_20261203T193537Z-9fe6a610_ea921ee0e76c/inventory.csv) total 5,611,680,182 advertised bytes. Each fits the individual asset limit. (b) Filter out 2017 and 2018. This removes 1,284,830,258 advertised bytes but loses both lag years and still requires large-file storage. (c) Replace originals with prescriber-ZIP aggregates. This loses provider records, within-ZIP variation and row-level suppression markers. It would require an exception to preserving originals. (d) Leave out row 18. The separate county prescribing-rate table does not preserve prescriber-level observations.

Recommendation: (a). It preserves the ability to study individual prescribers without placing multiple gigabytes of CSVs in the Git history.

Blocked: The storage or scope decision for collection, not the Ready access finding. The storage authorization for row 56 does not cover this source.

Done meanwhile: Verified ten CMS resource receipts. The largest sized CSV is 786,130,236 bytes. No bulk file was downloaded. The full historical release inventory remains unverified.

Ruling: option a

Acted on: 2026-12-03, 01517e8.

## Q-031 (ruled)

Asked: 2026-12-03

Question: If row 47 is selected, how should SubstanceNet preserve the ACS 5-year county tables given the size of the national originals?

Options: (a) Publish original release files as public GitHub Release assets. Split oversized files losslessly, and keep the ordered parts manifest, reassembly program, hashes, source addresses and provenance in Git. The [measured national ZIP](../../access_test/row_47/research_20261203T193537Z-9fe6a610_0b1947e551e9/supplement.md) would need seven parts in the proposed layout. (b) Filter to whole source files for an owner-designated set of tables. The six illustrative tables in the storage assessment would omit 1,192 other files from the 2024 table directory. Older sequences may bundle multiple tables. (c) Replace the originals with selected county aggregates. For example, summing commuting components into a single count loses the separate modes, other lines and original margins of error. This would require an exception to preserving originals and separate definitions. (d) Leave out row 47. This removes its county demographic, education, housing, commuting, veteran and disability measures.

Recommendation: (a). Keeping complete originals preserves both estimates and uncertainty measures across changes in file format. It does not assume that the loose tables and the national ZIP are identical revisions.

Blocked: The storage or scope decision for collection, not the Ready access finding. No decision about which variables the class will return is needed now.

Done meanwhile: Verified the 12,370,801,169-byte header for the 2020–2024 ZIP and counted 1,198 separately listed tables. This edition was published in January 2026; its size is not the measured total for earlier releases. No archive was downloaded or split.

Ruling: option a

Acted on: 2026-12-03, 01517e8.

## Q-032 (ruled)

Asked: 2026-12-03

Question: If row 29 is selected, how should SubstanceNet preserve the CMS Provider of Services file?

Options: (a) Publish unchanged originals as public GitHub Release assets. Keep the manifest, addresses, sizes and hashes in Git. Split oversized assets losslessly if necessary. (b) Keep only the 21 Q4 files. They total 2,695,733,452 advertised bytes. This omits 48 quarterly files and any facility changes visible only between year ends. (c) Replace facility rows with county-by-family quarterly counts. This loses addresses, facility identifiers and certification details and requires separate geographic decisions. (d) Leave out row 29 and lose its facility and laboratory histories.

Recommendation: (a). It preserves the quarterly facility records without placing an estimated 8.92 GB in Git history.

Blocked: Storage or scope for collection, not the Ready access result. No transfer is requested now.

Done meanwhile: The [inventory](../../access_test/row_29/research_20261203T193537Z-9fe6a610_33c6f4b00351/supplement.md) identifies 69 family-quarters. CMS advertises 3,203,754,769 bytes for 29 of them. The remaining 40 are unsized. No bulk file was downloaded.

Ruling:a

Acted on: 2026-12-03, 8fdd5c6.

## Q-033 (ruled)

Asked: 2026-12-03

Question: If row 50 is selected, how should SubstanceNet preserve the historical FCC Form 477 fixed broadband deployment releases?

Options: (a) Publish unchanged originals as public GitHub Release assets. Split oversized files losslessly. Keep source and asset addresses, sizes, hashes and reassembly instructions in Git. (b) Keep only December reference dates. Among the ten [profiled versions](../../access_test/row_50/research_20261203T193537Z-9fe6a610_93497959a100/profile-counts.txt), this keeps four and loses six June versions, including both June 2020 revisions. (c) Replace provider, technology and block records with county availability summaries. This loses within-county coverage, provider identities and the separate advertised speeds. The summary definitions would need further decisions. (d) Leave the historical Form 477 files out and lose those block-level observations. None of these options establishes access or rights to the later Broadband Data Collection files.

Recommendation: (a). The full-width CSV exports would require more than 10.89 GB for separators alone at the cached counts. Separate assets can retain every version without putting the payload in Git history.

Blocked: Storage or scope for collection of historical releases, not the Ready historical API result.

Done meanwhile: Checked 14 [publisher profiles](../../access_test/row_50/research_20261203T193537Z-9fe6a610_93497959a100/supplement.md), including ten versions for nine dates in 2017–2021. Neither compressed archive sizes nor a working later county file were verified. No bulk data were downloaded.

Ruling:a

Acted on: 2026-12-03, 8fdd5c6.
## Q-034 (ruled)

Asked: 2026-12-03

Question: Which initial source list do you approve, including the disposition of the eight technically Deferred candidates in the [fixed-source-list proposal](../../access_test/FIXED_SOURCE_PROPOSAL.md)?

Options: (a) Fix the list at all 52 Ready rows: 1–14, 16–18, 21–24, 26–29, 32–33, 36–59 and 61. Confirm row 31 (HRSA Area Health Resources Files) is Out on reproduction terms. Hold rows 15, 19, 20, 25, 30, 34, 35 and 60 outside the first collection, still Deferred and eligible for later review on new evidence. (b) Fix a modified initial list: name the Ready rows to retain and state which Deferred rows to hold for later review or omit from further consideration. Omission by choice does not change the access finding to Out. (c) Do not fix the list yet: name any Deferred rows whose access must be resolved first. Collection would wait for a new official route or materially changed access and a subsequent list ruling.

Recommendation: (a). It preserves every source with a demonstrated route without promising data from the eight candidates that lack one in scope. The proposal states the missing measures and retry condition for each.

Blocked: Writing section 3 of the specification and starting collection. This question does not request credentials, new downloads, or changes to any publication terms.

Done meanwhile: Reconciled all 61 indexed results with the proposal. Listed the tested routes and coverage limitations in the [access summary](../../access_test/SUMMARY.md). No failed request was repeated.

Ruling: Under the owner decision in `288902b`, collect the 52 Ready rows and any of the eight recovery rows that meet Ready criteria in one bounded pass. Keep unresolved rows outside this collection without rejecting them permanently. Keep row 31 Out. Record the exact list in section 3 and begin collection without another approval.

Acted on: 2026-12-03, owner decision `288902b`.

## Q-035 (ruled)

Asked: 2026-12-03

Question: Will you supply the 19 remaining depositor originals for row 51, MIT Election Lab county presidential returns, through the Harvard Dataverse guestbook?

Options: (a) Use the [file inventory and manual steps](../../manual/row_51/README.md) to supply the 19 distinct originals shared across versions 1–16, totaling 96,579,961 advertised bytes. (b) Leave the historical handoff pending. Version 17 remains available, but its vote counts do not preserve earlier published revisions.

Recommendation: (a). The earlier releases permit comparisons of revisions without treating the latest counts as known at earlier dates.

Blocked: Collection of the remaining historical files through the personal guestbook. No account, API agreement or credential is requested.

Done meanwhile: Verified all three version 17 originals and reconstructed all 94,409 election records. No guestbook details were submitted for you.

Ruling: Use the three validated version 17 originals only. Cancel the request for the 19 files from versions 1–16. Do not replace version 17 with version 20 or a later release.

Acted on: 2026-12-03, 29ffead.

## Q-036 (ruled)

Asked: 2026-12-04

Question: Will you supply the second county CSV listed by Eviction Lab for row 45 through the signed-out browser route?

Options: (a) Follow the [manual handoff steps](../../manual/row_45/README.md). Check the README and county codebook requested under Q-028. If the file-specific notices permit publication without a new agreement, save `county_proprietary_2000_2018.csv` unchanged and record the public address and UTC retrieval time. The directory lists it at 4 MB. (b) Leave the second county file pending. The separate estimates CSV remains available with 6,286 county-year records in 2017 and 2018.

Recommendation: (a). The directory lists two county products, and the estimate series does not establish what the other file reports. Both publisher hosts exclude automated retrieval.

Blocked: Collection of the second county file. No account or additional permission for ordinary attribution is requested.

Done meanwhile: Reconstructed the complete modeled-estimates CSV and verified its hash in both snapshots. No browser request or form submission was made for you.

Ruling:Approved, option (a). I will supply county_proprietary_2000_2018.csv, county_eviction_estimates_codebook.xlsx, and README_estimating_eviction.txt from Eviction Lab’s public directory, with their public addresses and retrieval times. Record this as an approved manual handoff. Once supplied, register the originals and collect the second county product under the applicable existing authorization, preserving its distinction from the modeled estimates. Continue other authorized work while the files are pending.

## Q-037 (ruled)

Asked: 2026-12-04

Question: Will you supply the CDC county opioid dispensing CSV export for 2019–2024 in row 14 through the public browser control?

Options: (a) Follow the [county export instructions](../../manual/row_14/README.md) and supply the unchanged export or year-specific exports with their public addresses and UTC retrieval times. (b) Leave these six years pending until an official automated route works.

Recommendation: (a). Your Q-011 review found the county download control but did not activate it. The archive does not establish these six years of county observations.

Blocked: The 2019–2024 county dispensing observations. No new permission for use or publication is requested.

Done meanwhile: Collected and reconstructed the archived 2017 and 2018 tables. Both archive attachment paths for the 2020 table returned HTTP 404. The archived 2019 table with conflicting year labels was not used.

Ruling:Approved with a different official retrieval route. Use the unchanged CDC county-map JSON supplied in SubstanceNet_Collection_Handoff.zip, together with its source page and provenance. Its public address is https://www.cdc.gov/overdose-prevention/modules/rx-dispensing/county-opioid-dispensing.json. This covers the requested 2019–2024 county observations under Q-011. Preserve the original JSON, actual publication and retrieval dates, source notes, and unavailable-data markers. Any CSV generated from it must be labeled derived. Register the supplied originals and close the manual CSV handoff; no duplicate browser export or version comparison is required.
