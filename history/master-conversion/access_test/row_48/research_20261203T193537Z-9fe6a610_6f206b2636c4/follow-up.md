# Row 48: CDC Social Vulnerability Index — Q-026 supplement

**Recommended result: Ready by the direct CDC/ATSDR county CSV route.** [Q-026](../../../QUESTIONS.md) authorizes the original county files under the CDC conditions below. The direct route returned a valid 2022 District of Columbia county CSV without a key, consent screen, sign-in, fee or manual download. Nothing more is needed from Luke for this route. This supplement updates the [row 48 access record][prior-record] and uses the [prior terms and route investigation][prior-follow-up]. No collection or Esri data retrieval ran.

## Direct county CSV test

The [CDC/ATSDR download page][download-page], [selector XML receipt][selector] and [selector script receipt][script] identify the 2022 District of Columbia county CSV. The [saved file-host robots response][robots] returned HTTP 200 HTML with no robots rules under Q-002. The product notices do not state a request rate limit. No documentation was refetched.

| Request | Retrieval time (UTC) | Status and format | Original response | SHA-256 |
|---|---|---|---|---|
| GET [CDC/ATSDR direct 2022 District of Columbia county CSV][csv] | 2026-12-03T19:36:34.810488+00:00 | HTTP 200; `text/csv`; `Content-Length: 2200` | [2,200 bytes](evidence/svi-2022-district-of-columbia-county.body); [request receipt](evidence/svi-2022-district-of-columbia-county.request.json) | `50170533bbf5790f6b05ec296d5565eadb6c0e22db5eddb12cb845b7b0a45878` |

The [original response][csv] contains one county-equivalent observation and 158 unique columns. `ST` is `11`; `STCNTY` and `FIPS` are both the text `11001`. `COUNTY` and `STATE` are both `District of Columbia`. `RPL_THEMES` and all four theme percentiles are published as `0.0`. The [standard 2022 guide][guide] explains that this percentile is relative to its ranking cohort. The test uses the within-District of Columbia file, with one county equivalent. It says nothing about the District of Columbia's national rank. `E_TOTPOP` is `670587` and the `E_DAYPOP` adjunct is `1128364`. The guide says that adjunct variables do not contribute to SVI rankings. The 2022 edition uses 2018–2022 five-year ACS estimates and is not an observation for each year of that period.

There are no blank or `-999` cells in the [sample][csv]. The guide documents `-999` for unavailable Census inputs or values that CDC could not calculate. The sample has one negative value: `M_GROUPQ` is `-555555555`. The guide maps that field to ACS `B26001_001M`, the group-quarters population estimate margin of error. The guide does not explain this distinct marker. The file publishes the separate `MP_GROUPQ` field as `100.0`. Retain both exactly as published. Do not interpret the negative marker as a numerical margin of error, convert it to `-999`, or infer a replacement. The exact marker meaning should be checked against the edition-specific Census table notes before deciding how to use it.

## Terms, citation, and notices

The terms-table category for the direct file is **other conditions on use or publication, approved in Q-026**. The [CDC Use of Agency Materials page][policy] was not directly readable in the prior investigation. The [retained CDC Search response][policy-copy] and [receipt][policy-receipt] contain the policy text excerpt. It says “You may not change the substantive content of the materials” and “You must state that the material is otherwise available on the agency website for no charge.” Q-026 authorizes the direct county test and publication under those conditions. Preserve the original observations, geography, release notices, and citations. Identify any later SubstanceNet calculations separately. No change to the CDC policy documentation gap is claimed.

**Source:** Centers for Disease Control and Prevention/ Agency for Toxic Substances and Disease Registry/ Geospatial Research, Analysis, and Services Program. CDC/ATSDR Social Vulnerability Index 2022 Database District of Columbia. https://www.atsdr.cdc.gov/placeandhealth/svi/data_documentation_download.html Accessed on December 3, 2026. This follows the [publisher's suggested citation][download-page]. The original CDC/ATSDR Social Vulnerability Index is available [free from CDC/ATSDR][download-page]. Use of and links to these materials do not imply endorsement of SubstanceNet by CDC, ATSDR, HHS, or the United States Government.

**2022 edition LandScan attribution:** CDC/ATSDR's `E_DAYPOP` is an estimate derived from *LandScan USA 2021* daytime population, [DOI 10.48690/1527701](https://doi.org/10.48690/1527701). The [ORNL daytime metadata][landscan-metadata] credit is “Human Geography Group, Geospatial Science and Human Security Division, Oak Ridge National Laboratory; US DOD”. The [publisher's LandScan license][landscan-license] is [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), preserved in the [portal evidence][landscan-receipt]. The CDC/ATSDR CSV contains the CDC/ATSDR estimate, not the original LandScan raster. The LandScan license is not a license for the whole CDC/ATSDR CSV. See the [prior terms and route investigation][prior-follow-up] for the distinct LandScan inputs used in other editions.

## Limitations and next technical steps

- The [CDC/ATSDR download page][download-page] dates the 2022 release to May 21, 2024. It records the `MP_CROWD` correction on December 11, 2024. CDC/ATSDR states that the correction did not affect the index rankings, interactive map, or county map series. The same page dates the 2020 release to October 27, 2022, and records a 2020 housing burden and overall SVI correction after the original release. Do not assume that the two editions were released in October or exactly two years apart. The [FAQ][faq] describes a two-year update interval but does not establish a fixed release lag.
- The [prior record][prior-record] identifies the older editions and separate Puerto Rico ranking. Only one jurisdiction from one edition was measured. The national and Puerto Rico county rosters, edition-specific county boundary vintages across the study period, earliest exact county release, original 2016 and 2018 release dates, and latest release published before January 2017 remain unverified. Versions newer than the 2022 edition were not established by this test. Do not read the collection window as nine annual observations.
- The tested file is 2,200 bytes. The largest original file and total collection size are not stated in the [tested response][csv] or [download page][download-page]. Measure with official file evidence before a storage decision. No national or historical file was requested. The separate hosted Esri route remains untested for data and is not authorized for systematic retrieval under Q-026. No new technical failure occurred on the direct test. The earlier documentation gaps and alternative-route failures remain documented in the [prior investigations][prior-follow-up].

## Checks run

- `PYTHONDONTWRITEBYTECODE=1 python3 test_dc_county.py` made one request. The request and server body passed the programmed size and credential-pattern checks. No redirect was followed.
- `PYTHONDONTWRITEBYTECODE=1 python3 check_dc_county.py` verified one current and eight reused receipts, including the request addresses, retrieval times, byte counts, size cap, and SHA-256 hashes. CSV validation passed for the row count, unique columns, exact key published values, markers, UTF-8 byte-order mark, and CRLF line endings. The configured credential-pattern scan found no matches in the new artifacts. The CSV bytes were never rewritten.
- `git check-attr --all` for the saved response returned `text: unset`. The repository disables Git text normalization for the evidence path. The worker did not run global 61-row checks.

[prior-record]: ../research_20261203T022819Z-35c5d659_52da2aba29f6/record.md
[prior-follow-up]: ../research_20261203T022819Z-35c5d659_ef127aaca021/follow-up.md
[selector]: ../research_20261203T022819Z-35c5d659_ef127aaca021/evidence/county-selector.request.json
[script]: ../research_20261203T022819Z-35c5d659_52da2aba29f6/evidence/inventory-script.request.json
[robots]: ../research_20261203T022819Z-35c5d659_52da2aba29f6/evidence/svi2-robots.request.json
[guide]: https://www.atsdr.cdc.gov/place-health/media/pdfs/2024/10/SVI2022Documentation.pdf
[download-page]: https://www.atsdr.cdc.gov/place-health/php/svi/svi-data-documentation-download.html
[faq]: https://www.atsdr.cdc.gov/place-health/php/svi/svi-frequently-asked-questions-faqs.html
[csv]: https://svi2.cdc.gov/webapi/Documents/download?year=2022&type=csv&category=states_counties&name=DISTRICTOFCOLUMBIA_COUNTY
[policy]: https://www.cdc.gov/other/agencymaterials.html
[policy-copy]: ../../row_14/evidence/notice-rights.txt
[policy-receipt]: ../../row_14/evidence/notice-rights.txt.json
[landscan-metadata]: https://landscan.ornl.gov/metadata/usa/2021/conus_day_metadata.xml
[landscan-license]: https://landscan.ornl.gov/licensing
[landscan-receipt]: ../research_20261203T022819Z-35c5d659_ef127aaca021/evidence/ornl-portal-script.request.json
