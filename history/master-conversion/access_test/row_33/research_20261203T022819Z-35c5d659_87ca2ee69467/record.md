# Row 33 — Census Small Area Health Insurance Estimates

| Field | Finding |
|---|---|
| Row | 33 in [`protocols/candidate_sources.md`](../../../protocols/candidate_sources.md). |
| Source | Census Small Area Health Insurance Estimates. The [U.S. Census Bureau program page][program] describes model-based estimates of health insurance coverage for counties and states. |
| Official pages | The [program][program], [data routes][data], [dataset catalog][catalog], [American Community Survey series][acs], [historical Current Population Survey series][cps], [2023 supplement][supplement], [technical documentation][tech], [file layout index][layouts], [2008–2024 layout][layout], [source and accuracy][accuracy], [user notes][notes], [age group note][agenote], [frequently asked questions][faq], [geographies][geo], [newsroom][newsroom], and [publication list][pubs] were consulted. The [bulk directory][files], [older parent directory][parent], [API description][api], and [interactive tool listing][tools] are official routes. The [request records](evidence/) give every inspected address, time and hash. |
| Routes | **Bulk files:** [national annual CSV and text ZIPs][files], including the separate [2023 supplement][supplement]. The [dataset catalog][catalog] links earlier products for 2000, 2001 and 2005–2007. **API:** [Census Data API program documentation][api] links `https://api.census.gov/data/timeseries/healthins/sahie` and documents year/geography subsetting. **Interactive form:** the [listed landing page][oldtool] redirects to the [Census interactive site][newtool] for tables, maps and graphs. The response was an application shell. Numerical retrieval and any export behind this shell were not tested. Online file downloads do not require a person at a browser. |
| Barrier | Bulk: none. The [annual test][test] worked without a key, sign-in, or click-through. API: separate [terms][apiterms] and an API key in the [published query examples][api]. The earlier [API robots response][apirobotsfile] was HTTP 200 with a rejection page, not directives. Interactive form: none disclosed by the [public shell][newtool]; underlying access unverified. |
| Terms files | See [policy and robots evidence](#policy-and-robots-evidence). The Census Bureau's open-data and citation statements cover its own public data. The [annual data page][acs], [supplement][supplement], and [file layout][layout] do not state a separate file license or a reuse exception. |
| Terms result | **Bulk: passes, attribution.** “The U.S. Census Bureau publishes its data as open data, meaning it is freely available for use and re-use by the public.” [Open Government][open]. **API: other condition; not used.** “You agree to indemnify and hold harmless the Census Bureau, its contractors, employees, agents, and the like from and against any and all claims and expenses including attorney's fees, arising out of your use of the API, including but not limited to violation of this Agreement.” [Census Data API Terms of Service][apiterms]. The separate row-2 ruling in Q-001 does not approve or rule out this product's API. The file route supplies the verified periods and no unique API content was identified. No agreement was accepted. **Interactive:** no separate reuse terms stated on the [public shell][newtool]. |
| Automated access | The [open-data policy][policy] points to public files and does not specify a restriction on automating these file downloads. The applicable [website robots][webrobots] group says `User-agent: *` and `Disallow: /search-results.html`; no such path was requested. The [file-server robots][filerobots] lists specific bots but no wildcard or SubstanceNet rule. The [API terms][apiterms] contemplate programmatic use subject to the agreement. No interactive query or API request was made. |
| Attribution wording | “Use the suggested citation if one is provided with the publication, data, code, or tool.” The [Census Bureau citation guidance][cite] also says, “Data users who create their own estimates using data from disseminated tables and other data should cite the Census Bureau as the source of the original data only.” The [series layout][layout] states “Source: Small Area Health Insurance Estimates Program, U.S. Census Bureau.” The [API terms][apiterms] state “This product uses the Census Bureau Data API but is not endorsed or certified by the Census Bureau.” The outside API notice is not a condition of the bulk archives. |
| Test fetch | The [2013 annual archive GET][test] on 2026-12-03 at 03:13:28 UTC returned HTTP 200, `application/zip`, 8,373,078 bytes. The [saved unchanged ZIP](evidence/sahie-2013-csv.zip) has SHA-256 `83f17ce5816b358a442966cfbf4d70f7f2b15453b6727f591ca2f0c1f1756158`. The [2024 annual archive HEAD][latest] on 2026-12-03 at 03:13:22 UTC returned HTTP 200, `application/zip`, `Content-Length: 13653790`. Its body was not requested. Both [request records](#test-evidence) are retained. |
| Native geography | State and county or county-equivalent. [File layout][layout]: `geocat` 40 is state and 50 is county. `statefips` and `countyfips` are separate text identifiers; the sample keeps `01` and `001`, not integers. The geography vintage for each release is **not stated** in the inspected layout or [geography landing page][geo]. Confirm county-equivalent boundaries by edition, including Connecticut planning regions and Alaska geography changes, before using them. |
| Area covered | The [FAQ][faq] describes annual state and county estimates. The [2013 archive][test] has 50 states and the District of Columbia, and no American Samoa, Guam, Northern Mariana Islands, Puerto Rico or U.S. Virgin Islands state codes. The FAQ mentions that the underlying American Community Survey samples Puerto Rico municipios, not that this program publishes estimates for them. The [current annual page][acs] lists one national file per year and no separately published territory files. The current archive was not downloaded to check individual jurisdiction rows. |
| Native time step | Annual model-based estimate by named calendar year, not monthly or quarterly. The [layout][layout] labels `year` “Year of Estimate.” `PCTUI` is the percent uninsured within the specified demographic and income category. `PCTELIG` uses the all-income denominator. The [FAQ][faq] and [layout][layout] define sex, age and income strata. Age 65 or older is not represented by the documented age categories. County rows have all races together; race-specific records are state-level. |
| First and last period | Earliest listed experimental estimate: **2000**; [dataset catalog][catalog] then shows 2001, [2005–2007][cps] and [2008–2024][acs]. No 2002–2004 edition is listed. Latest annual estimate verified: **2024**, with an [August 2026 file date][latest]. The separate [2023 supplement][supplement] does not extend the last observation year. No official 2025 annual file was verified. |
| Collection period held | The [annual data page][acs] lists **2017–2024** estimate years. The [file directory][files] dates the 2016–2023 files during 2017–2025. The 2024 estimate and the 2023 supplement were posted in 2026. See the [inventory and pre-2017 caveat](#release-inventory). |
| Release schedule | Annual. The [bulk directory][files] shows March, April, July and August dates, with annual files for 2017–2024 appearing roughly 15–19 months after December of their estimate year. The [FAQ][faq] describes an original October 2011 release of 2009 estimates. A guaranteed future publication month is not stated. |
| Revisions | The [FAQ][faq] records a 2009 correction and a 2013 method update to compare with 2014. The [tested archive][test] labels its 2013 rows `Updated` and dates the updated version to May 2016 in the preamble. The [current layout][layout] has no provisional/final flag. No general policy guaranteeing whether old values will be revised was found. The [2023 supplement][supplement] includes the standard 2023 estimates plus extra strata, not a replacement established by this test. |
| History kept | Older observations remain on the [annual data page][acs] and [historical index][catalog]. The [2013 method-comparison ZIP][comparison] and the interactive tool described in the [FAQ][faq] expose the original and updated 2013 estimates separately from the ordinary 2013 file. No guarantee that every original release or every pre-correction file remains available was stated in those sources. |
| Suppression | The [layout][layout] states, “Values for Kalawao, HI (15-005) should be considered N/A or missing.” In the [test file][test], all 78 such rows carry `.` in both `PCTUI` and its margin of error. The layout states, “MOEs of zero should be assumed to be <1 for counts and <0.1 for percentages.” These zeros are not suppression. The [accuracy page][accuracy] describes disclosure limitation but does not state a numeric cell suppression threshold or a complete marker glossary. |
| Definition breaks | See [documented differences](#documented-differences). The [layout][layout] adds four state-only race categories in 2021 and an ages 21–29 category in 2024. The [2023 supplement][supplement] has the new age stratum for 2023 apart from the standard 2023 archive. Model input and county boundary details by year remain open. |
| Size | The [directory][files] estimates about **86 MiB** for one file per reported in-scope estimate year (2017–2024), about **99 MiB** also counting the supplement, before earlier releases or a second format. The largest in-scope estimate files are listed as about 13 MiB. The measured 2024 CSV archive is **13,653,790 bytes**; the exact supplement size is not stated by the inspected index. The historical 2013 method-comparison ZIP is outside the in-scope estimate years and listed as 14 MiB. See [inventory](#release-inventory). |
| Rate limits | No numerical limit for these bulk paths is stated in the [Census open-data policy][policy] or applicable [website][webrobots] and [file-server][filerobots] rules. The [API page][api] advises subsetting large queries. The [API terms][apiterms] reserve a right to limit use. A numerical limit was not verified for the API. |
| Needs from Luke | None for the [bulk route][acs]. The optional API would need an approved agreement and a key, stored as `CENSUS_API_KEY` if needed; never requested. No unique release was identified on that route and there is no proposed owner question. |
| Result | **Ready by official bulk file.** The [historic download][test] and [current header test][latest] verified the file route under the passing file terms. Discovery gaps remain for exact original release dates around January 2017, current geographic vintages and definition notes, and any future 2025 file. Do not treat these gaps as a fixed source list or choose an estimate variant. |

## Policy and robots evidence

These policy copies are the same U.S. Census Bureau institutional statements and same-host robots evidence used for [row 2](../../row_02/record.md#terms-evidence). The Census Bureau is also the publisher of the [Small Area Health Insurance Estimates files][layout]. The two host rules apply to the website pages and bulk file addresses, respectively. No separate file-use agreement was presented. The alternate API terms are recorded but not accepted.

| Saved copy | Address | UTC | SHA-256 |
|---|---|---|---|
| [policies.html](../../row_01/evidence/policies.html) | <https://www.census.gov/about/policies.html> | 2026-12-02T21:46:40+00:00 | `64a9b8fa19800f7f0083c7fbf9f53338f5b210cca76c1ee12b676f72dbaeae84` |
| [open-gov.html](../../row_01/evidence/open-gov.html) | <https://www.census.gov/about/policies/open-gov.html> | 2026-12-02T21:43:20+00:00 | `d852565863684ce5a7f9f9d97d620cd40499889b16cd4e9e49f5d307173c0f71` |
| [open-data.html](../../row_01/evidence/open-data.html) | <https://www.census.gov/topics/research/research-transparency-public-access/open-data.html> | 2026-12-02T21:46:43+00:00 | `93d00da45a86668b8aa8a101f3c934e2bc90a4c89826eb858f59429da626812a` |
| [citation.html](../../row_01/evidence/citation.html) | <https://www.census.gov/about/policies/citation.html> | 2026-12-02T21:43:19+00:00 | `57fc505296550fa204f2aef22e9c1fc0e54553f9b8e3e6fb2f3d7223c8199137` |
| [census-robots.txt](../../row_01/evidence/census-robots.txt) | <https://www.census.gov/robots.txt> | 2026-12-02T21:43:01+00:00 | `3e644e79e72fc4eb5fd91d3d35f26fee38a05c13ffb9f36918606c1ca08f3871` |
| [files-robots.txt](../../row_01/evidence/files-robots.txt) | <https://www2.census.gov/robots.txt> | 2026-12-02T21:43:01+00:00 | `556079bfdc70dd9a582e93f15d6ce906c00338960ece05ef6126e29ada018627` |
| [api-terms.html](../../row_02/evidence/api-terms.html) | <https://www.census.gov/data/developers/about/terms-of-service.html> | 2026-12-02T21:53:35+00:00 | `7c64ac73ad63906ef277ce604822596794200f5dbc97dfb9bbb93228fb10459e` |
| [api-robots.txt][apirobotsfile] | <https://api.census.gov/robots.txt> | 2026-12-02T21:53:35+00:00 | `aecf77c56fed985bf4c646d6ce04977e7390a61e1a0b2d2cd4051449b1dc9d6c` |

## Release inventory

Dates and sizes below are file directory labels from the [Census Bureau annual file server][files]. They are not necessarily original publication dates. The [annual product page][acs] confirms the annual estimate labels. The [bulk archive][files] separately lists ordinary annual CSV and text formats. These size estimates count one format only. They are not a format or release-selection ruling.

| Estimate year and format | Listed file date | Rounded CSV ZIP size |
|---|---|---|
| [2014 CSV](https://www2.census.gov/programs-surveys/sahie/datasets/time-series/estimates-acs/sahie-2014-csv.zip) | 2017-04-06 (file copy) | 9.7 MiB |
| [2015 CSV](https://www2.census.gov/programs-surveys/sahie/datasets/time-series/estimates-acs/sahie-2015-csv.zip) | 2017-04-06 | 9.6 MiB |
| [2016 CSV](https://www2.census.gov/programs-surveys/sahie/datasets/time-series/estimates-acs/sahie-2016-csv.zip) | 2018-03-28 | 9.6 MiB |
| [2017 CSV](https://www2.census.gov/programs-surveys/sahie/datasets/time-series/estimates-acs/sahie-2017-csv.zip) | 2019-04-09 | 9.6 MiB |
| [2018 CSV](https://www2.census.gov/programs-surveys/sahie/datasets/time-series/estimates-acs/sahie-2018-csv.zip) | 2020-04-09 | 9.6 MiB |
| [2019 CSV](https://www2.census.gov/programs-surveys/sahie/datasets/time-series/estimates-acs/sahie-2019-csv.zip) | 2021-04-16 | 9.6 MiB |
| [2020 CSV](https://www2.census.gov/programs-surveys/sahie/datasets/time-series/estimates-acs/sahie-2020-csv.zip) | 2022-08-11 | 11 MiB |
| [2021 CSV](https://www2.census.gov/programs-surveys/sahie/datasets/time-series/estimates-acs/sahie-2021-csv.zip) | 2023-08-03 | 11 MiB |
| [2022 CSV](https://www2.census.gov/programs-surveys/sahie/datasets/time-series/estimates-acs/sahie-2022-csv.zip) | 2024-07-25 | 11 MiB |
| [2023 CSV](https://www2.census.gov/programs-surveys/sahie/datasets/time-series/estimates-acs/sahie-2023-csv.zip) | 2025-07-31 | 11 MiB |
| [2024 CSV][latest] | 2026-08-06 | 13 MiB |
| [2023 supplement CSV][supfile] | 2026-08-06 | 13 MiB |

**Pre-January-2017 release.** The newest edition actually confirmed with a pre-cutoff release label in the retained artifacts is the **2013 updated estimate**, dated May 2016 in the [tested file][test]. The [FAQ][faq] says it was prepared for comparisons with the **2014 estimate**, making 2014 a candidate for the latest pre-cutoff release. Its archive date alone does not establish that: the [file directory][files] assigns April 6, 2017 to *every* annual ZIP through 2015, including the tested 2013 archive with the May 2016 release label and an August 2016 CSV creation date. The original publication dates for 2014 and 2015 are not stated in the retained inventory, newsroom index, or publication list. Verify contemporaneous 2014 and 2015 release notices before settling the preceding release. Do not infer a publication date from the archive modification time.

## Documented differences

- The [annual data page][acs] advises against comparing the 2008 and later American Community Survey-based estimates with the prior Current Population Survey-based series. This break precedes the collection period.
- The [FAQ][faq] says the 2014 model began using more up-to-date Medicaid and Children's Health Insurance Program inputs. The historical 2013 update was designed for comparison with 2014. The [age group note][agenote] adds ages 21–64 beginning in 2014.
- The [layout][layout] adds four race groups beginning with 2021 estimates. They are available only at state level.
- The [layout][layout] adds ages 21–29 to the standard 2024 release. The [2023 supplement][supplement] includes that age group by sex, state-level race or ethnicity, and income while retaining standard 2023 observations. Do not treat overlapping observations as new county-years. The separate [supplement layout](https://www2.census.gov/programs-surveys/sahie/technical-documentation/file-layouts/sahie-file-layout-2023-sup.pdf) was identified but not retrieved.
- The inspected [source and accuracy page][accuracy] gives model-wide uncertainty and disclosure caveats, not a year-specific methodology inventory. Review annual technical notes for the pandemic-year inputs, boundary changes and any other year-specific revisions if the source is selected.

## Test evidence

- [2013 GET provenance](evidence/sahie-2013-csv.zip.json) and [2013 ZIP](evidence/sahie-2013-csv.zip). The 2013 file is smaller than the 2014–2019 bundles in the [index][files] and tests the historical release family with a documented pre-January-2017 update. The ZIP contains one CSV, 65,561,974 bytes when read in memory. Only the original compressed response is saved.
- [2024 HEAD provenance](evidence/sahie-2024-headers.json). The current edition exceeds 10 MB. No body was downloaded. The supplement is separately listed but not tested as another transport; it shares the same bulk route.
- [Interactive 301 response record](evidence/interactive.html.json) and [200 target-shell record](evidence/interactive-target.html.json). The new address served HTML, not a numerical estimate. Use the passing bulk route rather than the interactive shell. No failed access requires action from Luke.
- The [2013 ZIP][test] has 260,148 records: 14,994 state records and 245,154 county records for 3,143 county identifiers. The preamble defines `Original` and `Updated`, but every observed row is `Updated`. County data contain all-race rows, not race-specific county estimates. Autauga County, Alabama (`01`, `001`) reports `13.4` percent uninsured and a margin of error of `1.2` for under 65, both sexes, all races and all income levels in that estimate. The ZIP retains the column spacing, preamble and all observations.

## Checks and limitations

- Ran the [bounded request program](probe.py) for 24 requests. It used the required User-Agent. There were 23 HTTP 200 responses and one HTTP 301 on the old interactive URL. The target worked as an HTML application shell. No Census Data API agreement was accepted and no API request was sent.
- Ran the [offline validator](validate.py). All 24 provenance records, 23 saved body hashes and sizes, eight reused policy hashes, and the 2024 header check passed. All saved bodies are below 10 MB. No Mapbox credential-pattern match was found in saved bodies, provenance, or the decompressed CSV. No decompressed data file was written.
- The first CSV validation assumed both 2013 versions were present because the preamble defines both. It failed the version check. The inspected records contain only the updated version. After correcting this expectation, ZIP integrity, exact columns and record widths, count, estimate year, jurisdiction and FIPS checks passed. No source values were changed.
- Read the saved [file layout][layout] with [a local extraction utility](read_layout.cpp), compiled against Poppler `24.02.0-1ubuntu9.11` with g++ `4:13.2.0-7ubuntu1`. The output was printed, not saved as source bytes.
- Historical release publication dates, other annual geographies, complete suppression documentation, and all year-specific method breaks remain unverified. These are verification tasks, not evidence of missing data or grounds to claim that every specification check passed. No additional technical request was made after the request budget. If selected, identify the original Census release notices for 2014 and 2015 and check year-specific boundary and methodological documentation before attributing observations. Recheck the 2025 edition at collection.

[program]: https://www.census.gov/programs-surveys/sahie.html
[data]: https://www.census.gov/programs-surveys/sahie/data.html
[catalog]: https://www.census.gov/programs-surveys/sahie/data/datasets.html
[acs]: https://www.census.gov/data/datasets/time-series/demo/sahie/estimates-acs.html
[cps]: https://www.census.gov/data/datasets/time-series/demo/sahie/estimates-cps.html
[supplement]: https://www.census.gov/data/datasets/2026/demo/sahie/2023-sahie-supplement.html
[tech]: https://www.census.gov/programs-surveys/sahie/technical-documentation.html
[layouts]: https://www.census.gov/programs-surveys/sahie/technical-documentation/file-layouts.html
[layout]: https://www2.census.gov/programs-surveys/sahie/technical-documentation/file-layouts/sahie-file-layout-2008-2024.pdf
[accuracy]: https://www.census.gov/programs-surveys/sahie/technical-documentation/source-and-accuracy.html
[notes]: https://www.census.gov/programs-surveys/sahie/technical-documentation/user-notes.html
[agenote]: https://www.census.gov/programs-surveys/sahie/technical-documentation/user-notes/new-age-group.html
[faq]: https://www.census.gov/programs-surveys/sahie/about/faq.html
[geo]: https://www.census.gov/programs-surveys/sahie/geographies.html
[newsroom]: https://www.census.gov/programs-surveys/sahie/newsroom.html
[pubs]: https://www.census.gov/programs-surveys/sahie/library/publications.html
[parent]: https://www2.census.gov/programs-surveys/sahie/datasets/
[files]: https://www2.census.gov/programs-surveys/sahie/datasets/time-series/estimates-acs/
[api]: https://www.census.gov/programs-surveys/sahie/data/api.html
[tools]: https://www.census.gov/programs-surveys/sahie/data/tools.html
[oldtool]: https://www.census.gov/data/data-tools/sahie-interactive.html
[newtool]: https://www.census.gov/data-tools/demo/sahie/index.html
[open]: https://www.census.gov/about/policies/open-gov.html
[policy]: https://www.census.gov/topics/research/research-transparency-public-access/open-data.html
[cite]: https://www.census.gov/about/policies/citation.html
[apiterms]: https://www.census.gov/data/developers/about/terms-of-service.html
[webrobots]: https://www.census.gov/robots.txt
[filerobots]: https://www2.census.gov/robots.txt
[apirobotsfile]: ../../row_02/evidence/api-robots.txt
[test]: https://www2.census.gov/programs-surveys/sahie/datasets/time-series/estimates-acs/sahie-2013-csv.zip
[latest]: https://www2.census.gov/programs-surveys/sahie/datasets/time-series/estimates-acs/sahie-2024-csv.zip
[supfile]: https://www2.census.gov/programs-surveys/sahie/datasets/time-series/estimates-acs/sahie-2023-sup-csv.zip
[comparison]: https://www2.census.gov/programs-surveys/sahie/datasets/time-series/estimates-acs/sahie-2013-method-comparison-csv.zip
