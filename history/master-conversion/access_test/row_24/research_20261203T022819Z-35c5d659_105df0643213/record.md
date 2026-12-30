# Row 24 — CDC AtlasPlus

| Field | Finding |
|---|---|
| Row | 24. [Candidate list](../../../protocols/candidate_sources.md). |
| Source | CDC AtlasPlus. See the [application][gis-atlas]. |
| Official pages | [Program page][atlas-home], [legacy lead][atlas-legacy], [application][gis-atlas], [technical notes][gis-footnotes], [glossary][gis-glossary] and [table builder][gis-tables]. |
| Routes | The [table builder][gis-tables] and [map][gis-maps] offer custom selections. The indexed [program description][search-historic] describes Excel exports and a historical CSV with accompanying PDF for records removed from the display. The CSV address was not verified. The [portal catalog][portal-atlas] returned zero matching entries. The technical notes endpoint is documentation, not a verified public numerical API. |
| Barrier | No sign-in, fee or consent gate observed at the [table builder][gis-tables]. Requirements at export remain unverified. Publication conditions await Luke. |
| Terms files | See the request inventory below for the [GIS robots reply][gis-robots] and [technical notes][gis-footnotes]. See the reused policy evidence below for the direct HTTP 403, CDC Search policy extract, and host-specific robots evidence. No separate product license was verified. |
| Terms result | Other conditions. The CDC [agency materials policy][policy] says “You may not change the substantive content of the materials” and “You must state that the material is otherwise available on the agency website for no charge.” These clauses concern reuse of CDC public-domain content. The [technical notes][gis-footnotes] describe already-applied jurisdictional release restrictions, not an agreement signed by SubstanceNet. Do not infer a license from another CDC table. |
| Automated access | The [GIS robots reply][gis-robots] returned 404 (no rule under Q-002). The [application][gis-atlas] displayed no automation restriction. No automation right inferred for prohibited paths on other hosts. |
| Attribution wording | The [CDC program page as indexed][search-historic] gives “Centers for Disease Control and Prevention. NCHHSTP AtlasPlus. https://www.cdc.gov/nchhstp/about/atlasplus.html. Accessed [insert date].” Retain the agency credit and non-endorsement disclaimer under the [materials policy][policy]. |
| Test fetch | Ready. The two 2023 AtlasPlus table queries and CSV exports verified released values for county HIV diagnoses and state acute hepatitis C. Historical vintages and complete geography remain unverified. [Q-015](../../../QUESTIONS.md#q-015-ruled). [Test evidence](../research_20261203T193537Z-9fe6a610_d9c7c4b0b732/follow-up.md). |
| Native geography | County of residence at HIV diagnosis; state for reported acute hepatitis C. The [technical notes][gis-footnotes] distinguish reporting geography and indicator. Identifier fields and county vintage in exports are not verified. |
| Area covered | [Technical notes][gis-footnotes]: HIV includes states, Puerto Rico and territorial totals with jurisdictional restrictions; county-by-county coverage unverified. Viral hepatitis surveillance covers 50 states and DC; a reporting exception is not zero. No territorial hepatitis coverage verified. |
| Native time step | [Technical notes][gis-footnotes]: annual HIV diagnoses (preliminary updates within the current year); annual hepatitis C reports. Weekly input surveillance is not a weekly AtlasPlus outcome. |
| First and last period | The [technical notes][gis-footnotes] list county HIV diagnoses for 2008–2026, not all breakdowns in every year. Hepatitis notes document 2023; earliest and latest state observations not established. |
| Collection period held | The [county HIV inventory][gis-footnotes] spans all nine study years, not a test of every county. A 2023 hepatitis release is described; coverage of the other years and the latest pre-2017 publication for either series remain unverified. |
| Release schedule | The [technical notes][gis-footnotes] say preliminary 2026 HIV data are updated quarterly. Other release lags and hepatitis export dates not stated. |
| Revisions | [Technical notes][gis-footnotes]: HIV data through 2024 provisional; 2025 and 2026 preliminary, based on reports through June 2026. The hepatitis revision policy and status labels are not stated. |
| History kept | CDC describes a [historical extract][search-historic] for data available before January 20, 2025 that are no longer accessible. Its contents and completeness as a vintage archive are unverified. |
| Suppression | [HIV technical notes §1.8.4][gis-footnotes]: for populations below 500,000, a denominator below 100 and/or 1–4 total cases; the next denominator rule reads “For populations =500,000: when the population denominator <100” (do not silently change the published comparison); additional, jurisdictional prohibitions, complementary suppression and Puerto Rico race/ethnicity rate restrictions. Keep the exact source rules; do not infer withheld counts. Preliminary county diagnosis rates are unavailable. Hepatitis distinguishes “No reported cases” from “Data not available”; not reportable and unavailable are not zeros. Exact export tokens unverified. |
| Definition breaks | [Technical notes][gis-footnotes]: Connecticut county HIV diagnosis rates unavailable before 2020 because of the shift to planning regions. Hepatitis rate denominators changed from bridged-race estimates through 2020 to single-race estimates from 2021. |
| Size | Data file sizes and total not stated in the [interface][gis-tables] or [indexed historical-file notice][search-historic]. Documentation body sizes below are not data sizes. |
| Rate limits | No numerical query limit verified at the [table builder][gis-tables]. |
| Needs from Luke | None for the tested route. [Q-015](../../../QUESTIONS.md#q-015-ruled). [Test evidence](../research_20261203T193537Z-9fe6a610_d9c7c4b0b732/follow-up.md). |
| Result | Ready. The two 2023 AtlasPlus table queries and CSV exports verified released values for county HIV diagnoses and state acute hepatitis C. Historical vintages and complete geography remain unverified. [Q-015](../../../QUESTIONS.md#q-015-ruled). [Test evidence](../research_20261203T193537Z-9fe6a610_d9c7c4b0b732/follow-up.md). |

## Request inventory

Only documentation, interface resources, search results and error responses were requested. Both www.cdc.gov page leads returned 403. The historic file search timed out. The worker reached the call limit before writing the assessment. No numerical request was made in the offline review.

| Official address | UTC | HTTP status or error | Saved body | Bytes | SHA-256 |
|---|---|---|---|---|---|
| <https://www.cdc.gov/nchhstp/about/atlasplus.html> | 2026-12-03T02:54:59+00:00 | 403 | [atlas-home.body](evidence/atlas-home.body) | 405 | 175354777c9f3304f78e32862b1393f817bc3230be1f1c2806b72014138970dc |
| <https://www.cdc.gov/nchhstp/atlas/index.htm> | 2026-12-03T02:55:00+00:00 | 403 | [atlas-legacy.body](evidence/atlas-legacy.body) | 400 | c310c9060868b494b57038f443120b171b9784109cad9216919370c6e2c936f3 |
| <https://gis.cdc.gov/grasp/nchhstpatlas/Scripts/0.bundle.js> | 2026-12-03T02:56:45+00:00 | 200 | [gis-application.body](evidence/gis-application.body) | 3511 | eea49e4aaed20bd675885744764e667926079c01ecfa69c68b12559f75c67864 |
| <https://gis.cdc.gov/grasp/nchhstpatlas/main.html> | 2026-12-03T02:55:05+00:00 | 200 | [gis-atlas.body](evidence/gis-atlas.body) | 14599 | cc421ce52f7850a98e77aed61756416a5e83d00fe7956375839d83b22ba4ce9b |
| <https://gis.cdc.gov/grasp/nchhstpatlas/charts.html> | 2026-12-03T02:55:47+00:00 | 200 | [gis-charts.body](evidence/gis-charts.body) | 69893 | 2611dd50f9ea7cb2cfbef65054c2350178f6505bc6397b688b99484f5dbda38d |
| <https://gis.cdc.gov/api/AtlasPlus/getFootnotes> | 2026-12-03T02:55:43+00:00 | 200 | [gis-footnotes.body](evidence/gis-footnotes.body) | 99518 | 59862e1e53283959f47887b9082ebd575b5a929e82734f334e0b0c34f16a748b |
| <https://gis.cdc.gov/grasp/nchhstpatlas/Content/docs/AtlasPlusGlossary.pdf> | 2026-12-03T02:55:31+00:00 | 200 | [gis-glossary.body](evidence/gis-glossary.body) | 300807 | f0d07191c6e5c0cdf0b504783d9d29bfd7a7387333fcd9d505ac6848b85264a3 |
| <https://gis.cdc.gov/grasp/nchhstpatlas/Scripts/main.bundle.js> | 2026-12-03T02:55:44+00:00 | 200 | [gis-main-script.body](evidence/gis-main-script.body) | 89351 | c2471b4dbcccaed0117ff1f4e5d96ee5f43df039d8221396680a2aabde6b2be2 |
| <https://gis.cdc.gov/grasp/nchhstpatlas/maps.html> | 2026-12-03T02:55:45+00:00 | 200 | [gis-maps.body](evidence/gis-maps.body) | 50335 | 2b35c66effa5fd48ce2fca3a2e2e5c8ee2179c453f45d029a000de447a443337 |
| <https://gis.cdc.gov/grasp/nchhstpatlas/Scripts/eventHandlers/overviewEventHandler.js> | 2026-12-03T02:55:20+00:00 | 200 | [gis-overview.body](evidence/gis-overview.body) | 39766 | afc5ef2341f487aa7c6412870d8f785ee70986adb561121deb1d5bf3f1ab1331 |
| <https://gis.cdc.gov/robots.txt> | 2026-12-03T02:55:01+00:00 | 404 | [gis-robots.body](evidence/gis-robots.body) | 103 | 90b2d35cd5e08370ed20db81197dd9da1a4dbb421f71293fd5733ea49eb7b3e1 |
| <https://gis.cdc.gov/grasp/nchhstpatlas/Scripts/widgets/statistics.js> | 2026-12-03T02:55:32+00:00 | 200 | [gis-statistics.body](evidence/gis-statistics.body) | 5529 | c62d6a331f5e16d27ddd19623f17129fbdb06e47a15c1480aa5f85bf3784e699 |
| <https://gis.cdc.gov/grasp/nchhstpatlas/tables.html> | 2026-12-03T02:55:33+00:00 | 200 | [gis-tables.body](evidence/gis-tables.body) | 80169 | 06c198fd9a90b9c705de86c449895140e8c1e47b6f20ca970980192e4e97a850 |
| <https://gis.cdc.gov/grasp/nchhstpatlas/Scripts/vendor.bundle.js> | 2026-12-03T02:56:17+00:00 | 200 | [gis-vendor-script.body](evidence/gis-vendor-script.body) | 591309 | cc9ebc8aba3c984ba4c34d1ed80d7806270e330e6ddabc241341904e11674ebe |
| <https://data.cdc.gov/api/catalog/v1?search_context=data.cdc.gov&q=AtlasPlus&limit=50> | 2026-12-03T02:54:57+00:00 | 200 | [portal-atlas.body](evidence/portal-atlas.body) | 130 | 3cebe9a86c2541cb0bb093d202291c98ca3905bfb23fc024d7467c2ad6c0c616 |
| <https://search.cdc.gov/srch/internet/browse2?wt=json&q=%22AtlasPlus%22+AND+%28%22HIV+diagnoses%22+OR+%22hepatitis%22%29+AND+%28%22updated%22+OR+%22new+data%22+OR+%22release%22%29&rows=20&fl=title%2Curl%2Cdescription%2Cdate&fq=title%3A%28%22Connections+Newsletter%22+OR+%22AtlasPlus%22+OR+%22Surveillance+Report%22%29> | 2026-12-03T02:56:19+00:00 | 200 | [search-atlas-updates.body](evidence/search-atlas-updates.body) | 23639 | f81c887e2f33094151c3b322610ab2e4522c03207e7e66b164b8a1fca5178008 |
| <https://search.cdc.gov/srch/internet/browse2?wt=json&q=%22AtlasPlus%22&rows=25&fl=title%2Curl%2Cdescription%2Cdate> | 2026-12-03T02:54:55+00:00 | 200 | [search-atlas.body](evidence/search-atlas.body) | 81829 | 066025d635c6cf9818c4730e5df4089ab1c8664965086d9d40a51791f473a56c |
| <https://search.cdc.gov/srch/internet/browse2?wt=json&q=%22AtlasPlus%22+AND+%28%22viral+hepatitis+data%22+OR+%22acute+hepatitis+C%22+OR+%22hepatitis+surveillance+data%22%29+AND+%28%222023%22+OR+%222024%22+OR+%222025%22+OR+%222000%22%29&rows=15&fl=title%2Curl%2Cdescription%2Cdate> | 2026-12-03T02:56:54+00:00 | 200 | [search-hcv-coverage.body](evidence/search-hcv-coverage.body) | 1570 | cc1d48dfd66d9cc5f6e0564b047ca8a0cb48be342ac848b4773e5441a8c98c0e |
| <https://search.cdc.gov/srch/internet/browse2?wt=json&q=%22hepatitis+C%22+AND+%22AtlasPlus%22+AND+%28%22acute%22+OR+%22chronic%22%29&rows=15&fl=title%2Curl%2Cdescription%2Cdate> | 2026-12-03T02:55:21+00:00 | 200 | [search-hcv.body](evidence/search-hcv.body) | 3568 | d14c4524f176813198bbe9f8b2417b84890e5362c55abaab7dba7c255b38c526 |
| <https://search.cdc.gov/srch/internet/browse2?wt=json&q=%22Atlas+Plus+Historic+Data+Extract%22+OR+%22historic+data+extract%22+OR+%22AtlasPlusHistorical%22&rows=12&fl=title%2Curl%2Cdescription%2Cdate&fq=url%3A%2Acdc.gov%2A+AND+%28url%3A%2Anchhstp%2A+OR+url%3A%2Aatlas%2A%29> | 2026-12-03T02:56:55+00:00 | TimeoutError: The read operation timed out | None | — | — |
| <https://search.cdc.gov/srch/internet/browse2?wt=json&q=%22Historic+Data+Extract%22+OR+%22Atlas+Plus+Supporting+Documentation%22&rows=25&fl=title%2Curl%2Cdescription%2Cdate> | 2026-12-03T02:55:23+00:00 | 200 | [search-historic.body](evidence/search-historic.body) | 5405 | f928e40fc1f84e0e92d46cf47ff62bfb5b933b586cd663f0ea30d28ccc5e6da1 |
| <https://search.cdc.gov/srch/internet/browse2?wt=json&q=%22AtlasPlus%22+AND+%22diagnoses%22+AND+%28%22county%22+OR+%22suppressed%22%29&rows=15&fl=title%2Curl%2Cdescription%2Cdate> | 2026-12-03T02:55:22+00:00 | 200 | [search-hiv.body](evidence/search-hiv.body) | 53040 | 6ca93fb49bed7e1b969429f15d62709bd7754cc9b22b159306f76a107de7158a |
| <https://search.cdc.gov/srch/internet/browse2?wt=json&q=%22AtlasPlus%22+AND+%28%22terms+of+use%22+OR+%22data+use+agreement%22+OR+%22data+use+policy%22+OR+%22redistribution%22+OR+%22copyright%22+OR+%22public+domain%22%29&rows=15&fl=title%2Curl%2Cdescription%2Cdate> | 2026-12-03T02:56:18+00:00 | 200 | [search-license.body](evidence/search-license.body) | 24603 | cb8f93680005be2bef9a5188c3335495c991160e9b1cdf9657a3ac1ba16ea890 |
| <https://search.cdc.gov/srch/internet/browse2?wt=json&q=%22AtlasPlus%22+AND+%28%22suppression%22+OR+%22confidentiality%22+OR+%22citation%22+OR+%22download%22%29&rows=25&fl=title%2Curl%2Cdescription%2Cdate> | 2026-12-03T02:54:56+00:00 | 200 | [search-rules.body](evidence/search-rules.body) | 84016 | a05cc4569f4cca1fd3dbfb92bf0f155c85eb7d9a54f9337a43a82a666994a163 |

### Reused agency evidence

- [cdc-materials](../../row_14/evidence/cdc-materials.txt): <https://www.cdc.gov/other/agencymaterials.html>, 2026-12-03T01:17:22+00:00, HTTP 403, SHA-256 `d870737417717c314ddc2e0f68c8bdb591f102234be220e45be117df611e2f88`.
- [notice-rights](../../row_14/evidence/notice-rights.txt): <https://search.cdc.gov/srch/internet/browse2?wt=json&q=%22copyright%22+AND+%22CDC%22+AND+%28%22public+domain%22+OR+%22permission%22%29&fq=title%3A%28%22CDC+Materials%22+OR+%22Use+of+Agency+Materials%22+OR+%22Use+of+CDC+Materials%22+OR+%22Use+of+Materials%22+OR+%22Use+of+Content%22+OR+%22Copyright%22+OR+%22Website%22+OR+%22Policies%22%29&rows=10&fl=title%2Curl%2Cdescription>, 2026-12-03T01:20:27+00:00, HTTP 200, SHA-256 `9ab54e21b000d2252dc59d44299ccd092d2ea277e17378bd9ab291dc8102ee96`.
- [web-robots](../../row_14/evidence/web-robots.txt): <https://www.cdc.gov/robots.txt>, 2026-12-03T01:17:21+00:00, HTTP 403, SHA-256 `f30f1962e9fc93234cfa4cf99414e9919858877fc35559f4f92341ee52c82df4`.
- [search-robots](../../row_14/evidence/search-robots.txt): <https://search.cdc.gov/robots.txt>, 2026-12-03T01:19:18+00:00, HTTP 404, SHA-256 `90b2d35cd5e08370ed20db81197dd9da1a4dbb421f71293fd5733ea49eb7b3e1`.
- [portal-robots](../../row_14/evidence/portal-robots.txt): <https://data.cdc.gov/robots.txt>, 2026-12-03T01:17:21+00:00, HTTP 200, SHA-256 `934839c9662d4a494493659112786f936b7b342af35f3f7036977aa79c41803e`.

[atlas-home]: https://www.cdc.gov/nchhstp/about/atlasplus.html
[atlas-legacy]: https://www.cdc.gov/nchhstp/atlas/index.htm
[gis-application]: https://gis.cdc.gov/grasp/nchhstpatlas/Scripts/0.bundle.js
[gis-atlas]: https://gis.cdc.gov/grasp/nchhstpatlas/main.html
[gis-charts]: https://gis.cdc.gov/grasp/nchhstpatlas/charts.html
[gis-footnotes]: https://gis.cdc.gov/api/AtlasPlus/getFootnotes
[gis-glossary]: https://gis.cdc.gov/grasp/nchhstpatlas/Content/docs/AtlasPlusGlossary.pdf
[gis-main-script]: https://gis.cdc.gov/grasp/nchhstpatlas/Scripts/main.bundle.js
[gis-maps]: https://gis.cdc.gov/grasp/nchhstpatlas/maps.html
[gis-overview]: https://gis.cdc.gov/grasp/nchhstpatlas/Scripts/eventHandlers/overviewEventHandler.js
[gis-robots]: https://gis.cdc.gov/robots.txt
[gis-statistics]: https://gis.cdc.gov/grasp/nchhstpatlas/Scripts/widgets/statistics.js
[gis-tables]: https://gis.cdc.gov/grasp/nchhstpatlas/tables.html
[gis-vendor-script]: https://gis.cdc.gov/grasp/nchhstpatlas/Scripts/vendor.bundle.js
[portal-atlas]: https://data.cdc.gov/api/catalog/v1?search_context=data.cdc.gov&q=AtlasPlus&limit=50
[search-atlas-updates]: https://search.cdc.gov/srch/internet/browse2?wt=json&q=%22AtlasPlus%22+AND+%28%22HIV+diagnoses%22+OR+%22hepatitis%22%29+AND+%28%22updated%22+OR+%22new+data%22+OR+%22release%22%29&rows=20&fl=title%2Curl%2Cdescription%2Cdate&fq=title%3A%28%22Connections+Newsletter%22+OR+%22AtlasPlus%22+OR+%22Surveillance+Report%22%29
[search-atlas]: https://search.cdc.gov/srch/internet/browse2?wt=json&q=%22AtlasPlus%22&rows=25&fl=title%2Curl%2Cdescription%2Cdate
[search-hcv-coverage]: https://search.cdc.gov/srch/internet/browse2?wt=json&q=%22AtlasPlus%22+AND+%28%22viral+hepatitis+data%22+OR+%22acute+hepatitis+C%22+OR+%22hepatitis+surveillance+data%22%29+AND+%28%222023%22+OR+%222024%22+OR+%222025%22+OR+%222000%22%29&rows=15&fl=title%2Curl%2Cdescription%2Cdate
[search-hcv]: https://search.cdc.gov/srch/internet/browse2?wt=json&q=%22hepatitis+C%22+AND+%22AtlasPlus%22+AND+%28%22acute%22+OR+%22chronic%22%29&rows=15&fl=title%2Curl%2Cdescription%2Cdate
[search-historic-file]: https://search.cdc.gov/srch/internet/browse2?wt=json&q=%22Atlas+Plus+Historic+Data+Extract%22+OR+%22historic+data+extract%22+OR+%22AtlasPlusHistorical%22&rows=12&fl=title%2Curl%2Cdescription%2Cdate&fq=url%3A%2Acdc.gov%2A+AND+%28url%3A%2Anchhstp%2A+OR+url%3A%2Aatlas%2A%29
[search-historic]: https://search.cdc.gov/srch/internet/browse2?wt=json&q=%22Historic+Data+Extract%22+OR+%22Atlas+Plus+Supporting+Documentation%22&rows=25&fl=title%2Curl%2Cdescription%2Cdate
[search-hiv]: https://search.cdc.gov/srch/internet/browse2?wt=json&q=%22AtlasPlus%22+AND+%22diagnoses%22+AND+%28%22county%22+OR+%22suppressed%22%29&rows=15&fl=title%2Curl%2Cdescription%2Cdate
[search-license]: https://search.cdc.gov/srch/internet/browse2?wt=json&q=%22AtlasPlus%22+AND+%28%22terms+of+use%22+OR+%22data+use+agreement%22+OR+%22data+use+policy%22+OR+%22redistribution%22+OR+%22copyright%22+OR+%22public+domain%22%29&rows=15&fl=title%2Curl%2Cdescription%2Cdate
[search-rules]: https://search.cdc.gov/srch/internet/browse2?wt=json&q=%22AtlasPlus%22+AND+%28%22suppression%22+OR+%22confidentiality%22+OR+%22citation%22+OR+%22download%22%29&rows=25&fl=title%2Curl%2Cdescription%2Cdate
[policy]: https://www.cdc.gov/other/agencymaterials.html
