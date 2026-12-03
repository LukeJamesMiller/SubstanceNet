# Row 41 — FHFA House Price Index

| Field | Finding |
|---|---|
| Row | 41 in the [candidate list](../../../protocols/candidate_sources.md). |
| Source | FHFA House Price Index. The [publisher][datasets] calls the county series developmental. |
| Official pages | The [dataset index][datasets], [local FAQ][local-faq], [general FAQ][faq], [website policy][privacy] and [request inventory](#requests) identify all addresses used. |
| Routes | The [bulk workbook][county-workbook] contains annual, not seasonally adjusted all-transactions indexes. The [interactive county map][county-map] displays data. No distinct county series or county API endpoint was established on the [dataset page][datasets]. |
| Barrier | None for the [workbook][county-workbook]. No sign-in or consent requested. No barrier stated for viewing the [map][county-map]. |
| Terms files | [Request inventory](#requests) records the website copyright notice, robots file, API terms and linked terms PDF separately. No file-specific exception found in the [workbook notes][county-workbook]. |
| Terms result | Public domain for this FHFA-produced index. The [policy][privacy] says, “Generally, information and materials produced by Federal agencies, including FHFA, are in the public domain and may be copied and distributed without permission.” That statement excludes seals, protected marks and third-party material. The workbook is an index calculated by FHFA, not the underlying transaction data. The [PDF terms][web-terms] govern API use including indemnification, not the direct XLSX. No API used. |
| Automated access | The [robots file][fhfa-robots] has `User-agent: *` rules excluding paths such as `Disallow: /index.php/search/`, not the file path. The [website policy][privacy] states no automation limit for this file. |
| Attribution wording | The [general FAQ][faq] suggests “Source:  FHFA HPI®” and recommends identifying the index type and seasonal adjustment. Credit FHFA; do not imply endorsement. |
| Test fetch | GET [county workbook][county-workbook], 2026-12-03T03:33:51.864070+00:00, HTTP 200, 5,334,194 bytes, XLSX. The [original](county-workbook.body) has 106,252 unique county-year records and eight columns. SHA-256 and header reply below. |
| Native geography | County FIPS. The [workbook][county-workbook] uses text and numeric storage and includes nine Connecticut planning-region codes. The exact national boundary vintage is not stated. The [local FAQ][local-faq] says the series follows current locations, not historical codes at sale. |
| Area covered | The [workbook][county-workbook] contains 2,795 distinct codes in 50 states and the District of Columbia; no territories. This is not a complete county roster. |
| Native time step | Annual single-family, repeat-transaction nominal price indexes and annual change. [Local FAQ][local-faq]. |
| First and last period | 1975–2025 in the [March 2026 workbook][county-workbook]. Start years vary by county. |
| Collection period held | All nine reference years 2017–2025: 25,103 records in the [workbook][county-workbook]. This verifies historical reference years, not publication vintages. The sequence of superseded releases and last release dated before January 2017 are not established by the [current listing][datasets]. |
| Release schedule | The [workbook][county-workbook] says “Last updated: March 31, 2026.” This is three months after its last reference year. A binding annual release date is not stated in the [local FAQ][local-faq]. |
| Revisions | The [workbook][county-workbook] calls the series developmental and notes revisions for new data or technical adjustments. It does not label each value final or provisional. |
| History kept | The [workbook][county-workbook] keeps earlier reference years. The [dataset index][datasets] does not establish access to all older copies of the county workbook. |
| Suppression | Too few observations can mean an unreported index. The [workbook][county-workbook] describes a period (`.`) for a missing value and blank rebased indexes where the base year is missing. In 2017–2025, 438 native HPI cells are blank; none contains a literal period. No threshold or cause for each blank was verified. See [counts](verification.json). |
| Definition breaks | No dated methodological break within 2017–2025 identified in the [local FAQ][local-faq] or [workbook][county-workbook]. Current-location attribution and changing sample coverage affect comparisons. Do not confuse the three base-year series. |
| Size | The [current workbook][county-workbook] holds the whole reference period in 5,334,194 bytes. Total bytes across superseded releases not stated. |
| Rate limits | Not stated for the workbook in the [policy][privacy] or [robots file][fhfa-robots]. Separate [API terms][web-terms] reserve the right to limit requests. |
| Needs from Luke | None for the direct [workbook][county-workbook]. No API agreement or map export needed. |
| Result | Ready by the [bulk workbook][county-workbook]. If selected, look for a dated county release archive; do not infer its history from the current file. |

## Requests

The initial website-policy lead returned HTTP 404. The policy under FHFA Policies worked. The worker reached its call limit after the numerical test. The coordinator checked the original file and completed this record offline. [Verification](verification.json) uses [verify.py](verify.py). [requests.json](requests.json) records retrieval times in UTC and response headers.

| Address | Action and status | Time | Evidence | SHA-256 |
|---|---|---|---|---|
| <https://www.fhfa.gov/robots.txt> | GET 200 | 2026-12-03T03:33:28.689165+00:00 | [fhfa-robots.body](fhfa-robots.body) | d427ea8d8b9e64bf40f59446e052b61039bd535a83bdd69c3cec1361311fa16f |
| <https://www.fhfa.gov/data/hpi/datasets> | GET 200 | 2026-12-03T03:33:31.726838+00:00 | [datasets.body](datasets.body) | 1b4de44062ab19ac69e6e488efb60aac5cde0bf433544ea0e914363db7ffc4b8 |
| <https://www.fhfa.gov/data/hpi> | GET 200 | 2026-12-03T03:33:31.886835+00:00 | [hpi.body](hpi.body) | 703673b71975d036c04443f1095095a84c395719b20e282acd61a1759c558230 |
| <https://www.fhfa.gov/about/website-policies> | GET 404 | 2026-12-03T03:33:32.018473+00:00 | [policies.body](policies.body) | 50231d86ef298b95e35f43b20b610c427c7f52f1c1e6d67f615853ecfe45682e |
| <https://www.fhfa.gov/about/fhfa-policies> | GET 200 | 2026-12-03T03:33:35.586461+00:00 | [agency-policies.body](agency-policies.body) | 4ce53c993244da7bb4a3cf929c8082557a358afa60dfa5a091250d715f2abbcd |
| <https://www.fhfa.gov/about/fhfa-policies/website-privacy-policy> | GET 200 | 2026-12-03T03:33:35.711978+00:00 | [privacy.body](privacy.body) | 2052ff72714ef70e0912ba3b6323082481c866b9a5143235ac7da4a0f52d5290 |
| <https://www.fhfa.gov/faqs/hpi> | GET 200 | 2026-12-03T03:33:35.845314+00:00 | [faq.body](faq.body) | daffa9c63904fb9069463f9e48786ff01f299e20b04d19bfd3bf4e8df533e29b |
| <https://www.fhfa.gov/data/dashboard/fhfa-hpi-county-map> | GET 200 | 2026-12-03T03:33:35.982645+00:00 | [county-map.body](county-map.body) | 6401fa1e5c07adc6af8d07ac654fea0f1b59499744055faccd339ed8f29288d4 |
| <https://www.fhfa.gov/research/papers/wp1601> | GET 200 | 2026-12-03T03:33:36.640980+00:00 | [working-paper.body](working-paper.body) | b473bef1bf063c7cd5111759df90adf8551c82052e1f23a9d9372670719220e4 |
| <https://www.fhfa.gov/research/papers/house-price-indexes-hpi-technical-description> | GET 200 | 2026-12-03T03:33:36.767307+00:00 | [technical.body](technical.body) | f7125fc319bd67cad9f44a9a5e31c901cd6f1b224f0a167ca30d2a38276f67ea |
| <https://www.fhfa.gov/hpi/download/annual/hpi_at_county.xlsx> | HEAD 200 | 2026-12-03T03:33:47.251433+00:00 | [headers](requests.json) | No body requested |
| <https://www.fhfa.gov/sites/default/files/2026-03/faqs_local_hpis-2025.pdf> | GET 200 | 2026-12-03T03:33:51.306818+00:00 | [local-faq.body](local-faq.body) | 4cab0e4a21b22c1da18973fb24cec1e1db3c6e06cab10d2b8dc80fea2de418d7 |
| <https://www.fhfa.gov/reports/house-price-index> | GET 200 | 2026-12-03T03:33:51.470051+00:00 | [reports.body](reports.body) | 3fae84ec24c358dbb5bf17160a4a2a17298f6b7514c52e54f97bcb88f6b254b9 |
| <https://www.fhfa.gov/data/hpi/focus-pieces> | GET 200 | 2026-12-03T03:33:51.602690+00:00 | [focus.body](focus.body) | 9333fe38224106594a767102ed7ef0142f11f544155a7ed2a991a3d4fdc48f87 |
| <https://www.fhfa.gov/research/papers/wp1604> | GET 200 | 2026-12-03T03:33:51.740085+00:00 | [related-paper.body](related-paper.body) | ad0735fe0216523eecd73be3251f9a2c8bb096fb7267e516d0fc373f3f894d0d |
| <https://www.fhfa.gov/hpi/download/annual/hpi_at_county.xlsx> | GET 200 | 2026-12-03T03:33:51.864070+00:00 | [county-workbook.body](county-workbook.body) | 534e9fd3224c4d9365300cc1be471bcfe4455b72311263a35e9cb50adf79afd1 |
| <https://www.fhfa.gov/research/papers/wp1602> | GET 200 | 2026-12-03T03:35:01.051198+00:00 | [growth-paper.body](growth-paper.body) | a23f2e1f80c6e9a0e43e137528d810a99d2d4fbdd9d9f8bf67eb35b7db0d57dc |
| <https://www.fhfa.gov/about/fhfa-policies/api-terms-of-service> | GET 200 | 2026-12-03T03:35:13.607320+00:00 | [api-terms.body](api-terms.body) | 464d997bd9149a7c7b576caec1ee47dcb3232fec9cd419b9b6ab9bf140f0c19d |
| <https://www.fhfa.gov/sites/default/files/2023-03/tos.pdf> | GET 200 | 2026-12-03T03:35:17.821185+00:00 | [web-terms.body](web-terms.body) | ebeba770c3513ec3db29963b99947c9f9b6a27d04fe70c019bf398a6a3410724 |

[fhfa-robots]: https://www.fhfa.gov/robots.txt
[datasets]: https://www.fhfa.gov/data/hpi/datasets
[hpi]: https://www.fhfa.gov/data/hpi
[policies]: https://www.fhfa.gov/about/website-policies
[agency-policies]: https://www.fhfa.gov/about/fhfa-policies
[privacy]: https://www.fhfa.gov/about/fhfa-policies/website-privacy-policy
[faq]: https://www.fhfa.gov/faqs/hpi
[county-map]: https://www.fhfa.gov/data/dashboard/fhfa-hpi-county-map
[working-paper]: https://www.fhfa.gov/research/papers/wp1601
[technical]: https://www.fhfa.gov/research/papers/house-price-indexes-hpi-technical-description
[county-head]: https://www.fhfa.gov/hpi/download/annual/hpi_at_county.xlsx
[local-faq]: https://www.fhfa.gov/sites/default/files/2026-03/faqs_local_hpis-2025.pdf
[reports]: https://www.fhfa.gov/reports/house-price-index
[focus]: https://www.fhfa.gov/data/hpi/focus-pieces
[related-paper]: https://www.fhfa.gov/research/papers/wp1604
[county-workbook]: https://www.fhfa.gov/hpi/download/annual/hpi_at_county.xlsx
[growth-paper]: https://www.fhfa.gov/research/papers/wp1602
[api-terms]: https://www.fhfa.gov/about/fhfa-policies/api-terms-of-service
[web-terms]: https://www.fhfa.gov/sites/default/files/2023-03/tos.pdf
