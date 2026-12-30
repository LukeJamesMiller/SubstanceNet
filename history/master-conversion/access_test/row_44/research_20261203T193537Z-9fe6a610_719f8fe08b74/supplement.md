# Row 44: HUD Point-in-Time counts — historical follow-up

This supplements the [row 44 access record](../research_20261203T022819Z-35c5d659_f03954fab8a2/record.md). The existing Ready finding still rests on the official signed-out local report route. No bulk workbook was fetched and no geographic attribution was performed.

## Publication dates and count periods

| Annual Homeless Assessment Report Part 1 edition | HUD announcement date | Reference period |
|---|---|---|
| 2016 | **November 17, 2016.** [HUD news release 16-176](https://archives.hud.gov/news/2016/pr16-176.cfm) identifies the 2016 Annual Homeless Assessment Report to Congress and links HUD's 2016 national report and its state and local results page. [Receipt](evidence/press-2016-176.html.json). | One night in late January 2016, per the same news release. |
| 2017 | **December 6, 2017.** [HUD news release 17-109](https://archives.hud.gov/news/2017/pr17-109.cfm) publicizes the next annual edition. [Receipt](evidence/press-2017-109.html.json). | One night in January 2017, per the same news release. |
| 2021 | **February 4, 2022.** [HUD news release 22-022](https://archives.hud.gov/news/2022/pr22-022.cfm) explicitly says HUD released the 2021 Part 1 report that day. [Receipt](evidence/press-2022-022.html.json). | January 2021. The [District of Columbia Continuum of Care report](https://files.hudexchange.info/reports/published/CoC_PopSub_CoC_DC-500-2021_DC_2021.pdf) gives January 27, 2021, for `DC-500`. |

The 2016 Annual Homeless Assessment Report Part 1 is the latest annual Point-in-Time edition verified before January 2017. The next annual edition is documented in December 2017. This dates the annual publication, not the first release of any specific Continuum of Care file or a later reissue. Neither a server Last-Modified header nor the January reference month was used as a publication date.

The retained [2016 workbook HEAD](../research_20261203T022819Z-35c5d659_f03954fab8a2/evidence/pit-2016-head.json) and [2016 national PDF GET](../research_20261203T022819Z-35c5d659_f03954fab8a2/evidence/ahar-2016.pdf.json) both redirected to the same [HUD Exchange landing page](https://www.hudexchange.info/resource/5178/2016-ahar-part-1-pit-estimates-of-homelessness/). Following that destination yielded HTTP 404. The department's archived press release is separate evidence of publication and does not replace the missing workbook. The linked HUD Exchange report URL on the `www` host returned HTTP 404 to HEAD. The available press release does not supply the original Continuum of Care roster or workbook.

## 2021 edition differences

[HUD news release 22-022](https://archives.hud.gov/news/2022/pr22-022.cfm) says HUD waived the 2021 unsheltered count requirement in response to COVID-19. It reports 138 communities (36 percent of all communities) with full unsheltered counts and 72 additional communities with only a partial count. The latter reported totals without household or demographic characteristics. HUD says the national 2021 report estimates only sheltered homelessness nationally and covers unsheltered findings only in communities that counted. HUD also cautions that the sheltered counts could be depressed by reduced shelter occupancy or by safety concerns. These counts describe participation, not a list of the participating communities.

The [District of Columbia Continuum of Care report](evidence/dc-2021.pdf) returned HTTP 200, `application/pdf`, 190,695 bytes. See the [receipt](evidence/dc-2021.pdf.json). The printed `Total Homeless Persons` row has 3,352 in emergency shelter, 1,078 in transitional housing, 681 unsheltered and 5,111 total. The unsheltered and total household-type breakdown cells use an em dash (`—`), including for households without children. The footnote says HUD excluded the unsheltered population subtotals and all unsheltered subpopulation data for the reporting period and warns that unsheltered and total counts may be missing data. Do not read an em dash as zero. The observed total does not certify that the jurisdiction performed a full unsheltered survey.

The 2021 District of Columbia report states, “Safe Haven programs are included in the Transitional Housing category.” The [previously tested 2025 District of Columbia report](../research_20261203T022819Z-35c5d659_f03954fab8a2/evidence/dc-2025-report.pdf) instead includes Safe Haven in emergency shelter. This is a verified difference between the two reports. The first year of the category change is unverified. Keep the native labels and notes in any later snapshot.

## Annual roster and remaining access gaps

The [cataloged Continuum of Care report selector](https://www.hudexchange.info/programs/coc/coc-homeless-populations-and-subpopulations-reports/) returned HTTP 404. The candidate names-and-numbers document path returned HTTP 404. The [official 2021 Annual Homeless Assessment Report landing page](https://www.huduser.gov/portal/datasets/ahar/2021-ahar-part-1-pit-estimates-of-homelessness-in-the-us.html), linked by HUD news release 22-022, returned HTTP 202 with no body. Other national report leads did not yield PDFs. The 2016 edition date and 2021 waiver are established, but the annual national rosters, including the identities of communities with full or partial 2021 counts, remain unverified. The original 2016 Continuum of Care workbook, exact national geographic coverage, and release dates for other in-period editions remain unverified. If selected, use the working individual report route and seek a new first-party roster or file index lead. Do not repeat the failed URLs without a changed input. No new permission or owner action was identified.

## Access rules and provenance

Reused [HUD Web Publication Standards and HUD Departmental Web Policies](../research_20261203T022819Z-35c5d659_f03954fab8a2/record.md#policy-and-robots-provenance) for HUD-published web content and documents. They apply to the HUD Archives as official HUD content. No new substantive publication condition was found on the signed-out announcement or report route. Credit HUD without implying endorsement. The same provenance lists applicable robots findings for the other hosts. The newly requested [HUD Archives robots file](https://archives.hud.gov/robots.txt) returned HTTP 404 before any request to its press releases, setting no robots rule under Q-002. No sign-in, credentials, terms acceptance, payment or deliberate access-control evasion was used.

[probe.py](probe.py) records the exact request address, UTC time, HTTP outcome and original SHA-256 for body responses. It does not automatically follow redirects. Two HTTP 404 error pages contained the same incidental HTML form credential. The original responses were saved byte-for-byte to an account-only quarantine outside the repository before replacing one credential value in each public copy. The receipts record original and sanitized byte counts and hashes, as well as the redaction counts and method. No HUD observations or publication notices were changed. The two public files carry the `.sanitized` suffix. Quarantine paths and credential values are not part of the public evidence.

One 2016 PDF GET independently repeated the previously retained 301, because it was inadvertently included alongside the HUD User alternatives. It supplied no additional evidence and its redirect target was not requested again.

### Request receipts

The file extensions in failed-response paths name the requested artifact, not the returned format. No unsuccessful response was treated as a report or a roster.

| Evidence receipt | Method and response | Public response |
|---|---|---|
| [landing-2016.html](evidence/landing-2016.html.json) | GET 404 | [landing-2016.html.sanitized](evidence/landing-2016.html.sanitized) (26,156 bytes) |
| [count-2016-documentation.pdf](evidence/count-2016-documentation.pdf.json) | GET 202 | [count-2016-documentation.pdf](evidence/count-2016-documentation.pdf) (0 bytes) |
| [dc-2021.pdf](evidence/dc-2021.pdf.json) | GET 200 | [dc-2021.pdf](evidence/dc-2021.pdf) (190,695 bytes) |
| [huduser-2016.html](evidence/huduser-2016.html.json) | GET 202 | [huduser-2016.html](evidence/huduser-2016.html) (0 bytes) |
| [sheltered-2021-documentation.pdf](evidence/sheltered-2021-documentation.pdf.json) | GET 202 | [sheltered-2021-documentation.pdf](evidence/sheltered-2021-documentation.pdf) (0 bytes) |
| [archives-hud-robots.txt](evidence/archives-hud-robots.txt.json) | GET 404 | [archives-hud-robots.txt](evidence/archives-hud-robots.txt) (208 bytes) |
| [part1-2016.pdf](evidence/part1-2016.pdf.json) | GET 301 | [part1-2016.pdf](evidence/part1-2016.pdf) (0 bytes) |
| [part1-2021.pdf](evidence/part1-2021.pdf.json) | GET 404 | [part1-2021.pdf](evidence/part1-2021.pdf) (38 bytes) |
| [roster-selector.html](evidence/roster-selector.html.json) | GET 404 | [roster-selector.html.sanitized](evidence/roster-selector.html.sanitized) (26,156 bytes) |
| [full-title-part1-2021.pdf](evidence/full-title-part1-2021.pdf.json) | GET 404 | [full-title-part1-2021.pdf](evidence/full-title-part1-2021.pdf) (38 bytes) |
| [press-2016.html](evidence/press-2016.html.json) | GET 200 | [press-2016.html](evidence/press-2016.html) (11,692 bytes) |
| [press-index-2016.html](evidence/press-index-2016.html.json) | GET 403 | [press-index-2016.html](evidence/press-index-2016.html) (212 bytes) |
| [sheltered-title-part1-2021.pdf](evidence/sheltered-title-part1-2021.pdf.json) | GET 404 | [sheltered-title-part1-2021.pdf](evidence/sheltered-title-part1-2021.pdf) (38 bytes) |
| [press-2016-175.html](evidence/press-2016-175.html.json) | GET 200 | [press-2016-175.html](evidence/press-2016-175.html) (12,074 bytes) |
| [press-2016-176.html](evidence/press-2016-176.html.json) | GET 200 | [press-2016-176.html](evidence/press-2016-176.html) (14,746 bytes) |
| [press-list-2016.html](evidence/press-list-2016.html.json) | GET 404 | [press-list-2016.html](evidence/press-list-2016.html) (613 bytes) |
| [roster-2021.pdf](evidence/roster-2021.pdf.json) | GET 404 | [roster-2021.pdf](evidence/roster-2021.pdf) (38 bytes) |
| [press-link-2016-report](evidence/press-link-2016-report.json) | HEAD 404 | No body requested |
| [hud-gov-ahar-2016](evidence/hud-gov-ahar-2016.json) | HEAD 404 | No body requested |
| [nationwide-sheltered-2021.pdf](evidence/nationwide-sheltered-2021.pdf.json) | GET 404 | [nationwide-sheltered-2021.pdf](evidence/nationwide-sheltered-2021.pdf) (38 bytes) |
| [part1-docs-2021.pdf](evidence/part1-docs-2021.pdf.json) | GET 403 | [part1-docs-2021.pdf](evidence/part1-docs-2021.pdf) (111 bytes) |
| [press-2022-022.html](evidence/press-2022-022.html.json) | GET 200 | [press-2022-022.html](evidence/press-2022-022.html) (18,450 bytes) |
| [ahar-2021-official-landing.html](evidence/ahar-2021-official-landing.html.json) | GET 202 | [ahar-2021-official-landing.html](evidence/ahar-2021-official-landing.html) (0 bytes) |
| [press-2017-109.html](evidence/press-2017-109.html.json) | GET 200 | [press-2017-109.html](evidence/press-2017-109.html) (17,354 bytes) |

## Checks

Poppler 24.02.0 decoded both pages of the 2021 local PDF. [validate.py](validate.py) passed all 24 receipts, all 22 saved body sizes and hashes, both earlier redirect pointers, the 2016 and 2017 press dates, the 2021 waiver and participation counts, and the 2021 local count, category and marker checks. No saved body exceeded 10 MB. The private check reproduced both sanitized bodies from the private originals, verified both original hashes and confirmed account-only permissions. A scan found zero credential-pattern matches in the public evidence, supplement, and decoded PDF. These checks do not certify roster completeness or the availability of the original 2016 data. Repository-wide checks belong to the coordinator.

To reproduce the offline checks from this directory:

```sh
g++ -std=c++17 $(pkg-config --cflags poppler) ../research_20261203T022819Z-35c5d659_f03954fab8a2/inspect_pdf.cc -o inspect_pdf $(pkg-config --libs poppler)
./inspect_pdf evidence/dc-2021.pdf dc-2021.txt
PYTHONDONTWRITEBYTECODE=1 python3 validate.py dc-2021.txt
rm inspect_pdf dc-2021.txt
```

`--verify-quarantine` additionally verifies the private files on the investigation host.
