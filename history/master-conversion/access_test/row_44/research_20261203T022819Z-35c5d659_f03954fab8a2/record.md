# Row 44: HUD Point-in-Time counts

| Field | Finding and source |
|---|---|
| Row | 44 in [`protocols/candidate_sources.md`](../../../protocols/candidate_sources.md). |
| Source | HUD Point-in-Time counts. The [HUD catalog][catalog] identifies HUD081, Continuum of Care (CoC) Homeless Populations and Subpopulations Reports, and HUD161, Annual Homeless Assessment Report Part 1. HUD081 describes self-reported counts submitted to HUD by communities. |
| Official pages | [HUD catalog][catalog], [legacy HUD catalog][legacy], [Continuum of Care report selector][selector], [PIT and Housing Inventory Count program][exchange], [PIT and Housing Inventory Count historical index][historical], [HUD User Annual Homeless Assessment Report index][ahar], [2016 release landing page][ahar16], [Point-in-Time Count Methodology Guide][guide], [HUD eGIS Community Assessment Reporting Tool service][egis], and the [2025 report and annual report addresses](#annual-report-route). |
| Routes | **Direct official reports:** annual Continuum of Care PDF attachments at [files.hudexchange.info](#annual-report-route); tested the [District of Columbia CoC report][dc25]. **Web selector:** [HUD081’s selector][selector] is cataloged as filterable by Continuum of Care, state or nation; the separate [program index][exchange] and [historical index][historical] were unavailable. The selector endpoint itself was not requested within this pass. **Workbook:** [HUD User Annual Homeless Assessment Report index][ahar] and [workbook and report leads](#workbook-and-index-replies). The current HUD161 catalog link is the *state Housing Inventory Count* workbook, not a Continuum of Care Point-in-Time workbook. **API:** no official Point-in-Time data API verified. [HUD eGIS][egis] lists a Continuum of Care grantee-area layer, not a verified PIT observation layer. No manual-only route verified. |
| Barrier | None for the public [official PDF attachments][dc25]; no account, payment or consent. Workbook and index failures are technical, not evidence of a required sign-in or download by hand. See the [request results](#workbook-and-index-replies). No verified Point-in-Time API to authorize. |
| Terms files | See [policy and robots provenance](#policy-and-robots-provenance) for body paths, addresses, UTC times and hashes. This reuses the department policies and same-host replies from rows 5, 40 and 43. The tested HUD [report][dc25] and [methodology guide][guide] do not state a separate license restriction. HUD Exchange’s [policy page][exchange-policy] returned HTTP 404 in row 5; its wording and unread index or workbook-specific notices are not verified. |
| Terms result | **Public domain for the HUD-published report.** [HUD Web Publication Standards, section D][publication]: “As a rule, all content--including written materials and graphics--on HUD's Internet websites is in the public domain. Anyone can use or link to any material written or created for HUD's Internet websites.” [HUD’s departmental policy][governance] says: “All official HUD web pages--including those that reside on outside servers--must adhere to all HUD web policies and publication standards and all policies and standards defined by the OCIO.” HUD identifies itself as the [publisher][catalog]. The tested document is HUD’s published aggregate report, not underlying community records. No contrary notice was found in the tested PDF. The ruling covering the separate boundary archives does not apply here. |
| Automated access | Same-host [robots replies](#policy-and-robots-provenance): HTTP 404 on both HUD Exchange hosts and HUD eGIS, HTTP 403 on the HUD documents host, and HTTP 202 with no rules on HUD User. None sets a robots rule under Q-002. The main HUD site robots rules do not exclude the reused policy and catalog addresses. The [HUD publication standards][publication], available [report][dc25] and [guide][guide] state no restriction on the signed-out attachment requests. No API terms were accepted or authentication attempted. |
| Attribution wording | Not stated in the tested [report][dc25] or [guide][guide]. Credit the U.S. Department of Housing and Urban Development and cite the actual Continuum of Care, count date, report year and address. Retain HUD’s notes and caveats. Do not imply endorsement. |
| Test fetch | GET [DC-500 2025 report][dc25] at 2026-12-03T03:39:39+00:00 returned HTTP 200, `application/pdf`, 184,730 bytes. [Original PDF](evidence/dc-2025-report.pdf) and [request provenance](evidence/dc-2025-report.pdf.json), SHA-256 `6a32d67ce0bddf435b948354dd973a3fd8f85e7aa742832c394dbe6ff268669b`. All three pages decoded. The January 29, 2025 “Total Homeless Persons” row has 3,275 in emergency shelter, 1,065 in transitional housing, 798 unsheltered and 5,138 total. The footnote includes Safe Haven programs in emergency shelter. No other numerical file body was requested. |
| Native geography | Continuum of Care code and name: `DC-500`, District of Columbia CoC, in the [tested report][dc25]. The report has no county FIPS or county definition vintage. [Row 5 boundary files](../../row_05/record.md) are a separate input for later county attribution. No attribution or geographic conversion was performed. |
| Area covered | The [HUD081 catalog][catalog] describes local, state and national selection. The [tested report][dc25] confirms the District of Columbia only. The exact annual Continuum of Care roster, all 50 states, and included or excluded territories are not verified. The national label is not proof of consistent coverage. |
| Native time step | An annual report for a single-night count, not an annual total. The [2014 methodology guide][guide], standards 1–2, describes at-least-biennial counts and a single night in the last ten days of January, subject to a date-exception procedure. The [2025 report][dc25] gives January 29. Separate current frequency requirements for sheltered and unsheltered counts need the annual notices. |
| First and last period | The [HUD081 catalog][catalog] describes a selector from 2005 to “present”; its modification field is 2019-12-31, not the last observation. The [historical workbook index][historical] advertises “since 2007” in its URL, but its body was not readable. Earliest accessible record not verified. The latest [District of Columbia report tested][dc25] is for January 2025. No 2026 observation was tested. |
| Collection period held | Nine individually named [District of Columbia annual reports](#annual-report-route) cover count years 2017–2025 by headers, with the 2025 body read. These are count years, not documented publication dates. The 2025 report file was last modified June 9, 2026. The [2016 Annual Homeless Assessment Report workbook and report leads](#workbook-and-index-replies) both redirect to an official 2016 release page, and the corresponding 2016 District of Columbia PDF path returned 404. The latest release dated before January 2017 and its exact release date are not verified. National geographic completeness and whether all annual editions remain obtainable as workbooks are not verified. |
| Release schedule | The [HUD081 catalog][catalog] states `R/P1Y`. The [methodology guide][guide] says January counting gives communities time to report through the Homelessness Data Exchange in advance of the annual Continuum of Care Program Competition. The [annual file headers](#annual-report-route) give modification timestamps, not reliable original publication dates or a fixed lag. “October (h5)” in the candidate list denotes project provenance, not a release date. |
| Revisions | The [2025 report][dc25] states that HUD performed a limited data-quality review and did not independently verify all submissions. No provisional or final observation label was identified. The [annual header modification dates](#annual-report-route) do not prove numerical revisions. Corrections, replacement and version history are not stated in the accessible [catalog][catalog] and [report][dc25]. |
| History kept | Separate [annual report files](#annual-report-route) coexist for count years 2017–2025 for one verified code; an older count year in a combined workbook would not establish survival of the original vintage. The [workbook leads and historical indexes](#workbook-and-index-replies) did not yield the contemporary workbook, older workbook bodies or a complete release inventory. Retention and past-value replacement policy: not stated. |
| Suppression | No suppression rule or marker stated in the [tested report][dc25] or [methodology guide][guide]. Published zeroes appear in the report, for example “Parenting Youth Under 18” in the tested PDF. Do not infer from this sample that missing counts elsewhere are zero or that every annual release uses the same markers. |
| Definition breaks | The [2025 report][dc25] explicitly cautions that changes in local enumeration methods may shift counts between years. The [methodology guide][guide] describes census and sample-based approaches; counts concern one night, not all homelessness over the year. The 2025 report combines Safe Haven with emergency shelter. A comparable annual series of category definitions, pandemic-era changes (particularly 2021 unsheltered-count coverage), and dated Continuum of Care boundary changes was not established by headers. Check the year-specific HUD notices and actual observed cells before comparing periods. A 2021 PDF header is not evidence that the city counted both populations that year. |
| Size | For the one District of Columbia code, the nine advertised report sizes total 1,084,181 bytes, and the largest is the 194,857-byte 2024 PDF. See [annual headers](#annual-report-route). The national workbook size, all-report count and full collection-period size are not verified. Do not extrapolate from one code or count redirect and error-body sizes as data. |
| Rate limits | No numerical request limit stated in the [HUD publication standards][publication], [report][dc25], or [reused robots replies](#policy-and-robots-provenance). No `Retry-After` recorded for the [annual PDF requests](#annual-report-route). No HUD User API rate assumed from another product. |
| Needs from Luke | None for the [working official direct PDF route][dc25]. No environment variable, manual step or new question. Q-006 is limited to the ZIP Code Crosswalk; no token was used or requested here. |
| Result | **Ready** by the signed-out HUD Exchange Continuum of Care report route under Q-001. [One actual 2025 observation][dc25] passed and nine annual editions for that code returned headers. Full geography, release dates, comparable definitions and national workbook access remain open technical work, not successful checks. |

## Annual report route

Each header sidecar records the full official `files.hudexchange.info` URL, UTC retrieval time, HTTP status, content type and size. Last-Modified is a server header, not necessarily the first publication date. The file body was requested only for the 2025 report.

| District of Columbia count year | Header reply | Advertised bytes | Last-Modified (UTC date) |
|---|---|---:|---|
| 2016 | [404](evidence/dc-2016-report-head.json) | Not a data response | Not a data response |
| 2017 | [200 PDF](evidence/dc-2017-report-head.json) | 88,989 | 2019-03-28 |
| 2018 | [200 PDF](evidence/dc-2018-report-head.json) | 89,120 | 2019-03-28 |
| 2019 | [200 PDF](evidence/dc-2019-report-head.json) | 87,503 | 2020-01-07 |
| 2020 | [200 PDF](evidence/dc-2020-report-head.json) | 81,103 | 2021-03-17 |
| 2021 | [200 PDF](evidence/dc-2021-report-head.json) | 190,695 | 2022-02-04 |
| 2022 | [200 PDF](evidence/dc-2022-report-head.json) | 81,116 | 2022-12-19 |
| 2023 | [200 PDF](evidence/dc-2023-report-head.json) | 86,068 | 2023-12-15 |
| 2024 | [200 PDF](evidence/dc-2024-report-head.json) | 194,857 | 2024-12-27 |
| 2025 | [200 PDF](evidence/dc-2025-report-head.json) | 184,730 | 2026-06-09 |

## Workbook and index replies

| Address and request evidence | Outcome |
|---|---|
| [HUD User Annual Homeless Assessment Report index][ahar] ([GET](evidence/huduser-ahar.html.json)) | HTTP 202, zero bytes. No listing or workbook notice was readable. |
| [HUD Exchange program index][exchange] and [historical index][historical] ([GET one](evidence/exchange-index.html.json), [GET two](evidence/exchange-homeless.html.json)) | Both HTTP 404. These were identical 26,162-byte error pages. The [labeled sanitized program-index reply](evidence/exchange-index.html.sanitized) and [historical-index reply](evidence/exchange-homeless.html.sanitized) each remove one incidental form token. Original bytes are privately quarantined. The sidecars distinguish original and sanitized hashes and sizes. |
| HUD User and its documents host, 2007–2024 Continuum of Care workbook filename leads ([HUD User HEAD](evidence/huduser-2024-head.json), [documents HEAD](evidence/docs-2024-head.json)) | Empty HTTP 202 and HTTP 403 respectively. The [2024 Annual Homeless Assessment Report PDF lead](evidence/docs-2024-report-head.json) on the documents host also returned HTTP 403. |
| HUD Exchange 2007–2023, 2007–2024 and 2007–2025 Continuum of Care workbook filename leads ([2023 HEAD](evidence/exchange-2023-workbook-head.json), [2024 HEAD](evidence/pit-2024-head.json), [2025 HEAD](evidence/pit-2025-head.json)) | All HTTP 404. These guesses do not establish that the workbooks never existed or that no official replacement is available. |
| HUD Exchange 2007–2016 Continuum of Care workbook and 2016 Annual Homeless Assessment Report Part 1 ([workbook HEAD](evidence/pit-2016-head.json), [report GET](evidence/ahar-2016.pdf.json)) | Both returned HTTP 301 with an empty body to the [same official landing page][ahar16]. No numerical 2016 body or release date was verified. Redirect not followed within the request bound. |
| [HUD eGIS service][egis] ([GET](evidence/egis-cart.json.json)) | HTTP 200 for service schema. No Point-in-Time homelessness counts identified in its list of layer and table names. The Continuum of Care grantee-area layer is not evidence of counts. |
| [Point-in-Time Count Methodology Guide][guide] ([GET](evidence/methodology-guide.pdf.json)) | HTTP 200, 1,133,574 bytes, [original 2014 guide](evidence/methodology-guide.pdf). This is methodological documentation, not a second dataset test. |

## Policy and robots provenance

The reused evidence applies to these same federal publishers and hosts. None of the source-specific permissions for rows 4 and 5 transfers to HUD Point-in-Time counts. The earlier policy-page failure is a documentation gap rather than a new reuse restriction.

| Exact address | Saved response and metadata |
|---|---|
| [HUD Web Publication Standards][publication] | [Original PDF](../../row_05/evidence/hud-pub.pdf), [sidecar](../../row_05/evidence/hud-pub.pdf.json). |
| [HUD Departmental Web Policies and Web Management Structure][governance] | [Original PDF](../../row_05/evidence/hud-govern.pdf), [sidecar](../../row_05/evidence/hud-govern.pdf.json). |
| [HUD Exchange policy][exchange-policy] | [HTTP 404 response metadata](../../row_05/requests/q003-policy.json). Body not retained because of an incidental form-token field. |
| <https://www.hudexchange.info/robots.txt> | [HTTP 404 response metadata](../../row_05/requests/q003-web-robots.json). Body not retained because of an incidental form-token field. |
| <https://files.hudexchange.info/robots.txt> | [HTTP 404 response](../../row_05/evidence/q003-file-robots.txt), [sidecar](../../row_05/evidence/q003-file-robots.txt.json). |
| <https://www.huduser.gov/robots.txt> | [Empty response](../../row_04/evidence/q002-hud-robots.txt), [sidecar](../../row_04/evidence/q002-hud-robots.txt.json). |
| <https://docs.huduser.gov/robots.txt> | [HTTP 403 response](../../row_40/research_20261203T022819Z-35c5d659_592b2e656b75/evidence/docs-huduser-robots.txt), [sidecar](../../row_40/research_20261203T022819Z-35c5d659_592b2e656b75/evidence/docs-huduser-robots.txt.json). |
| <https://egis.hud.gov/robots.txt> | [HTTP 404 response](../../row_05/evidence/egis-robots.txt), [sidecar](../../row_05/evidence/egis-robots.txt.json). |
| <https://data.hud.gov/robots.txt> and <https://www.hud.gov/robots.txt> | [HUD Data 404 body](../../row_04/evidence/hud-data-robots.txt) and [sidecar](../../row_04/evidence/hud-data-robots.txt.json); [HUD main site robots file](../../row_04/evidence/hud-policy-robots.txt) and [sidecar](../../row_04/evidence/hud-policy-robots.txt.json). |
| [Current HUD catalog][catalog] and [legacy HUD catalog][legacy] | [Current body](../../row_40/research_20261203T022819Z-35c5d659_592b2e656b75/evidence/hud-catalog.json) and [sidecar](../../row_40/research_20261203T022819Z-35c5d659_592b2e656b75/evidence/hud-catalog.json.json); [legacy body](../../row_40/research_20261203T022819Z-35c5d659_592b2e656b75/evidence/hud-legacy-catalog.json) and [sidecar](../../row_40/research_20261203T022819Z-35c5d659_592b2e656b75/evidence/hud-legacy-catalog.json.json). |

## Follow-up and checks

Use the direct reports if the source is selected. First recover the official annual roster, annual release notices and count definitions. Check the 2021 unsheltered coverage and missing markers separately. Determine whether the workbook route has observations unavailable from the annual reports. Do not repeat the failed guesses without a verified new address or changed input. Verify the pre-2017 edition date by following the official 2016 landing lead on the next bounded pass. Keep count dates and release dates distinct. Do not assign a county value during collection.

[probe.py](probe.py) made 24 HTTP requests, with redirects disabled and no credentials. A first local launch used `python`, which was not installed and made no requests. The corrected launch used `python3`. The two HTTP 404 error replies were initially saved but matched a known website error body with a form token. The byte-for-byte originals were put in private quarantine. [sanitize_known_errors.py](sanitize_known_errors.py) verified the original hashes and produced the labeled sanitized evidence. The probe now recognizes the HTML token field before retaining website evidence. No observation, source notice or method was changed. PDF inspection used [inspect_pdf.cc](inspect_pdf.cc) against local Poppler because `pdftotext` was unavailable. See [validation](#validation).

[catalog]: https://data.hud.gov/data.json
[legacy]: https://www.hud.gov/sites/dfiles/Main/documents/HUDPUBLICDATASET.JSON
[selector]: https://www.hudexchange.info/programs/coc/coc-homeless-populations-and-subpopulations-reports/
[exchange]: https://www.hudexchange.info/programs/hdx/pit-hic/
[historical]: https://www.hudexchange.info/resource/3031/pit-and-hic-data-since-2007/
[ahar]: https://www.huduser.gov/portal/datasets/ahar.html
[ahar16]: https://www.hudexchange.info/resource/5178/2016-ahar-part-1-pit-estimates-of-homelessness/
[guide]: https://files.hudexchange.info/resources/documents/PIT-Count-Methodology-Guide.pdf
[egis]: https://egis.hud.gov/arcgis/rest/services/cart/CARTMapService/MapServer?f=pjson
[dc25]: https://files.hudexchange.info/reports/published/CoC_PopSub_CoC_DC-500-2025_DC_2025.pdf
[publication]: https://www.hud.gov/sites/documents/webpubstandards.pdf
[governance]: https://www.hud.gov/sites/documents/webpoliciesmgmtstructure.pdf
[exchange-policy]: https://www.hudexchange.info/website-privacy-policies/

## Validation

[validate.py](validate.py) passed the 24 named fields, nonempty findings, local references and citation labels. It checked 24 new request records, seven retained response hashes and sizes, and 12 reused provenance records. It verified nine annual PDF headers and summed their advertised sizes. Poppler 24.02.0 decoded all three report pages and 79 methodology pages and reproduced both reused policy quotes. The checks confirmed the reported code, count date, four published totals, a published zero and the Safe Haven footnote. The first validation invocation mistook a reused catalog JSON for a sidecar. The corrected check passed. The public artifact and decoded-data credential scan found zero matches. Privately verified two redactions and both original hashes. Repository-wide inventory and question checks belong to the coordinator. This test did not certify full geographic or historical coverage.

To reproduce the report and guide checks from this directory, use the saved response bodies. The private-quarantine verification is optional and requires the original worker’s quarantine files.

```sh
g++ -std=c++17 $(pkg-config --cflags poppler) inspect_pdf.cc -o inspect_pdf $(pkg-config --libs poppler)
./inspect_pdf evidence/dc-2025-report.pdf dc-inspection.txt
./inspect_pdf evidence/methodology-guide.pdf guide-inspection.txt
PYTHONDONTWRITEBYTECODE=1 python3 validate.py dc-inspection.txt guide-inspection.txt
rm inspect_pdf dc-inspection.txt guide-inspection.txt
```

## Release evidence reviewed December 3, 2026

HUD announced the 2016 edition on November 17, 2016. It reported 138 full and 72 partial unsheltered counts in the 2021 edition. The District of Columbia report retains em dashes in omitted breakdowns. HUD publication terms cover the report. The 2016 landing page and annual roster selector returned 404. Seek a new official roster or file index. Do not treat missing unsheltered breakdowns as zeros. [Sources and checks](../research_20261203T193537Z-9fe6a610_719f8fe08b74/supplement.md).
