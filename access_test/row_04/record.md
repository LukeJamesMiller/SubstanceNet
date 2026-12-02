# HUD-USPS ZIP Code Crosswalk and Census ZCTA relationship files

**Needs Luke for the HUD product. The Census Bureau product is Ready.** A postal ZIP Code and a Census Bureau ZIP Code Tabulation Area (ZCTA) are not interchangeable. The [2010 Census Bureau file][data10] contains 33,120 ZCTAs, of which 9,036 intersect more than one county. It contains no quarterly USPS residential, business, other, or total address ratios. The Census Bureau also cautions: “Not all valid ZIP Codes are represented by a 2020 ZCTA.” [ZCTA delineation guidance][zcta]. No allocation rule has been chosen.

| Field | Finding |
|---|---|
| Row | [4 in the candidate list](../../protocols/candidate_sources.md#geography). |
| Source | [HUD-USPS ZIP Code Crosswalk and Census ZCTA relationship files](../../protocols/candidate_sources.md#geography). Two products in one row. |
| Official pages | **HUD:** [research portal][research], [crosswalk files][hudfiles] and [API documentation][hudapi] (leads; HUD User policy unavailable). See [HUD route search](#hud-route-search) for the independent agency catalogs checked. **Census Bureau:** [relationship file index][index], [2010 files][release10], [2020 files][release20], [2010 layout][layout10], [2020 layout][layout20], and [ZCTA delineation guidance][zcta]. See also the [policy and robots evidence](#policy-and-robots-evidence) and [file evidence](#file-evidence). |
| Routes | **HUD:** The [candidate list](../../protocols/candidate_sources.md#geography) identifies the [API][hudapi]. The [crosswalk file selection page][hudfiles] is a second route to verify (web form for bulk files). Neither route was exercised. Neither [HUD catalog][catalog] nor the [older public data listing][oldcatalog] identified a passing alternative. **Census Bureau:** direct national text file, [2010][data10] and [2020][data20]. Neither [release page][release20] nor the [2010 page][release10] identifies an API or sign-in for these files. |
| Barrier | **HUD:** sign-in and token for the API according to [row 4](../../protocols/candidate_sources.md#geography); requirements for the file form not independently confirmed. The immediate barrier to verifying either route is the empty [HTTP 202 robots reply](evidence/hud-robots-reply.txt.json). **Census Bureau:** none on the [bulk route][data10]. |
| Terms files | [Policy and robots evidence](#policy-and-robots-evidence) lists saved bodies, addresses, times and SHA-256 hashes. HUD User did not provide a readable robots file. Its crosswalk terms and license could not be verified. The [agency open-data policy][hudopen] does not identify product-specific terms. No separate Census Bureau file license appeared on the [2010][release10] or [2020][release20] download page. |
| Terms result | **HUD: unresolved, not a pass.** An inaccessible license is not a page silent on reuse. No HUD data were requested. See [Q-002](../../QUESTIONS.md#q-002-open). **Census Bureau: pass, attribution.** “The U.S. Census Bureau publishes its data as open data, meaning it is freely available for use and re-use by the public.” [Open Government][open]. “Data users who create their own estimates using data from disseminated tables and other data should cite the Census Bureau as the source of the original data only.” [Public-Use Statement][cite]. |
| Automated access | **HUD User:** not stated in the [empty reply][hudrobots]. No data or login path was requested. The [HUD agency robots file][mainrobots] includes `User-agent: *`, `Disallow: /search/`, and `Disallow: /user/login`. It applies only to `www.hud.gov`. The [separate catalog robots address][catalogrobots] returned 404. That host sets no robots rule under [Q-001](../../QUESTIONS.md#q-001-ruled); it is not the HUD User host. **Census Bureau:** [open data guidance][openfiles] is silent on automation for these files. The [website policy][webrobots] says `User-agent: *` and `Disallow: /search-results.html`. The [file host][filerobots] names other clients. Neither bars these paths. |
| Attribution wording | **HUD:** not stated in the [reachable catalog guidance][hudopen]; the product notice is unverified. **Census Bureau:** “Use the suggested citation if one is provided with the publication, data, code, or tool.” [Citing Census Bureau Data][cite]. No file-specific citation template is stated on the [2010][release10] or [2020][release20] product page. |
| Test fetch | **HUD:** no data fetch. The [robots reply](evidence/hud-robots-reply.txt.json) was empty. No terms were accepted. **Census Bureau:** one GET for [the smaller national file][data10] returned HTTP 200. Both [sizing requests](file-headers.json) returned HTTP 200. See the [exact requests and saved file](#file-evidence). The 2020 data body was not downloaded. |
| Native geography | **HUD:** postal ZIP Code to county according to the [candidate list](../../protocols/candidate_sources.md#geography). Identifier format and county vintages not verified on [HUD User][hudapi]. **Census Bureau:** [2010 ZCTA and 2010 county or equivalent][layout10], then [2020 ZCTA and 2020 county or equivalent][layout20]. The [2010 file][data10] has `ZCTA5`, `STATE` (two digits), `COUNTY` (three), and `GEOID` (five). The 2020 identifiers are `GEOID_ZCTA5_20` and `GEOID_COUNTY_20`. ZCTAs are polygons built from census blocks, not postal delivery routes. [ZCTA guidance][zcta]. |
| Area covered | **HUD:** states and territories not verified; [HUD catalogs](#hud-route-search) do not identify this release. **Census Bureau:** the [2010 file][data10] contains all 50 states, the District of Columbia, and Puerto Rico. No other territory appears. It has 3,221 distinct county identifiers. The [2020 explanation][doc20] describes national coverage including all counties and county equivalents; it does not enumerate territories. No per-territory count is claimed for the unrequested 2020 body. |
| Native time step | **HUD:** quarterly according to the [candidate list](../../protocols/candidate_sources.md#geography), not confirmed against HUD's release selector. **Census Bureau:** a decennial geographic relationship, not a quarterly weight. Each [release][index] describes intersections within that vintage. |
| First and last period | **HUD:** first and latest quarter not stated in the [agency catalog evidence](#hud-route-search). **Census Bureau:** first and last national ZCTA-to-county files found on the index: [2010][release10], [2020][release20]. The [2000 tab][release00] lists other relationships. The presence of ZCTA statistics in Census 2000 is not evidence of this particular county file. |
| Collection period held | **HUD:** which of the 36 quarters from 2017 Q1 through 2025 Q4 and which preceding release are still served is unverified on [HUD User][hudfiles]. **Census Bureau:** [2020][release20] in the collection interval, [2010][release10] preceding it. The server dates the 2010 file March 11, 2013, and the 2020 file December 9, 2021. See [2010 directory][dir10] and [2020 directory][dir20]. The [2022 Connecticut ZCTA file][release22] concerns **county subdivisions**, not a new national ZCTA-to-county release. The [2023][release23] and [2024][release24] tabs do not list a new national county file. |
| Release schedule | **HUD:** publication lag not verified at the [file selector][hudfiles]. **Census Bureau:** one file for each of the two decennial definitions on the [index][index]. Fixed lag between census day and release: not stated. The [server dates][dir20] are modification dates, not a publication schedule. |
| Revisions | **HUD:** revision policy and provisional/final status not verified at the [product page][hudfiles]. **Census Bureau:** the [2010][layout10] and [2020][layout20] layouts contain no provisional/final field. A policy for replacing or correcting files within a vintage is not stated on the [index][index]. |
| History kept | **HUD:** retention of quarterly archives not established by [the catalog][catalog]. **Census Bureau:** the [two national files](#file-evidence) are both still served. Retention of prior copies of the same edition is not stated on either [2010][release10] or [2020][release20] page. |
| Suppression | **HUD:** thresholds, omissions and markers not verified at [HUD User][hudfiles]. **Census Bureau:** no cell suppression threshold or marker stated in the [2010][layout10] or [2020][layout20] layout. In 2010, county area without a ZCTA is omitted; county parts need not sum to county totals. In 2020, the ZCTA fields are unpopulated for county area without a ZCTA. These are geographic nonmatches, not suppressed counts. See the [2010][doc10] and [2020][doc20] explanations. |
| Definition breaks | **HUD:** changes of census base, address universe, and boundary treatment not verified at [HUD User][hudfiles]. **Census Bureau:** the [ZCTA guidance][zcta] says the delineation methodology was the same in 2010 and 2020. Boundaries and columns are vintage-specific. The [2010 layout][layout10] gives population, housing, total-area, and land-area percentages in each direction. The [2020 layout][layout20] gives land and water area in square meters, including `AREALAND_PART` and `AREAWATER_PART`; it does not give population, housing, or address ratios. The nonmatch rule also changed; see [2020 explanation][doc20]. |
| Size | **HUD:** quarterly total and largest ZIP-to-county file not stated in the [catalogs](#hud-route-search); no estimate from an unrelated ZIP product. **Census Bureau:** **13,395,346 bytes** for the two national text files together. The larger is [2020][data20] at **6,821,287 bytes**. See [measured lengths](file-headers.json). |
| Rate limits | **HUD:** crosswalk request limits not verified at the [API documentation][hudapi]. **Census Bureau:** no numerical rate for this client on the [file page][release20] or in the [website][webrobots] or [file-server][filerobots] robots policy. Crawl delays in those files name other clients. |
| Needs from Luke | **HUD:** [Q-002](../../QUESTIONS.md#q-002-open) requests help verifying the public crosswalk policy and route, not a data download. If the only passing route requires an API account, Luke would register or use his own account and supply `HUD_USER_API_TOKEN` through the environment. No token or account password is requested now. **Census Bureau:** nothing for the [working route][data10]. |
| Result | **Needs Luke.** The [Census Bureau product is Ready](#file-evidence). No passing route to the **HUD product** has been established. The Census Bureau release is not an alternate route to the quarterly address ratios. See [Q-002](../../QUESTIONS.md#q-002-open). |

## HUD route search

The first `GET https://www.huduser.gov/robots.txt` at 2026-12-02T22:12:16Z returned HTTP 202, `text/html; charset=UTF-8`, with zero bytes. A second ordinary GET returned the [same result](evidence/hud-robots-reply.txt.json). This does not prove that a human must download the data, that the license forbids redistribution, or that the crosswalk has ended. No other HUD User address was requested.

HUD's [Data & Research page][research] directs researchers to HUD User and to [HUD Data][huddata]. The [current catalog page][catalogpage] uses the [agency catalog feed][catalog]. Its 226 dataset descriptions include “ZIP Code Population Weighted Centroids” and “SAFMR Zip Code Tab Areas.” Neither is the HUD-USPS ZIP Code Crosswalk. The [digital strategy page][strategy] links a [164-entry public data listing][oldcatalog]. Neither inventory had a crosswalk title or a HUD User crosswalk-page link. No dataset body from either inventory was fetched. Neither the [agency privacy policy][hudprivacy] nor the [open-data guidance][hudopen] establishes the crosswalk-specific terms.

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

Each saved body has a JSON file beside it with the address, UTC time, HTTP status, length and SHA-256. The two unsuccessful robots replies are preserved as received. Neither is a usable HUD User policy. The HUD catalog HTML is documentation, not an agreement. No terms were accepted.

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
