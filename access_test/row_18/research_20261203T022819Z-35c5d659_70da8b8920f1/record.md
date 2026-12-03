# Row 18: CMS Medicare Part D prescribers

| Field | Finding |
|---|---|
| Row | [18](../../../protocols/candidate_sources.md). |
| Source | CMS Medicare Part D prescribers. The [provider product][product] is *Medicare Part D Prescribers - by Provider*. |
| Official pages | [Product][product], [CMS catalog][legacy-catalog], [2024 field definitions][api-dictionary], [methodology][methodology], [PDF dictionary][dictionary-pdf]. |
| Routes | Annual CSV and dated API distributions are listed [below](#annual-distributions-in-the-cms-catalog). The [product][product] returned a JavaScript shell, not the data. The catalog also lists a current API alias. |
| Barrier | None for the [dated public API][one-provider] or [CSV][csv-2024-headers]. |
| Terms files | [Reused terms evidence](#reused-policies-and-metadata). The [catalog][legacy-catalog] declares the license for this exact title. |
| Terms result | Public domain with approved non-endorsement. The [API FAQ][api-faq] says, “Works of the U.S. Government are in the public domain, and you don’t need permission to reuse them, but an attribution to the agency as the source is appreciated.” |
| Automated access | [Robots][data-robots-final] allows the tested data path with `Crawl-delay: 10`. The [API FAQ][api-faq] states “Attempts to circumvent access controls are prohibited.” |
| Attribution wording | No prescribed credit line identified. Credit CMS and the provider product and data year. [Government copyright guidance][works-current]: “You cannot use government materials in a way that implies endorsement by a government agency, official, or employee.” |
| Test fetch | [One provider in 2024, six projected fields][one-provider]. GET 200, JSON, 145 bytes, 2026-12-03 02:40:30 UTC. [Original](evidence/one-provider.body). It had 43 total claims, 0 opioid claims and a published rate of 0, not a blank. The [2024 CSV HEAD][csv-2024-headers] returned 200 without a length. |
| Native geography | Provider NPI and first five digits of the provider ZIP code as reported in NPPES, not a beneficiary county. State and country fields are defined in the [dictionary][dictionary-pdf]. The [methodology][methodology] dates the provider address to the end of the year after the data year. No county vintage applies. |
| Area covered | The [sample][one-provider] contains a California provider. Exhaustive state, District of Columbia and territory coverage was not measured. |
| Native time step | Annual calendar year per [dated distributions][legacy-catalog]. |
| First and last period | 2013 through 2024 in the [catalog][legacy-catalog]. |
| Collection period held | Current CSV and API for each year 2017–2024, not 2025. [Catalog][legacy-catalog] also holds 2016. Latest verified release published before January 2017 was the [2014 data announcement in August 2016][history-updated-prescriber-level-medicare-data]. Exact historical versions may differ. |
| Release schedule | Annual (`R/P1Y`) in the [catalog][legacy-catalog]. The 2024 distribution was modified August 3, 2026. Fixed lag not stated. |
| Revisions | The [methodology][methodology] records 2013–2019 suppression updates in 2021 and revisions to 2013–2021 in 2024. Part D events are final-action through the June 30 cutoff in the following year. A final or provisional publication label is not stated. |
| History kept | Twelve annual data years in the [catalog][legacy-catalog]. Superseded versions of individual years not verified. |
| Suppression | The [dictionary][dictionary-pdf] specifies blanks for suppressed opioid claim counts of 1–10 and dependent measures. The [methodology][methodology] also describes complementary suppression, suppression flags and suppression of small beneficiary counts. Retain blanks, flags and zeros distinctly. |
| Definition breaks | Long-acting opioid classification changed from CDC MME lists to the Medicare Part D Overutilization Monitoring System in 2021. The [methodology][methodology] also describes changes in suppression and provider specialty source coding. |
| Size | Eight [2017–2024 CSVs](#annual-distributions-in-the-cms-catalog): 5,611,680,182 advertised bytes. Largest: 2024 at 786,130,236 bytes. The 2014 data year adds 579,596,506 bytes at current file size. Exact bytes for all historical publication vintages not known. Do not silently filter or aggregate. |
| Rate limits | [Portal robots][data-robots-final]: `Crawl-delay: 10`. [API FAQ][api-faq]: default 1,000 and at most 5,000 records per request. No requests-per-time quota stated. |
| Needs from Luke | None for the [tested route][one-provider]. Repository sizing is separate from permission; lossless splitting would be required for these CSVs. Storage decision: [Q-030](../../../QUESTIONS.md#q-030-open). |
| Result | **Ready.** The [public API][one-provider] returned provider-level opioid measures. The access test does not select this product or establish all geographic coverage. |

## Annual distributions in the CMS catalog

| Data year | API | CSV | Resource inventory | Advertised CSV bytes |
|---|---|---|---|---|
| 2013 | [API](https://data.cms.gov/data-api/v1/dataset/b220b86f-30f6-4196-ab70-72fc209aae94/data) | [CSV](https://data.cms.gov/sites/default/files/2026-08/c39345cb-ea6d-4312-a695-8410b45c92ab/mup_dpr_ry21_p04_v20_dy13_npi.csv) | [resources](https://data.cms.gov/data-api/v1/dataset-resources/b220b86f-30f6-4196-ab70-72fc209aae94) | Not checked |
| 2014 | [API](https://data.cms.gov/data-api/v1/dataset/f342f282-97d5-4c96-bc8a-7e8987c2e379/data) | [CSV](https://data.cms.gov/sites/default/files/2026-08/e11a5415-1967-4207-8ae3-329cfe3fedef/mup_dpr_ry21_p04_v20_dy14_npi.csv) | [resources](https://data.cms.gov/data-api/v1/dataset-resources/f342f282-97d5-4c96-bc8a-7e8987c2e379) | 579,596,506 |
| 2015 | [API](https://data.cms.gov/data-api/v1/dataset/d3e63361-723e-45ae-a8c5-c4de4ca0152a/data) | [CSV](https://data.cms.gov/sites/default/files/2026-08/a846e593-06fb-4ed5-9b2f-b5a31acfef82/mup_dpr_ry21_p04_v20_dy15_npi.csv) | [resources](https://data.cms.gov/data-api/v1/dataset-resources/d3e63361-723e-45ae-a8c5-c4de4ca0152a) | Not checked |
| 2016 | [API](https://data.cms.gov/data-api/v1/dataset/5ca8ef44-a61c-496b-b82a-424851316264/data) | [CSV](https://data.cms.gov/sites/default/files/2026-08/e8255bdf-5e85-425c-9e6c-1cc460ccce51/mup_dpr_ry21_p04_v20_dy16_npi.csv) | [resources](https://data.cms.gov/data-api/v1/dataset-resources/5ca8ef44-a61c-496b-b82a-424851316264) | 615,073,458 |
| 2017 | [API](https://data.cms.gov/data-api/v1/dataset/1233b56f-b7b2-4ee0-9d9c-94b74b7fdc79/data) | [CSV](https://data.cms.gov/sites/default/files/2026-08/8a65e4c8-3c6a-48f2-99ba-422987d953af/mup_dpr_ry21_p04_v20_dy17_npi.csv) | [resources](https://data.cms.gov/data-api/v1/dataset-resources/1233b56f-b7b2-4ee0-9d9c-94b74b7fdc79) | 631,867,428 |
| 2018 | [API](https://data.cms.gov/data-api/v1/dataset/0b4a3f5a-9cc0-4f61-a2a9-34945b85d84b/data) | [CSV](https://data.cms.gov/sites/default/files/2026-08/a4b0ff0a-f869-4a51-9dce-59a5b018a609/mup_dpr_ry21_p04_v20_dy18_npi.csv) | [resources](https://data.cms.gov/data-api/v1/dataset-resources/0b4a3f5a-9cc0-4f61-a2a9-34945b85d84b) | 652,962,830 |
| 2019 | [API](https://data.cms.gov/data-api/v1/dataset/1f0bef67-2dae-460d-ac47-02866bb3a4bb/data) | [CSV](https://data.cms.gov/sites/default/files/2026-08/d4a0a871-5e6a-4180-8d89-82b56ff08175/mup_dpr_ry21_p04_v20_dy19_npi.csv) | [resources](https://data.cms.gov/data-api/v1/dataset-resources/1f0bef67-2dae-460d-ac47-02866bb3a4bb) | 671,751,347 |
| 2020 | [API](https://data.cms.gov/data-api/v1/dataset/265b3d0b-495d-424c-a204-5e3b86e4e6d0/data) | [CSV](https://data.cms.gov/sites/default/files/2026-08/0df99eb3-9bfe-46ac-8dd0-c5e700781aae/mup_dpr_ry22_p04_v20_dy20_npi.csv) | [resources](https://data.cms.gov/data-api/v1/dataset-resources/265b3d0b-495d-424c-a204-5e3b86e4e6d0) | 675,822,659 |
| 2021 | [API](https://data.cms.gov/data-api/v1/dataset/838f7a4c-0423-4370-8227-588ce9b94b93/data) | [CSV](https://data.cms.gov/sites/default/files/2026-08/a8cb773f-4a79-42de-b7ad-83da254416bf/mup_dpr_ry23_p04_v20_dy21_npi.csv) | [resources](https://data.cms.gov/data-api/v1/dataset-resources/838f7a4c-0423-4370-8227-588ce9b94b93) | 694,392,872 |
| 2022 | [API](https://data.cms.gov/data-api/v1/dataset/adcdaca6-0c9c-485f-af21-1abc16104d6c/data) | [CSV](https://data.cms.gov/sites/default/files/2026-08/0cdbfc0d-257d-4eb0-bcc8-71e5462ec320/mup_dpr_ry24_p04_v20_dy22_npi.csv) | [resources](https://data.cms.gov/data-api/v1/dataset-resources/adcdaca6-0c9c-485f-af21-1abc16104d6c) | 737,566,989 |
| 2023 | [API](https://data.cms.gov/data-api/v1/dataset/42888afe-3b85-4a61-a4ee-091f00bd62bc/data) | [CSV](https://data.cms.gov/sites/default/files/2026-08/7f74c86e-ca81-4255-8951-3275c4361241/mup_dpr_ry25_p04_v20_dy23_npi.csv) | [resources](https://data.cms.gov/data-api/v1/dataset-resources/42888afe-3b85-4a61-a4ee-091f00bd62bc) | 761,185,821 |
| 2024 | [API](https://data.cms.gov/data-api/v1/dataset/2d38b6fd-f7a9-4edd-98f6-06ae3b4d1b8c/data) | [CSV](https://data.cms.gov/sites/default/files/2026-08/373e45e5-33ec-452c-9302-a4bdbc203459/mup_dpr_ry26_p04_v20_dy24_npi.csv) | [resources](https://data.cms.gov/data-api/v1/dataset-resources/2d38b6fd-f7a9-4edd-98f6-06ae3b4d1b8c) | 786,130,236 |

The catalog describes current distributions by data year, not immutable historical snapshots. CMS announced the 2013 data in 2015 and the 2014 update in August 2016. Each linked newsroom response is labeled as sanitized below. An exhaustive chronology of intervening editions by publication date was not verified.

## Reused policies and metadata

| Source address | Retrieved UTC | HTTP | SHA-256 | Local file |
|---|---|---|---|---|
| [legacy-catalog][legacy-catalog] | 2026-12-03T01:33:10+00:00 | 200 | `65f01ebf4e634d2b81b8f4f178d4d2716a6442a8eacec013efbad22bfdedad78` | [response](../../row_16/evidence/legacy-catalog.txt) |
| [data-robots][data-robots] | 2026-12-03T01:30:47+00:00 | 302 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` | [response](../../row_16/evidence/data-robots.txt) |
| [data-robots-final][data-robots-final] | 2026-12-03T01:31:00+00:00 | 200 | `89c4d30482ff249f0b0ac36f58a58d99059c615da6d4b840d13bca109daf2b5d` | [response](../../row_16/evidence/data-robots-final.txt) |
| [cms-robots][cms-robots] | 2026-12-03T01:30:47+00:00 | 200 | `bc87c73da738796d324c1b0b76a799ea1b427cedf2af5fbbd4853bbf30e9d9d1` | [response](../../row_16/evidence/cms-robots.txt) |
| [works-robots][works-robots] | 2026-12-03T01:33:37+00:00 | 200 | `57210da4611cc41b25fb10231cdadd60520cb5ef20ad92309cdd0df6fd12377a` | [response](../../row_16/evidence/works-robots.txt) |
| [works-policy][works-policy] | 2026-12-03T01:33:47+00:00 | 200 | `b5128fd8bd0fbcb642b2cc21647a3352bfeea66030abe6221084b41db2cc1c71` | [response](../../row_16/evidence/works-policy.txt) |
| [works-current][works-current] | 2026-12-03T01:33:57+00:00 | 200 | `b70ac3de52031e945744df6d12fa064043584fc3d2e74877dec9bdaa992bfa38` | [response](../../row_16/evidence/works-current.txt) |
| [api-faq][api-faq] | 2026-12-03T01:32:26+00:00 | 200 | `e252f0c5f8b62d73b3c0929a0264e8c5a4a3cdef0c0ced0be42d70b3d5298153` | [response](../../row_16/evidence/api-faq.txt) |

## Test evidence

The request files below contain the original sizes and hashes. The two newsroom pages each contained one incidental Mapbox credential. Only that span was replaced. Their request files also give the sanitized sizes, hashes and replacement counts. The original HTML is in account-only quarantine, not Git. The numerical response is original.

| Address | UTC | HTTP | Original bytes | Evidence |
|---|---|---|---|---|
| [api-dictionary][api-dictionary] | 2026-12-03T02:40:09.535990+00:00 | 200 | 35,230 | [request](evidence/api-dictionary.json); [body](evidence/api-dictionary.body) |
| [csv-2024-headers][csv-2024-headers] | 2026-12-03T02:42:04.817329+00:00 | 200 | 0 | [request](evidence/csv-2024-headers.json) |
| [dictionary-pdf][dictionary-pdf] | 2026-12-03T02:43:03.193666+00:00 | 200 | 173,192 | [request](evidence/dictionary-pdf.json); [body](evidence/dictionary-pdf.body) |
| [history-cms-releases-prescriber-level-medicare-data-first-time][history-cms-releases-prescriber-level-medicare-data-first-time] | 2026-12-03T02:43:13.610900+00:00 | 200 | 70,566 | [request](evidence/history-cms-releases-prescriber-level-medicare-data-first-time.json); [sanitized copy](evidence/history-cms-releases-prescriber-level-medicare-data-first-time.sanitized.body) |
| [history-updated-prescriber-level-medicare-data][history-updated-prescriber-level-medicare-data] | 2026-12-03T02:43:24.513834+00:00 | 200 | 68,465 | [request](evidence/history-updated-prescriber-level-medicare-data.json); [sanitized copy](evidence/history-updated-prescriber-level-medicare-data.sanitized.body) |
| [methodology][methodology] | 2026-12-03T02:40:20.117946+00:00 | 200 | 411,887 | [request](evidence/methodology.json); [body](evidence/methodology.body) |
| [one-provider][one-provider] | 2026-12-03T02:40:30.370888+00:00 | 200 | 145 | [request](evidence/one-provider.json); [body](evidence/one-provider.body) |
| [product][product] | 2026-12-03T02:39:48.763265+00:00 | 200 | 2,962 | [request](evidence/product.json); [body](evidence/product.body) |
| [resources-2014][resources-2014] | 2026-12-03T02:43:52.258684+00:00 | 200 | 1,418 | [request](evidence/resources-2014.json); [body](evidence/resources-2014.body) |
| [resources-2016][resources-2016] | 2026-12-03T02:40:41.137831+00:00 | 200 | 1,418 | [request](evidence/resources-2016.json); [body](evidence/resources-2016.body) |
| [resources-2017][resources-2017] | 2026-12-03T02:40:51.577741+00:00 | 200 | 1,418 | [request](evidence/resources-2017.json); [body](evidence/resources-2017.body) |
| [resources-2018][resources-2018] | 2026-12-03T02:41:02.031675+00:00 | 200 | 1,418 | [request](evidence/resources-2018.json); [body](evidence/resources-2018.body) |
| [resources-2019][resources-2019] | 2026-12-03T02:41:12.484616+00:00 | 200 | 1,418 | [request](evidence/resources-2019.json); [body](evidence/resources-2019.body) |
| [resources-2020][resources-2020] | 2026-12-03T02:41:22.948550+00:00 | 200 | 1,418 | [request](evidence/resources-2020.json); [body](evidence/resources-2020.body) |
| [resources-2021][resources-2021] | 2026-12-03T02:41:33.424495+00:00 | 200 | 1,418 | [request](evidence/resources-2021.json); [body](evidence/resources-2021.body) |
| [resources-2022][resources-2022] | 2026-12-03T02:41:43.877457+00:00 | 200 | 1,418 | [request](evidence/resources-2022.json); [body](evidence/resources-2022.body) |
| [resources-2023][resources-2023] | 2026-12-03T02:41:54.328370+00:00 | 200 | 1,327 | [request](evidence/resources-2023.json); [body](evidence/resources-2023.body) |
| [resources-2024][resources-2024] | 2026-12-03T02:39:59.010030+00:00 | 200 | 1,327 | [request](evidence/resources-2024.json); [body](evidence/resources-2024.body) |


[api-dictionary]: https://data.cms.gov/data-api/v1/dataset/2d38b6fd-f7a9-4edd-98f6-06ae3b4d1b8c/dictionary
[api-faq]: https://data.cms.gov/sites/default/files/2026-09/e5bb2f9f-313c-4943-8705-69bc21b8ec42/api-faq-1-7.txt
[cms-robots]: https://www.cms.gov/robots.txt
[csv-2024-headers]: https://data.cms.gov/sites/default/files/2026-08/373e45e5-33ec-452c-9302-a4bdbc203459/mup_dpr_ry26_p04_v20_dy24_npi.csv
[data-robots]: https://data.cms.gov/robots.txt
[data-robots-final]: https://data.cms.gov/sites/default/files/2026-12/9f019a63-c465-44f1-9d27-20d673c9e140/robots.txt
[dictionary-pdf]: https://data.cms.gov/sites/default/files/2025-04/MUP_DPR_RY25_20250401_DD_PRV_508.pdf
[history-cms-releases-prescriber-level-medicare-data-first-time]: https://www.cms.gov/newsroom/fact-sheets/cms-releases-prescriber-level-medicare-data-first-time
[history-updated-prescriber-level-medicare-data]: https://www.cms.gov/newsroom/fact-sheets/updated-prescriber-level-medicare-data
[legacy-catalog]: https://data.cms.gov/v1-1-data.json
[methodology]: https://data.cms.gov/sites/default/files/2026-05/MUP_DPR_RY26_20260421_Methodology_508.pdf
[one-provider]: https://data.cms.gov/data-api/v1/dataset/2d38b6fd-f7a9-4edd-98f6-06ae3b4d1b8c/data?size=1&column=Prscrbr_NPI%2CPrscrbr_State_Abrvtn%2CPrscrbr_Zip5%2CTot_Clms%2COpioid_Tot_Clms%2COpioid_Prscrbr_Rate
[product]: https://data.cms.gov/provider-summary-by-type-of-service/medicare-part-d-prescribers/medicare-part-d-prescribers-by-provider
[resources-2014]: https://data.cms.gov/data-api/v1/dataset-resources/f342f282-97d5-4c96-bc8a-7e8987c2e379
[resources-2016]: https://data.cms.gov/data-api/v1/dataset-resources/5ca8ef44-a61c-496b-b82a-424851316264
[resources-2017]: https://data.cms.gov/data-api/v1/dataset-resources/1233b56f-b7b2-4ee0-9d9c-94b74b7fdc79
[resources-2018]: https://data.cms.gov/data-api/v1/dataset-resources/0b4a3f5a-9cc0-4f61-a2a9-34945b85d84b
[resources-2019]: https://data.cms.gov/data-api/v1/dataset-resources/1f0bef67-2dae-460d-ac47-02866bb3a4bb
[resources-2020]: https://data.cms.gov/data-api/v1/dataset-resources/265b3d0b-495d-424c-a204-5e3b86e4e6d0
[resources-2021]: https://data.cms.gov/data-api/v1/dataset-resources/838f7a4c-0423-4370-8227-588ce9b94b93
[resources-2022]: https://data.cms.gov/data-api/v1/dataset-resources/adcdaca6-0c9c-485f-af21-1abc16104d6c
[resources-2023]: https://data.cms.gov/data-api/v1/dataset-resources/42888afe-3b85-4a61-a4ee-091f00bd62bc
[resources-2024]: https://data.cms.gov/data-api/v1/dataset-resources/2d38b6fd-f7a9-4edd-98f6-06ae3b4d1b8c
[works-current]: https://www.usa.gov/government-copyright
[works-policy]: https://www.usa.gov/government-works
[works-robots]: https://www.usa.gov/robots.txt

## Storage assessment

The eight current CSVs for data years 2017–2024 total 5,611,680,182 advertised bytes. No 2025 file was listed. The current 2014 reissue does not verify the original pre-2017 release. The largest sized file is 786,130,236 bytes. No live asset transfer was tested. Storage awaits a separate owner decision; the public API access result remains Ready. See the [evidence](../research_20261203T193537Z-9fe6a610_ea921ee0e76c/supplement.md).

If selected, publish the unchanged originals as public GitHub Release assets. Keep addresses, sizes, hashes and provenance in Git. See [Q-030](../../../QUESTIONS.md#q-030-ruled).
