# HUD-USPS ZIP Code Crosswalk and Census ZCTA relationship files

**Ready for both products.** The [HUD API returned ZIP-to-county address ratios](#hud-api-and-quarterly-coverage) for every quarter from 2017 Q1 through 2025 Q4. A postal ZIP Code and a Census Bureau ZIP Code Tabulation Area (ZCTA) are not interchangeable. The [2010 Census Bureau file][data10] contains 33,120 ZCTAs, of which 9,036 intersect more than one county. It contains no quarterly USPS residential, business, other, or total address ratios. The Census Bureau also cautions: “Not all valid ZIP Codes are represented by a 2020 ZCTA.” [ZCTA delineation guidance][zcta]. No allocation rule has been chosen.

| Field | Finding |
|---|---|
| Row | [4 in the candidate list](../../protocols/candidate_sources.md#geography). |
| Source | [HUD-USPS ZIP Code Crosswalk and Census ZCTA relationship files](../../protocols/candidate_sources.md#geography). Two products in one row. |
| Official pages | **HUD:** [research portal][research], [crosswalk file page][hudfiles], [API documentation][hudapi] and [API Terms of Service][hudterms]. The three HUD User pages returned no text. See [HUD route search](#hud-route-search) for the agency catalogs checked. **Census Bureau:** [relationship file index][index], [2010 files][release10], [2020 files][release20], [2010 layout][layout10], [2020 layout][layout20], and [ZCTA delineation guidance][zcta]. See also the [policy and robots evidence](#policy-and-robots-evidence) and [file evidence](#file-evidence). |
| Routes | **HUD:** [Q-002](../../QUESTIONS.md#q-002-ruled) identifies the [API endpoint][hudendpoint]. The [single-ZIP queries](#hud-api-and-quarterly-coverage) returned quarterly county relationships. The [crosswalk file selection page][hudfiles] is a web-form lead for bulk files. Neither the guide nor the file page returned instructions. Neither [HUD catalog][catalog] nor the [older public data listing][oldcatalog] identified an alternative. **Census Bureau:** direct national text file, [2010][data10] and [2020][data20]. Neither [release page][release20] nor the [2010 page][release10] identifies an API or sign-in for these files. |
| Barrier | **HUD API:** account, consent and token. Luke registered, accepted the terms and supplied `HUD_API_TOKEN` ([Q-002](../../QUESTIONS.md#q-002-ruled), [Q-006](../../QUESTIONS.md#q-006-ruled)). No sign-in, browser copy or manual download is needed for this test. Access requirements for the [alternate file form][hudfiles] were not visible. **Census Bureau:** none on the [bulk route][data10]. |
| Terms files | [Policy and robots evidence](#policy-and-robots-evidence) lists saved bodies, addresses, times and SHA-256 hashes. The [four HUD User replies](#hud-user-documentation-check) preserve the empty responses as received. Neither the [API Terms of Service][hudterms] nor any product license text could be read. The [agency open-data policy][hudopen] does not identify product-specific terms. No separate Census Bureau file license appeared on the [2010][release10] or [2020][release20] download page. |
| Terms result | **HUD: approved by Luke under [Q-006](../../QUESTIONS.md#q-006-ruled).** “I authorize SubstanceNet's use and public redistribution of the returned crosswalk data.” The [terms request][hudterms] returned an empty HTTP 202. It supplies no text to quote or classify. The ruling, not that reply or the general [open-data guidance][hudopen], authorizes use and publication. **Census Bureau: pass, attribution.** “The U.S. Census Bureau publishes its data as open data, meaning it is freely available for use and re-use by the public.” [Open Government][open]. “Data users who create their own estimates using data from disseminated tables and other data should cite the Census Bureau as the source of the original data only.” [Public-Use Statement][cite]. |
| Automated access | **HUD User:** no robots rule in the [empty HTTP 202 reply](evidence/q002-hud-robots.txt.json) under [Q-002](../../QUESTIONS.md#q-002-ruled). The [API Terms of Service][hudterms] and [API documentation][hudapi] also returned zero bytes; the API conditions for automated requests remain unknown. [Q-006](../../QUESTIONS.md#q-006-ruled) authorizes the [API requests](#hud-api-and-quarterly-coverage). No web login was made. The [agency robots file][mainrobots] includes `User-agent: *`, `Disallow: /search/`, and `Disallow: /user/login`. It applies only to `www.hud.gov`. The [catalog robots address][catalogrobots] returned 404; it is not the HUD User host. **Census Bureau:** [open data guidance][openfiles] is silent on automation for these files. The [website policy][webrobots] says `User-agent: *` and `Disallow: /search-results.html`. The [file host][filerobots] names other clients. Neither bars these paths. |
| Attribution wording | **HUD:** not stated in the [2025 Q4 reply][hudsample] or its [recorded notice headers](evidence/q006-zip-county.txt.json). No product-specific wording could be read at [HUD User][hudapi]. This does not establish that none exists. **Census Bureau:** “Use the suggested citation if one is provided with the publication, data, code, or tool.” [Citing Census Bureau Data][cite]. No file-specific citation template is stated on the [2010][release10] or [2020][release20] product page. |
| Test fetch | **HUD:** one authenticated GET for `02108` in 2025 Q4 returned HTTP 200 and 213 bytes of JSON. The [2025 Q4 reply][hudsample] contains one county. The [HUD API replies](#hud-api-and-quarterly-coverage) give the exact address, time, body and metadata for it and the checks of other quarters. A separate [inventory lead][hudlist] returned a 60-byte JSON 404, not a list. **Census Bureau:** one GET for [the smaller national file][data10] returned HTTP 200. Both [sizing requests](file-headers.json) returned HTTP 200. See the [exact requests and saved file](#file-evidence). The 2020 data body was not downloaded. |
| Native geography | **HUD:** a postal ZIP Code and a county. The [2025 Q4 reply][hudsample] identifies the relationship as `zip-county`. It returns five-character strings `02108` (`zip`) and `25025` (`geoid`). County vintage: not stated in the reply or accessible [catalog guidance][hudopen]. **Census Bureau:** [2010 ZCTA and 2010 county or equivalent][layout10], then [2020 ZCTA and 2020 county or equivalent][layout20]. The [2010 file][data10] has `ZCTA5`, `STATE` (two digits), `COUNTY` (three), and `GEOID` (five). The 2020 identifiers are `GEOID_ZCTA5_20` and `GEOID_COUNTY_20`. ZCTAs are polygons built from census blocks, not postal delivery routes. [ZCTA guidance][zcta]. |
| Area covered | **HUD:** Boston, Massachusetts (`BOSTON`, `MA`) in the [2025 Q4 reply][hudsample]. The sample does not establish coverage of other ZIP Codes, states, the District of Columbia or territories. A national coverage statement was not readable at the [product page][hudfiles]. **Census Bureau:** the [2010 file][data10] contains all 50 states, the District of Columbia, and Puerto Rico. No other territory appears. It has 3,221 distinct county identifiers. The [2020 explanation][doc20] describes national coverage including all counties and county equivalents; it does not enumerate territories. No per-territory count is claimed for the unrequested 2020 body. |
| Native time step | **HUD:** quarterly. Each of the [HUD API replies](#hud-api-and-quarterly-coverage) identifies its `year` and `quarter`. **Census Bureau:** a decennial geographic relationship, not a quarterly weight. Each [release][index] describes intersections within that vintage. |
| First and last period | **HUD:** the [HUD API replies](#hud-api-and-quarterly-coverage) prove availability from at least 2016 Q4 through 2025 Q4. These are the endpoints tested, not necessarily the first and last quarters published. The full bounds were not stated in the [agency catalogs](#hud-route-search). **Census Bureau:** first and last national ZCTA-to-county files found on the index: [2010][release10], [2020][release20]. The [2000 tab][release00] lists other relationships. The presence of ZCTA statistics in Census 2000 is not evidence of this particular county file. |
| Collection period held | **HUD:** all four quarters of each year from 2017 through 2025. The [HUD API replies](#hud-api-and-quarterly-coverage) enumerate all 36, plus the immediately preceding quarter, 2016 Q4. They do not give posting dates. **Census Bureau:** [2020][release20] in the collection interval, [2010][release10] preceding it. The server dates the 2010 file March 11, 2013, and the 2020 file December 9, 2021. See [2010 directory][dir10] and [2020 directory][dir20]. The [2022 Connecticut ZCTA file][release22] concerns **county subdivisions**, not a new national ZCTA-to-county release. The [2023][release23] and [2024][release24] tabs do not list a new national county file. |
| Release schedule | **HUD:** quarterly periods in the [HUD API replies](#hud-api-and-quarterly-coverage). Publication dates and lag after quarter end: not stated in the replies or readable on the [file page][hudfiles]. **Census Bureau:** one file for each of the two decennial definitions on the [index][index]. Fixed lag between census day and release: not stated. The [server dates][dir20] are modification dates, not a publication schedule. |
| Revisions | **HUD:** no provisional/final flag in the [HUD API replies](#hud-api-and-quarterly-coverage). Correction and replacement policy: not stated in the available [HUD evidence](#hud-user-documentation-check). **Census Bureau:** the [2010][layout10] and [2020][layout20] layouts contain no provisional/final field. A policy for replacing or correcting files within a vintage is not stated on the [index][index]. |
| History kept | **HUD:** the [HUD API replies](#hud-api-and-quarterly-coverage) still serve 37 consecutive reference quarters for one ZIP Code. Whether earlier versions of a quarter remain accessible after revision is not stated at the [product page][hudfiles]. **Census Bureau:** the [two national files](#file-evidence) are both still served. Retention of prior copies of the same edition is not stated on either [2010][release10] or [2020][release20] page. |
| Suppression | **HUD:** thresholds, omissions and markers not verified at [HUD User][hudfiles]. **Census Bureau:** no cell suppression threshold or marker stated in the [2010][layout10] or [2020][layout20] layout. In 2010, county area without a ZCTA is omitted; county parts need not sum to county totals. In 2020, the ZCTA fields are unpopulated for county area without a ZCTA. These are geographic nonmatches, not suppressed counts. See the [2010][doc10] and [2020][doc20] explanations. |
| Definition breaks | **HUD:** `city` and `state` first appear in this test in 2021 Q1. Both fields are absent again in 2022 Q1 and present from 2022 Q2 through 2025 Q4. This is a schema difference in the [HUD API replies](#hud-api-and-quarterly-coverage), not evidence of a change of county vintage or the address universe. Changes to the ratio definitions were not stated in the available [documentation](#hud-user-documentation-check). **Census Bureau:** the [ZCTA guidance][zcta] says the delineation methodology was the same in 2010 and 2020. Boundaries and columns are vintage-specific. The [2010 layout][layout10] gives population, housing, total-area, and land-area percentages in each direction. The [2020 layout][layout20] gives land and water area in square meters, including `AREALAND_PART` and `AREAWATER_PART`; it does not give population, housing, or address ratios. The nonmatch rule also changed; see [2020 explanation][doc20]. |
| Size | **HUD:** the 37 one-ZIP [HUD API replies](#hud-api-and-quarterly-coverage) total 7,359 bytes; the largest has 213 bytes. The number of ZIP–county pairs nationwide and the national file sizes were not stated in the [catalogs](#hud-route-search). No national byte estimate can be made from this single-county example. **Census Bureau:** **13,395,346 bytes** for the two national text files together. The larger is [2020][data20] at **6,821,287 bytes**. See [measured lengths](file-headers.json). |
| Rate limits | **HUD:** the [200 responses](#hud-api-and-quarterly-coverage) state `X-RateLimit-Limit: 60`. `X-RateLimit-Remaining` ranged from `48` to `59`. No window duration, reset or retry time was stated in the recorded notice headers. The [API guide][hudapi] was unreadable. **Census Bureau:** no numerical rate for this client on the [file page][release20] or in the [website][webrobots] or [file-server][filerobots] robots policy. Crawl delays in those files name other clients. |
| Needs from Luke | **HUD:** nothing further. The API requires the HUD User registration, accepted terms and a token in the `HUD_API_TOKEN` environment variable. The [probe](probe_hud_api.py) sends the token only in the Authorization header. [Q-006](../../QUESTIONS.md#q-006-ruled) authorizes use and public redistribution. No browser copies are required. **Census Bureau:** nothing for the [working route][data10]. |
| Result | **Ready.** The [HUD API](#hud-api-and-quarterly-coverage) returns quarterly ZIP-to-county ratios. The [Census Bureau file route](#file-evidence) returns decennial ZCTA–county intersections. Neither test chooses how a class will allocate values. |

## HUD route search

The first `GET https://www.huduser.gov/robots.txt` at 2026-12-02T22:12:16Z returned HTTP 202, `text/html; charset=UTF-8`, with zero bytes. A second ordinary GET returned the [same result](evidence/hud-robots-reply.txt.json). This does not prove that a human must download the data, that the license forbids redistribution, or that the crosswalk has ended. No other HUD User address was requested during that first inspection. See the [follow-up](#hud-user-documentation-check) for the later requests under [Q-002](../../QUESTIONS.md#q-002-ruled).

HUD's [Data & Research page][research] directs researchers to HUD User and to [HUD Data][huddata]. The [current catalog page][catalogpage] uses the [agency catalog feed][catalog]. Its 226 dataset descriptions include “ZIP Code Population Weighted Centroids” and “SAFMR Zip Code Tab Areas.” Neither is the HUD-USPS ZIP Code Crosswalk. The [digital strategy page][strategy] links a [164-entry public data listing][oldcatalog]. Neither inventory had a crosswalk title or a HUD User crosswalk-page link. No dataset body from either inventory was fetched. Neither the [agency privacy policy][hudprivacy] nor the [open-data guidance][hudopen] establishes the crosswalk-specific terms.

## HUD User documentation check

The [public-page probe](probe_hud_pages.py) used the exact User-Agent in [Q-002](../../QUESTIONS.md#q-002-ruled). Each request was an unauthenticated GET. Each reply declared `text/html; charset=UTF-8` and a `Content-Length` of zero. An empty robots reply sets no robots rule; it did not prevent the next three requests. The three product-page replies are not licenses. They say nothing about which ZIP-to-county queries are supported, the first or last quarter, request limits, or public redistribution. These requests predated [Q-006](../../QUESTIONS.md#q-006-ruled). Luke approved the [API test](#hud-api-and-quarterly-coverage) without browser copies.

| Saved body and metadata | Address | Time (UTC) | HTTP | Bytes | SHA-256 |
|---|---|---|---:|---:|---|
| [q002-hud-robots.txt](evidence/q002-hud-robots.txt) · [request](evidence/q002-hud-robots.txt.json) | <https://www.huduser.gov/robots.txt> | 2026-12-02T23:57:45+00:00 | 202 | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| [q002-api-terms.txt](evidence/q002-api-terms.txt) · [request](evidence/q002-api-terms.txt.json) | <https://www.huduser.gov/portal/dataset/api-terms-of-service.html> | 2026-12-02T23:57:48+00:00 | 202 | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| [q002-api-guide.txt](evidence/q002-api-guide.txt) · [request](evidence/q002-api-guide.txt.json) | <https://www.huduser.gov/portal/dataset/uspszip-api.html> | 2026-12-02T23:57:52+00:00 | 202 | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| [q002-file-guide.txt](evidence/q002-file-guide.txt) · [request](evidence/q002-file-guide.txt.json) | <https://www.huduser.gov/portal/datasets/usps_crosswalk.html> | 2026-12-02T23:57:55+00:00 | 202 | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |

## HUD API and quarterly coverage

[Q-006](../../QUESTIONS.md#q-006-ruled) authorized the [one-ZIP probe](probe_hud_api.py). It sent `HUD_API_TOKEN` from the environment in the Authorization header. The [2025 Q4 request][hudsample] returned `zip-county` for `02108`. HUD gave one result: county `25025`, with `res_ratio`, `bus_ratio`, `oth_ratio` and `tot_ratio` all equal to `1`. The probe did not request any other ZIP Code. This ZIP Code is a test input, not a geographic filter for collection.

The [federal catalog search][fedsearch] on December 3, 2026 returned three titles, all for neighborhood or supervisor district crosswalks. The [search metadata and findings](requests/q006-catalog-search.json) record the request without the HTML form. The [catalog robots reply](../row_10/evidence/federal-robots.txt.json) specifies a ten-second delay. No HUD credential was sent to the catalog. The separate [HUD inventory lead][hudlist] returned HTTP 404 at 2026-12-03T00:26:38+00:00. Its [60-byte JSON body](evidence/q006-quarter-list.txt) says “The route usps/list could not be found.” See the [request metadata](evidence/q006-quarter-list.txt.json). Neither reply supplies a release list.

To verify the quarters individually, each GET used `type=2`, `query=02108` and one year and quarter. All 37 responses returned HTTP 200 and `application/json`. Each named the requested quarter and ZIP Code. Each contained exactly one ZIP–county relationship and four address ratios. No national file or other ZIP was requested. Publication dates, record counts outside the tested ZIP Code and revisions within a quarter cannot be inferred from this check.

| Release | Exact address | Retrieved (UTC) | Bytes | Saved body and metadata (including SHA-256) |
|---|---|---|---:|---|
| 2016 Q4 | [GET](https://www.huduser.gov/hudapi/public/usps?type=2&query=02108&year=2016&quarter=4) | 2026-12-03T00:28:29+00:00 | 184 | [JSON](evidence/q006-2016q4.txt) · [request](evidence/q006-2016q4.txt.json) |
| 2017 Q1 | [GET](https://www.huduser.gov/hudapi/public/usps?type=2&query=02108&year=2017&quarter=1) | 2026-12-03T00:29:44+00:00 | 184 | [JSON](evidence/q006-2017q1.txt) · [request](evidence/q006-2017q1.txt.json) |
| 2017 Q2 | [GET](https://www.huduser.gov/hudapi/public/usps?type=2&query=02108&year=2017&quarter=2) | 2026-12-03T00:29:57+00:00 | 184 | [JSON](evidence/q006-2017q2.txt) · [request](evidence/q006-2017q2.txt.json) |
| 2017 Q3 | [GET](https://www.huduser.gov/hudapi/public/usps?type=2&query=02108&year=2017&quarter=3) | 2026-12-03T00:30:02+00:00 | 184 | [JSON](evidence/q006-2017q3.txt) · [request](evidence/q006-2017q3.txt.json) |
| 2017 Q4 | [GET](https://www.huduser.gov/hudapi/public/usps?type=2&query=02108&year=2017&quarter=4) | 2026-12-03T00:30:07+00:00 | 184 | [JSON](evidence/q006-2017q4.txt) · [request](evidence/q006-2017q4.txt.json) |
| 2018 Q1 | [GET](https://www.huduser.gov/hudapi/public/usps?type=2&query=02108&year=2018&quarter=1) | 2026-12-03T00:30:11+00:00 | 184 | [JSON](evidence/q006-2018q1.txt) · [request](evidence/q006-2018q1.txt.json) |
| 2018 Q2 | [GET](https://www.huduser.gov/hudapi/public/usps?type=2&query=02108&year=2018&quarter=2) | 2026-12-03T00:30:16+00:00 | 184 | [JSON](evidence/q006-2018q2.txt) · [request](evidence/q006-2018q2.txt.json) |
| 2018 Q3 | [GET](https://www.huduser.gov/hudapi/public/usps?type=2&query=02108&year=2018&quarter=3) | 2026-12-03T00:30:20+00:00 | 184 | [JSON](evidence/q006-2018q3.txt) · [request](evidence/q006-2018q3.txt.json) |
| 2018 Q4 | [GET](https://www.huduser.gov/hudapi/public/usps?type=2&query=02108&year=2018&quarter=4) | 2026-12-03T00:30:25+00:00 | 184 | [JSON](evidence/q006-2018q4.txt) · [request](evidence/q006-2018q4.txt.json) |
| 2019 Q1 | [GET](https://www.huduser.gov/hudapi/public/usps?type=2&query=02108&year=2019&quarter=1) | 2026-12-03T00:30:30+00:00 | 184 | [JSON](evidence/q006-2019q1.txt) · [request](evidence/q006-2019q1.txt.json) |
| 2019 Q2 | [GET](https://www.huduser.gov/hudapi/public/usps?type=2&query=02108&year=2019&quarter=2) | 2026-12-03T00:30:34+00:00 | 184 | [JSON](evidence/q006-2019q2.txt) · [request](evidence/q006-2019q2.txt.json) |
| 2019 Q3 | [GET](https://www.huduser.gov/hudapi/public/usps?type=2&query=02108&year=2019&quarter=3) | 2026-12-03T00:30:39+00:00 | 184 | [JSON](evidence/q006-2019q3.txt) · [request](evidence/q006-2019q3.txt.json) |
| 2019 Q4 | [GET](https://www.huduser.gov/hudapi/public/usps?type=2&query=02108&year=2019&quarter=4) | 2026-12-03T00:30:43+00:00 | 184 | [JSON](evidence/q006-2019q4.txt) · [request](evidence/q006-2019q4.txt.json) |
| 2020 Q1 | [GET](https://www.huduser.gov/hudapi/public/usps?type=2&query=02108&year=2020&quarter=1) | 2026-12-03T00:30:53+00:00 | 184 | [JSON](evidence/q006-2020q1.txt) · [request](evidence/q006-2020q1.txt.json) |
| 2020 Q2 | [GET](https://www.huduser.gov/hudapi/public/usps?type=2&query=02108&year=2020&quarter=2) | 2026-12-03T00:30:57+00:00 | 184 | [JSON](evidence/q006-2020q2.txt) · [request](evidence/q006-2020q2.txt.json) |
| 2020 Q3 | [GET](https://www.huduser.gov/hudapi/public/usps?type=2&query=02108&year=2020&quarter=3) | 2026-12-03T00:31:02+00:00 | 184 | [JSON](evidence/q006-2020q3.txt) · [request](evidence/q006-2020q3.txt.json) |
| 2020 Q4 | [GET](https://www.huduser.gov/hudapi/public/usps?type=2&query=02108&year=2020&quarter=4) | 2026-12-03T00:31:06+00:00 | 184 | [JSON](evidence/q006-2020q4.txt) · [request](evidence/q006-2020q4.txt.json) |
| 2021 Q1 | [GET](https://www.huduser.gov/hudapi/public/usps?type=2&query=02108&year=2021&quarter=1) | 2026-12-03T00:31:11+00:00 | 213 | [JSON](evidence/q006-2021q1.txt) · [request](evidence/q006-2021q1.txt.json) |
| 2021 Q2 | [GET](https://www.huduser.gov/hudapi/public/usps?type=2&query=02108&year=2021&quarter=2) | 2026-12-03T00:31:15+00:00 | 213 | [JSON](evidence/q006-2021q2.txt) · [request](evidence/q006-2021q2.txt.json) |
| 2021 Q3 | [GET](https://www.huduser.gov/hudapi/public/usps?type=2&query=02108&year=2021&quarter=3) | 2026-12-03T00:31:20+00:00 | 213 | [JSON](evidence/q006-2021q3.txt) · [request](evidence/q006-2021q3.txt.json) |
| 2021 Q4 | [GET](https://www.huduser.gov/hudapi/public/usps?type=2&query=02108&year=2021&quarter=4) | 2026-12-03T00:31:24+00:00 | 213 | [JSON](evidence/q006-2021q4.txt) · [request](evidence/q006-2021q4.txt.json) |
| 2022 Q1 | [GET](https://www.huduser.gov/hudapi/public/usps?type=2&query=02108&year=2022&quarter=1) | 2026-12-03T00:31:29+00:00 | 184 | [JSON](evidence/q006-2022q1.txt) · [request](evidence/q006-2022q1.txt.json) |
| 2022 Q2 | [GET](https://www.huduser.gov/hudapi/public/usps?type=2&query=02108&year=2022&quarter=2) | 2026-12-03T00:31:33+00:00 | 213 | [JSON](evidence/q006-2022q2.txt) · [request](evidence/q006-2022q2.txt.json) |
| 2022 Q3 | [GET](https://www.huduser.gov/hudapi/public/usps?type=2&query=02108&year=2022&quarter=3) | 2026-12-03T00:31:38+00:00 | 213 | [JSON](evidence/q006-2022q3.txt) · [request](evidence/q006-2022q3.txt.json) |
| 2022 Q4 | [GET](https://www.huduser.gov/hudapi/public/usps?type=2&query=02108&year=2022&quarter=4) | 2026-12-03T00:31:42+00:00 | 213 | [JSON](evidence/q006-2022q4.txt) · [request](evidence/q006-2022q4.txt.json) |
| 2023 Q1 | [GET](https://www.huduser.gov/hudapi/public/usps?type=2&query=02108&year=2023&quarter=1) | 2026-12-03T00:31:54+00:00 | 213 | [JSON](evidence/q006-2023q1.txt) · [request](evidence/q006-2023q1.txt.json) |
| 2023 Q2 | [GET](https://www.huduser.gov/hudapi/public/usps?type=2&query=02108&year=2023&quarter=2) | 2026-12-03T00:31:58+00:00 | 213 | [JSON](evidence/q006-2023q2.txt) · [request](evidence/q006-2023q2.txt.json) |
| 2023 Q3 | [GET](https://www.huduser.gov/hudapi/public/usps?type=2&query=02108&year=2023&quarter=3) | 2026-12-03T00:32:03+00:00 | 213 | [JSON](evidence/q006-2023q3.txt) · [request](evidence/q006-2023q3.txt.json) |
| 2023 Q4 | [GET](https://www.huduser.gov/hudapi/public/usps?type=2&query=02108&year=2023&quarter=4) | 2026-12-03T00:32:08+00:00 | 213 | [JSON](evidence/q006-2023q4.txt) · [request](evidence/q006-2023q4.txt.json) |
| 2024 Q1 | [GET](https://www.huduser.gov/hudapi/public/usps?type=2&query=02108&year=2024&quarter=1) | 2026-12-03T00:32:12+00:00 | 213 | [JSON](evidence/q006-2024q1.txt) · [request](evidence/q006-2024q1.txt.json) |
| 2024 Q2 | [GET](https://www.huduser.gov/hudapi/public/usps?type=2&query=02108&year=2024&quarter=2) | 2026-12-03T00:32:17+00:00 | 213 | [JSON](evidence/q006-2024q2.txt) · [request](evidence/q006-2024q2.txt.json) |
| 2024 Q3 | [GET](https://www.huduser.gov/hudapi/public/usps?type=2&query=02108&year=2024&quarter=3) | 2026-12-03T00:32:22+00:00 | 213 | [JSON](evidence/q006-2024q3.txt) · [request](evidence/q006-2024q3.txt.json) |
| 2024 Q4 | [GET](https://www.huduser.gov/hudapi/public/usps?type=2&query=02108&year=2024&quarter=4) | 2026-12-03T00:32:26+00:00 | 213 | [JSON](evidence/q006-2024q4.txt) · [request](evidence/q006-2024q4.txt.json) |
| 2025 Q1 | [GET](https://www.huduser.gov/hudapi/public/usps?type=2&query=02108&year=2025&quarter=1) | 2026-12-03T00:32:31+00:00 | 213 | [JSON](evidence/q006-2025q1.txt) · [request](evidence/q006-2025q1.txt.json) |
| 2025 Q2 | [GET](https://www.huduser.gov/hudapi/public/usps?type=2&query=02108&year=2025&quarter=2) | 2026-12-03T00:32:35+00:00 | 213 | [JSON](evidence/q006-2025q2.txt) · [request](evidence/q006-2025q2.txt.json) |
| 2025 Q3 | [GET](https://www.huduser.gov/hudapi/public/usps?type=2&query=02108&year=2025&quarter=3) | 2026-12-03T00:32:40+00:00 | 213 | [JSON](evidence/q006-2025q3.txt) · [request](evidence/q006-2025q3.txt.json) |
| 2025 Q4 | [GET](https://www.huduser.gov/hudapi/public/usps?type=2&query=02108&year=2025&quarter=4) | 2026-12-03T00:25:39+00:00 | 213 | [JSON](evidence/q006-zip-county.txt) · [request](evidence/q006-zip-county.txt.json) |

**Technical handoff.** Use the [dated HUD API queries][hudsample], not the failed [inventory lead][hudlist]. The documentation gaps do not block that route under [Q-006](../../QUESTIONS.md#q-006-ruled). National enumeration and size still need verification if this source enters collection. No bulk request belongs in the access test.

## File evidence

The [2010 release][release10] and [2020 release][release20] link one national ZCTA-to-county file apiece. These are not the ZCTA-to-ZCTA comparability files. [Header replies](file-headers.json) from December 2, 2026:

| Request | Time (UTC) | HTTP | Published bytes | Body |
|---|---|---:|---:|---|
| HEAD [zcta_county_rel_10.txt][data10] | 22:13:38 | 200 | 6,574,059 | None |
| HEAD [tab20_zcta520_county20_natl.txt][data20] | 22:13:40 | 200 | 6,821,287 | None |
| GET [zcta_county_rel_10.txt][data10] | 22:14:30 | 200 | 6,574,059 | [Comma-separated text](evidence/zcta_county_rel_10.txt); [request metadata](evidence/zcta_county_rel_10.txt.json) |

The GET at `2026-12-02T22:14:30+00:00` has SHA-256 `ea4798cfffbed5eaba990842ca0b1984e97d16ed7d3e0b4ef3e2d9216d5b8980`. All 44,410 records have 24 columns. The first field of the first record is `00601`, not `601`. In every row the state and county codes concatenate to `GEOID`. There are 44,410 distinct ZCTA–county pairs. These are checks on the [original file][data10], not construction rules.

The Census Bureau's worked example differs from the data in one place. In the [2010 explanation][doc10], page 1 says that ZCTA `85609` has 271 housing units. The table on that page and the [data file][data10] give `217` for both `HUPT` and `ZHU`. No value was corrected. The [2020 explanation][doc20] instead illustrates the areas of intersecting polygons. The two explanatory PDFs are preserved as [2010 documentation](evidence/explanation_zcta_county_rel_10.pdf) and [2020 documentation](evidence/explanation_tab20_zcta520_county20_natl.pdf).

## Policy and robots evidence

Each saved body has a JSON file beside it with the address, UTC time, HTTP status, length and SHA-256. The two unsuccessful robots replies are preserved as received. Neither contains product-specific terms. The HUD catalog HTML is documentation, not an agreement. No terms were accepted by the probe.

| Saved body | Address | Time (UTC) | SHA-256 |
|---|---|---|---|
| [census-robots.txt](evidence/census-robots.txt) | <https://www.census.gov/robots.txt> | 2026-12-02T22:12:16+00:00 | `3e644e79e72fc4eb5fd91d3d35f26fee38a05c13ffb9f36918606c1ca08f3871` |
| [citation.html](evidence/citation.html) | <https://www.census.gov/about/policies/citation.html> | 2026-12-02T22:12:38+00:00 | `799b93deac114ef8cf7388545b0b17cd9f210004ff3674cde173df33c710361c` |
| [files-robots.txt](evidence/files-robots.txt) | <https://www2.census.gov/robots.txt> | 2026-12-02T22:12:16+00:00 | `556079bfdc70dd9a582e93f15d6ce906c00338960ece05ef6126e29ada018627` |
| [hud-catalog.html](evidence/hud-catalog.html) | <https://data.hud.gov/datasets.html> | 2026-12-02T22:16:45+00:00 | `39e8bb345b1f776743a1f408143e3f58d5fdf84cd77fcdae8dbcc0121727d2e9` |
| [hud-data-robots.txt](evidence/hud-data-robots.txt) | <https://data.hud.gov/robots.txt> | 2026-12-02T22:16:22+00:00 | `e10aa5cfb3a2675cfb50f056b3c0b1b08e96f4ed5da21c4a7744773374e35fbe` |
| [hud-open-data.html](evidence/hud-open-data.html) | <https://data.hud.gov/open_data.html> | 2026-12-02T22:16:35+00:00 | `51e8e774b42a574f58c848558316240d5ea9bc02d7e0c0ff5f12081b48a27ca4` |
| [hud-policy-robots.txt](evidence/hud-policy-robots.txt) | <https://www.hud.gov/robots.txt> | 2026-12-02T22:14:46+00:00 | `773fb8d35bb9a39d35335ee6db8dc5c912d2aacbfb823152d9c61cd647dd902d` |
| [hud-privacy.html](evidence/hud-privacy.html) | <https://www.hud.gov/aboutus/privacy-policy> | 2026-12-02T22:15:05+00:00 | `8af412794ba219539bed1f29fe1c1d833828c7b6fff8979f59abc206cb59e50e` |
| [hud-robots-reply.txt](evidence/hud-robots-reply.txt) | <https://www.huduser.gov/robots.txt> | 2026-12-02T22:14:45+00:00 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| [hud-web-management.html](evidence/hud-web-management.html) | <https://www.hud.gov/contactus/webmanagement> | 2026-12-02T22:16:22+00:00 | `91071b72cb553feeffd86f85bdf2b346f07435ed31acb7894e4e4835b581759b` |
| [open-data.html](evidence/open-data.html) | <https://www.census.gov/topics/research/research-transparency-public-access/open-data.html> | 2026-12-02T22:12:35+00:00 | `6874410fc776c7291eb01a1ee7a2847930c9703d1200978c8ab67fe487d5aaf9` |
| [open-gov.html](evidence/open-gov.html) | <https://www.census.gov/about/policies/open-gov.html> | 2026-12-02T22:12:37+00:00 | `d8684ec0f949327dd39e0484ab9c006a875df6002a886a44fb8b8c1e96d4a2f7` |
| [policies.html](evidence/policies.html) | <https://www.census.gov/about/policies.html> | 2026-12-02T22:12:31+00:00 | `adc7bdb0071b359cebe92198be11b076a8639fc1e63b113fbd1648b0515d1120` |
| [privacy-policy.html](evidence/privacy-policy.html) | <https://www.census.gov/about/policies/privacy/privacy-policy.html> | 2026-12-02T22:12:32+00:00 | `42e091dde609050a87f28b8e4f21927384b0873d776a82c27cc670e062c2dd81` |
| [privacy.html](evidence/privacy.html) | <https://www.census.gov/about/policies/privacy.html> | 2026-12-02T22:12:34+00:00 | `7a6bc97875d185d57e3fff4c93a4a22499854d7fb960b7b496569cc1946e6e5c` |

[hudrobots]: https://www.huduser.gov/robots.txt
[mainrobots]: https://www.hud.gov/robots.txt
[catalogrobots]: https://data.hud.gov/robots.txt
[hudprivacy]: https://www.hud.gov/aboutus/privacy-policy
[hudopen]: https://data.hud.gov/open_data.html
[hudweb]: https://www.hud.gov/contactus/webmanagement
[catalogpage]: https://data.hud.gov/datasets.html
[open]: https://www.census.gov/about/policies/open-gov.html
[openfiles]: https://www.census.gov/topics/research/research-transparency-public-access/open-data.html
[cite]: https://www.census.gov/about/policies/citation.html
[webrobots]: https://www.census.gov/robots.txt
[filerobots]: https://www2.census.gov/robots.txt
[doc10]: https://www2.census.gov/geo/pdfs/maps-data/data/rel/explanation_zcta_county_rel_10.pdf
[doc20]: https://www2.census.gov/geo/pdfs/maps-data/data/rel2020/zcta520/explanation_tab20_zcta520_county20_natl.pdf
[data10]: https://www2.census.gov/geo/docs/maps-data/data/rel/zcta_county_rel_10.txt
[data20]: https://www2.census.gov/geo/docs/maps-data/data/rel2020/zcta520/tab20_zcta520_county20_natl.txt
[dir10]: https://www2.census.gov/geo/docs/maps-data/data/rel/
[dir20]: https://www2.census.gov/geo/docs/maps-data/data/rel2020/zcta520/
[index]: https://www.census.gov/geographies/reference-files/time-series/geo/relationship-files.html
[release00]: https://www.census.gov/geographies/reference-files/time-series/geo/relationship-files.2000.html
[release10]: https://www.census.gov/geographies/reference-files/time-series/geo/relationship-files.2010.html
[release20]: https://www.census.gov/geographies/reference-files/time-series/geo/relationship-files.2020.html
[release22]: https://www.census.gov/geographies/reference-files/time-series/geo/relationship-files.2022.html
[release23]: https://www.census.gov/geographies/reference-files/time-series/geo/relationship-files.2023.html
[release24]: https://www.census.gov/geographies/reference-files/time-series/geo/relationship-files.2024.html
[layout10]: https://www.census.gov/programs-surveys/geography/technical-documentation/records-layout/2010-zcta-record-layout.html
[layout20]: https://www.census.gov/programs-surveys/geography/technical-documentation/records-layout/2020-zcta-record-layout.html
[zcta]: https://www.census.gov/programs-surveys/geography/guidance/geo-areas/zctas.html
[research]: https://www.hud.gov/researchers
[hudfiles]: https://www.huduser.gov/portal/datasets/usps_crosswalk.html
[hudapi]: https://www.huduser.gov/portal/dataset/uspszip-api.html
[huddata]: https://data.hud.gov/
[catalog]: https://data.hud.gov/data.json
[strategy]: https://www.hud.gov/digitalstrategy
[oldcatalog]: https://www.hud.gov/sites/dfiles/Main/documents/HUDPUBLICDATASET.JSON

[hudterms]: https://www.huduser.gov/portal/dataset/api-terms-of-service.html
[hudendpoint]: https://www.huduser.gov/hudapi/public/usps

[hudsample]: https://www.huduser.gov/hudapi/public/usps?type=2&query=02108&year=2025&quarter=4
[hudlist]: https://www.huduser.gov/hudapi/public/usps/list
[fedsearch]: https://catalog.data.gov/?q=%22ZIP+Code+Crosswalk%22
