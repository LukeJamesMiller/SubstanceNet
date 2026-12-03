# Row 36: BEA county personal income

| Field | Finding |
|---|---|
| Row | [36](../../../protocols/candidate_sources.md). |
| Source | [BEA county personal income][income-current.html], with [county GDP][gdp-current.html] tested separately as the suggested extension. |
| Official pages | [Regional economic accounts][regional.html], [personal income methods][income-methods.pdf], [combined release][release-2025.html], [discontinued products][discontinued.html]. See the request inventory below. |
| Routes | The [public iTable form][itable.html] returned both measures. The [regional download selector](https://apps.bea.gov/regional/downloadzip.htm) and the [archived CAINC35 transfer ZIP](https://apps.bea.gov/regional/histdata/releases/1123lapi/CAINC35.zip) are outside the allowed paths in [apps robots][apps-robots.txt]. Neither was requested. The [Regional API][api-docs.html] is a separate keyed route. |
| Barrier | None on [iTable][itable.html]. Robots restrictions on the file paths apply regardless of key. The [API application][api-signup.html] requires registration and consent. No account opened, terms accepted or key requested. |
| Terms files | [Website policies][terms.html], [linking and reproduction policy][linking.html], [dissemination policy][dissemination.html], [www robots][www-robots.txt], [apps robots][apps-robots.txt], [API terms][api-terms.pdf]. The inventory gives saved files, times and hashes. |
| Terms result | Public domain on the passing website route. The [policy][linking.html] says: “Organizations are free to link to the BEA Web site (www.bea.gov), and unless stated otherwise, the information posted on the BEA Web site is in the public domain and may be used or reproduced without specific permission.” The [API agreement][api-terms.pdf] separately imposes modification and indemnity conditions. No API agreement was needed or accepted for these tests. |
| Automated access | [apps robots][apps-robots.txt] says `Disallow: /` and `Allow: /iTable/`; it also allows `/itable/` and `/api/`, not the regional ZIP paths. The [main site rules][www-robots.txt] did not exclude the product and policy pages. The separate api.bea.gov robots request failed with URLError; no API test. |
| Attribution wording | [Website policy][linking.html]: ‘A citation such as "Source: U.S. Bureau of Economic Analysis" would be appreciated.’ For the untested API the [agreement][api-terms.pdf] says: “This product uses the Bureau of Economic Analysis (BEA) Data API but is not endorsed or certified by BEA.” |
| Test fetch | Separate [income][income-one.json] and [GDP][gdp-one.json] form POSTs for Autauga County, Alabama (`01001`), 2025. Income: `3,636,544` thousand dollars; real GDP: `1,945,722` thousand chained 2017 dollars. Each returned one data row. HTTP 200, JSON in text/plain, 32,736 and 29,465 bytes respectively. See the table below for UTC, hashes, bodies and exact selections. No transfer-by-type web query was made. The [subsequent Q-027 manual archive check](../research_20261203T193537Z-9fe6a610_a479263934e0/supplement.md) verified CAINC35 columns through 2022. |
| Native geography | BEA county or county equivalent; `GeoFips` text. [Methodology §1.47][income-methods.pdf] combines Kalawao and small independent Virginia cities with adjacent counties. [The 2024 release][release-2024.html] replaced Connecticut counties with planning regions beginning with 2024 estimates. A uniform vintage was not established. |
| Area covered | The [2025 release][release-2025.html] reports GDP increases in 2,131 counties, declines in 947 and no change in 37 (3,115 units). The [methods][income-methods.pdf] include DC, Alaska and Louisiana equivalents. No state-by-state or territory inventory was tested. |
| Native time step | Calendar year in the [income and GDP release][release-2025.html]. |
| First and last period | [Income year selector][income-one.json]: 1969–2025. [GDP year selector][gdp-one.json]: 2001–2025. These are available selections, not verified observations everywhere. First and last periods of the [transfer archive][discontinued.html] not verified. |
| Collection period held | All nine years 2017–2025 offered by both selectors; only 2025 tested. [Income][income-release-index.html] and [GDP news archives][gdp-release-index.html] did not establish a complete annual vintage inventory or the last pre-2017 release. An old observation in a new table is not a preceding release. |
| Release schedule | Annual. The [2025 release][release-2025.html] is dated December 2, 2026, about eleven months after year-end. Lag varies; [2024 release][release-2024.html] was issued in 2026. |
| Revisions | The [2025 income footnote][income-one.json] says the update revised 2009–2024. The [GDP footnote][gdp-one.json] says it revised 2013–2024. No provisional/final field appeared in either selected cell. |
| History kept | Current tables retain long series but revise past years. The [historical archive][archive-core.html] redirected to `/histdata/`, outside the apps permission list. [Discontinued tables][discontinued.html] link dated archives. Not all historical vintages verified. |
| Suppression | [Methods chapter 8][income-methods.pdf] describes nondisclosure cells for county industry detail and `(E)` for published major portions of some area aggregates. No suppression marker appeared in either test. No rule specific to the two totals or detailed transfer series verified. |
| Definition breaks | [BEA][discontinued-tables.html] discontinued CAINC35 (detailed personal current transfer receipts); its [announcement list][discontinued.html] gives November 1, 2024. The 2024 release implemented Connecticut planning regions; do not splice old counties onto them. A total transfer measure does not replace a missing type. |
| Size | Both sample sizes above come from the [form][itable.html]. Total collection-period and largest original bulk file sizes not established; do not infer from sample lengths. |
| Rate limits | No numeric form limit stated on [iTable][itable.html]. The separate [API guide][api-guide.pdf] lists 100 requests, 100 MB and 30 errors per minute. |
| Needs from Luke | No additional archive copy for this test. Browser provenance was not supplied. See the [verification](../research_20261203T193537Z-9fe6a610_a479263934e0/supplement.md). |
| Result | Ready on iTable for income and GDP. The CAINC35 evidence is an owner handoff, not a successful unattended request. See the [verification](../research_20261203T193537Z-9fe6a610_a479263934e0/supplement.md). |

## Request inventory

Each manifest records the address, time, method and, for POST, exact request body. The state-options form request returned HTTP 500. Both subsequent table requests succeeded. The two legacy product addresses returned HTTP 301; the destination pages worked. Document discovery, not county access, failed on the separate API robots request and archive redirect. Check a permitted historical route if the transfer archive is retained. No API substitution or manual archive download has been authorized.

| Request manifest | Address | UTC | HTTP | Saved body or outcome | SHA-256 of public body |
|---|---|---|---|---|---|
| [additional.html](evidence/additional.html.json) | <https://www.bea.gov/news/lagdppi-release-additional-information> | 2026-12-03T03:18:55+00:00 | 200 | [additional.html](evidence/additional.html) | e2179a16309c5c2d521287fbe052389b09ef8d3f10594493ff10d11baa2251e1 |
| [api-docs.html](evidence/api-docs.html.json) | <https://apps.bea.gov/API/docs/index.htm> | 2026-12-03T03:18:55+00:00 | 200 | [api-docs.html](evidence/api-docs.html) | e1d8cee49efb466047cc8fab164df55c4e994243b700d7628b69213f1cdb2101 |
| [api-guide.pdf](evidence/api-guide.pdf.json) | <https://apps.bea.gov/api/_pdf/bea_web_service_api_user_guide.pdf> | 2026-12-03T03:19:08+00:00 | 200 | [api-guide.sanitized-text.txt](evidence/api-guide.sanitized-text.txt) | a8a4efb2866a8affb5ab0fbadea2cba3eede215a79c188a1cfa8f80a6d88502b |
| [api-robots.txt](evidence/api-robots.txt.json) | <https://api.bea.gov/robots.txt> | 2026-12-03T03:18:30+00:00 | none | URLError | no response |
| [api-signup.html](evidence/api-signup.html.json) | <https://apps.bea.gov/api/signup/> | 2026-12-03T03:18:42+00:00 | 200 | [api-signup.html](evidence/api-signup.html) | 80f06dc41f8e14de045200037a5e622f0c0a61cd9d826e3cdf91958b26ea179c |
| [api-terms.pdf](evidence/api-terms.pdf.json) | <https://apps.bea.gov/API/_pdf/bea_api_tos.pdf> | 2026-12-03T03:18:55+00:00 | 200 | [api-terms.pdf](evidence/api-terms.pdf) | c2a1ddb3d8dd0739c2db27be415c14fa353a3c8c9898290ee9a04f0b33d56faa |
| [api.html](evidence/api.html.json) | <https://apps.bea.gov/api/> | 2026-12-03T03:18:36+00:00 | 200 | [api.html](evidence/api.html) | 2823bc401c9ce944949fdf751e3523dcdd6eb2bc94d4aee289ae122db33f54ac |
| [apps-robots.txt](evidence/apps-robots.txt.json) | <https://apps.bea.gov/robots.txt> | 2026-12-03T03:18:29+00:00 | 200 | [apps-robots.txt](evidence/apps-robots.txt) | 02df0b86cbee06e43308c468cd4f6a609da2aa841a5beba255ca8d0ed63dd8f6 |
| [archive-core.html](evidence/archive-core.html.json) | <https://apps.bea.gov/histdatacore/> | 2026-12-03T03:19:49+00:00 | 307 | [archive-core.html](evidence/archive-core.html) | e5f327b23334d07ffc095ade9ea8988752c93b7ef0253eed4f30307ba649615d |
| [discontinued-tables.html](evidence/discontinued-tables.html.json) | <https://www.bea.gov/itable/discontinued-data-tables> | 2026-12-03T03:19:49+00:00 | 200 | [discontinued-tables.html](evidence/discontinued-tables.html) | 91a3cc1f1ebd9891baa846558eaf6667d4395ad8866cc0785baed860c1287c56 |
| [discontinued.html](evidence/discontinued.html.json) | <https://www.bea.gov/data/discontinued-or-delayed-statistics> | 2026-12-03T03:19:41+00:00 | 200 | [discontinued.html](evidence/discontinued.html) | 0b42124f4e78dc161049dbe5e7ebf084d75be2b20f517c735f9c11659b934b83 |
| [dissemination.html](evidence/dissemination.html.json) | <https://www.bea.gov/about/policies-and-information/data-dissemination> | 2026-12-03T03:18:42+00:00 | 200 | [dissemination.html](evidence/dissemination.html) | 8f6def16e662d8a51135aa9a3dc3e07f309493d0c11ca113f30f80934d1184b3 |
| [gdp-current.html](evidence/gdp-current.html.json) | <https://www.bea.gov/data/gdp/gdp-by-county> | 2026-12-03T03:18:41+00:00 | 200 | [gdp-current.html](evidence/gdp-current.html) | 9b65ed0121d61c45ea20eb1206c03ef81513a82608c38bd9a4b39577ae8cc2a1 |
| [gdp-one.json](evidence/gdp-one.json.json) | <https://apps.bea.gov/iTable/core/data/app/GetSteps> | 2026-12-03T03:20:51+00:00 | 200 | [gdp-one.json](evidence/gdp-one.json) | 52cf05b5dfae704263ee914ebbc8ddda9a8951293423735deb7318613805635b |
| [gdp-release-index.html](evidence/gdp-release-index.html.json) | <https://www.bea.gov/news/archive?field_related_product_target_id=971&created_1=All&title=> | 2026-12-03T03:21:03+00:00 | 200 | [gdp-release-index.html](evidence/gdp-release-index.html) | 9757313ad066131234eb0132e29707416c19343cafec20aad195ee70111a293e |
| [gdp.html](evidence/gdp.html.json) | <https://www.bea.gov/data/gdp/gdp-county-metro-and-other-areas> | 2026-12-03T03:18:35+00:00 | 301 | [gdp.html](evidence/gdp.html) | a6316b1ea397f236ba228201dc2cf140c66632f7c7246b036a54aa21712d6d39 |
| [income-2023-release.html](evidence/income-2023-release.html.json) | <https://www.bea.gov/news/2024/personal-income-county-and-metropolitan-area-2023> | 2026-12-03T03:21:03+00:00 | 200 | [income-2023-release.html](evidence/income-2023-release.html) | 590b6def9c1212c5be88a79f2ea3ed04329594d0ec2f4908b390b499b969f0ed |
| [income-current.html](evidence/income-current.html.json) | <https://www.bea.gov/data/income-saving/personal-income-by-county> | 2026-12-03T03:18:41+00:00 | 200 | [income-current.html](evidence/income-current.html) | 53335e765a37d7e961184c50a305893cdc7295b270e8946b45bdfe93a28838de |
| [income-methods.html](evidence/income-methods.html.json) | <https://www.bea.gov/resources/methodologies/county-personal-income-concepts-methods> | 2026-12-03T03:19:08+00:00 | 200 | [income-methods.html](evidence/income-methods.html) | 7dc6c2ba00cc4ef8e2ccf4aa18938a3ebc58b13bfd411a9911e2edafe911d6fa |
| [income-methods.pdf](evidence/income-methods.pdf.json) | <https://www.bea.gov/system/files/methodologies/BEA-County-Personal-Income-Concepts-and-Methods.pdf> | 2026-12-03T03:19:50+00:00 | 200 | [income-methods.pdf](evidence/income-methods.pdf) | f74f42277b30a133592a0b8abe98c985e587f85a579b9a79937b259be0389eca |
| [income-one.json](evidence/income-one.json.json) | <https://apps.bea.gov/iTable/core/data/app/GetSteps> | 2026-12-03T03:20:46+00:00 | 200 | [income-one.json](evidence/income-one.json) | cd1854aa82a87280a94d0df7455177aeae1acb8cb3435508d4c1e4734d8fdfe2 |
| [income-release-index.html](evidence/income-release-index.html.json) | <https://www.bea.gov/news/archive?field_related_product_target_id=466&created_1=All&title=> | 2026-12-03T03:21:03+00:00 | 200 | [income-release-index.html](evidence/income-release-index.html) | 2647a8178960d4962c0012d07671c918451c05cf47504783d533c138e8362650 |
| [income.html](evidence/income.html.json) | <https://www.bea.gov/data/income-saving/personal-income-county-metro-and-other-areas> | 2026-12-03T03:18:35+00:00 | 301 | [income.html](evidence/income.html) | 400e67d953596fddd28c287bfd20f28b491228ba015b73da01f99e0654671e78 |
| [itable-app.json](evidence/itable-app.json.json) | <https://apps.bea.gov/iTable/core/data/app/70> | 2026-12-03T03:19:31+00:00 | 200 | [itable-app.json](evidence/itable-app.json) | 3d473f0ebeb06b0f0e3c343d2ba1265f33e97903d85f90c98e5d96287e869e63 |
| [itable-scripts.js](evidence/itable-scripts.js.json) | <https://apps.bea.gov/itable/js/scripts.js?v271> | 2026-12-03T03:19:08+00:00 | 200 | [itable-scripts.js](evidence/itable-scripts.js) | ef33355941433d5076cc79b9b628e685314648c6df0b2427b18161d27ebba084 |
| [itable.html](evidence/itable.html.json) | <https://apps.bea.gov/itable/?ReqID=70&step=1> | 2026-12-03T03:18:56+00:00 | 200 | [itable.html](evidence/itable.html) | 936f8f9bbd93fc022cafd25712dd194228bdd4669d2d47165d85621feee6c03d |
| [linking.html](evidence/linking.html.json) | <https://www.bea.gov/about/policies-and-information/linking> | 2026-12-03T03:18:42+00:00 | 200 | [linking.html](evidence/linking.html) | ef25f5d942242b3f1345ec8429cc78fe6144d5a93a33e0fb7083ee4d351fa94a |
| [regional.html](evidence/regional.html.json) | <https://www.bea.gov/itable/regional-gdp-and-personal-income> | 2026-12-03T03:18:36+00:00 | 200 | [regional.html](evidence/regional.html) | e1d0d4548483d7a56ea43973f5f986c2e0e0e58ea64eca07e379696309ebf26d |
| [release-2024.html](evidence/release-2024.html.json) | <https://www.bea.gov/news/2026/gross-domestic-product-county-and-personal-income-county-2024> | 2026-12-03T03:18:42+00:00 | 200 | [release-2024.html](evidence/release-2024.html) | 47cba54ec6a21f5a4542133016e9ec4c7f58061ac1393490f0b994030eccf128 |
| [release-2025.html](evidence/release-2025.html.json) | <https://www.bea.gov/news/2026/gdp-county-and-personal-income-county-2025> | 2026-12-03T03:18:42+00:00 | 200 | [release-2025.html](evidence/release-2025.html) | 18d2929563a9847cd4679908fe320f614c3663174996211780db9544150a8249 |
| [state-options.json](evidence/state-options.json.json) | <https://apps.bea.gov/iTable/core/data/app/GetStep> | 2026-12-03T03:20:38+00:00 | 500 | [state-options.json](evidence/state-options.json) | ad3e7fba8ede4ecbc1a842f7b3545a5f0a540952adf017ffb7a2f111d9c2828a |
| [terms.html](evidence/terms.html.json) | <https://www.bea.gov/about/policies-and-information> | 2026-12-03T03:18:36+00:00 | 200 | [terms.html](evidence/terms.html) | b52e887593052003d41c9a197dde108ab71121b6e5dcac09ee3c008e6a7626d0 |
| [www-robots.txt](evidence/www-robots.txt.json) | <https://www.bea.gov/robots.txt> | 2026-12-03T03:18:29+00:00 | 200 | [www-robots.txt](evidence/www-robots.txt) | 773fb8d35bb9a39d35335ee6db8dc5c912d2aacbfb823152d9c61cd647dd902d |

The API guide PDF contains an example UserID. The original PDF remains in account-only quarantine. Only a labeled text extraction with one value redacted is public; it is not a byte copy of the PDF. Both sets of sizes and hashes are in the request manifest. Neither test response was altered.

[additional.html]: https://www.bea.gov/news/lagdppi-release-additional-information
[api-docs.html]: https://apps.bea.gov/API/docs/index.htm
[api-guide.pdf]: https://apps.bea.gov/api/_pdf/bea_web_service_api_user_guide.pdf
[api-robots.txt]: https://api.bea.gov/robots.txt
[api-signup.html]: https://apps.bea.gov/api/signup/
[api-terms.pdf]: https://apps.bea.gov/API/_pdf/bea_api_tos.pdf
[api.html]: https://apps.bea.gov/api/
[apps-robots.txt]: https://apps.bea.gov/robots.txt
[archive-core.html]: https://apps.bea.gov/histdatacore/
[discontinued-tables.html]: https://www.bea.gov/itable/discontinued-data-tables
[discontinued.html]: https://www.bea.gov/data/discontinued-or-delayed-statistics
[dissemination.html]: https://www.bea.gov/about/policies-and-information/data-dissemination
[gdp-current.html]: https://www.bea.gov/data/gdp/gdp-by-county
[gdp-one.json]: https://apps.bea.gov/iTable/core/data/app/GetSteps
[gdp-release-index.html]: https://www.bea.gov/news/archive?field_related_product_target_id=971&created_1=All&title=
[gdp.html]: https://www.bea.gov/data/gdp/gdp-county-metro-and-other-areas
[income-2023-release.html]: https://www.bea.gov/news/2024/personal-income-county-and-metropolitan-area-2023
[income-current.html]: https://www.bea.gov/data/income-saving/personal-income-by-county
[income-methods.html]: https://www.bea.gov/resources/methodologies/county-personal-income-concepts-methods
[income-methods.pdf]: https://www.bea.gov/system/files/methodologies/BEA-County-Personal-Income-Concepts-and-Methods.pdf
[income-one.json]: https://apps.bea.gov/iTable/core/data/app/GetSteps
[income-release-index.html]: https://www.bea.gov/news/archive?field_related_product_target_id=466&created_1=All&title=
[income.html]: https://www.bea.gov/data/income-saving/personal-income-county-metro-and-other-areas
[itable-app.json]: https://apps.bea.gov/iTable/core/data/app/70
[itable-scripts.js]: https://apps.bea.gov/itable/js/scripts.js?v271
[itable.html]: https://apps.bea.gov/itable/?ReqID=70&step=1
[linking.html]: https://www.bea.gov/about/policies-and-information/linking
[regional.html]: https://www.bea.gov/itable/regional-gdp-and-personal-income
[release-2024.html]: https://www.bea.gov/news/2026/gross-domestic-product-county-and-personal-income-county-2024
[release-2025.html]: https://www.bea.gov/news/2026/gdp-county-and-personal-income-county-2025
[state-options.json]: https://apps.bea.gov/iTable/core/data/app/GetStep
[terms.html]: https://www.bea.gov/about/policies-and-information
[www-robots.txt]: https://www.bea.gov/robots.txt

## Current access finding

BEA retains CAINC35 as a historical candidate under Q-017. The archive index redirected to an excluded path; the permitted release workbook contains per capita income only. A guessed release slug returned 404. No CAINC35 years or counties were verified. Q-027 requests a signed-out manual test of the listed archive. Do not substitute total transfers. See the [verified follow-up](../research_20261203T193537Z-9fe6a610_d8ef5905a3b1/supplement.md) for the requests, terms and checks. Earlier tests above are retained as history.

## Current finding after Q-027

The 22,604,331-byte owner upload passed all 60 member CRC checks in place. It holds 1969–2022 annual columns, including six years in scope. The publisher path remains excluded by robots. No request, second copy or disk extraction was made. Publisher response headers and retrieval time remain unverified. Do not fill 2023–2025. See the [verification](../research_20261203T193537Z-9fe6a610_a479263934e0/supplement.md).
