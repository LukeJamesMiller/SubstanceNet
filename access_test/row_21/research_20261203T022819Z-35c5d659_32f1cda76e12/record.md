# Row 21: DEA NFLIS-Drug public data

| Field | Finding |
|---|---|
| Row | [21](../../../protocols/candidate_sources.md). |
| Source | [DEA NFLIS-Drug public data][nflis-publications-retried]. |
| Official pages | [Publications][nflis-publications-retried], [Public DQS overview][nflis-public], [terms][nflis-terms-retried], [citation guide][nflis-citation], [FAQ][nflis-faq]. |
| Routes | Signed-out [publications search][inventory-filter] with annual ZIP downloads. [2022 ZIP][zip-2022]. The separate [registered Data Query System][nflis-public] supports custom queries of aggregates. |
| Barrier | None for ZIP transport. [Data Query System][nflis-public]: sign-in and consent to terms. Not used. |
| Terms files | [Evidence ledger](#request-evidence) includes the [NFLIS citation guide][nflis-citation], [NFLIS terms][nflis-terms-retried], [privacy statement][nflis-privacy], [DOJ policy][justice-policies], and each host’s robots reply. The [DEA policy lead][dea-policy] returned 403. |
| Terms result | Publications: other publication condition, not routine attribution. The [citation guide][nflis-citation] says “All material appearing in NFLIS publications and on the DEA’s website is in the public domain and may be reproduced or copied without permission from the DEA. However, publications may not be reproduced or distributed for a fee without the specific, written authorization of the DEA within the U.S. Department of Justice.” The [agreement][nflis-terms-retried] defines an Authorized User as “An individual granted login credentials by DEA for legitimate professional use.” It forbids “Use NFLIS data for any commercial purposes or financial gain.” and “Share NFLIS data with unauthorized third parties.” Do not use the registered route. |
| Automated access | [NFLIS robots][nflis-robots] returned 404 (no rule under Q-002). Automation of the signed-out publication downloads not addressed in the [citation guide][nflis-citation]. The [DEA robots][dea-robots] returned 403; [DOJ robots][justice-robots] returned 200. |
| Attribution wording | The [citation guide][nflis-citation] gives this format: “U.S. Drug Enforcement Administration. (Year that webpage was last updated). NFLIS-Drug public use data table title. Retrieved from the NFLIS Public Resource Library here: nflis.deadiversion.usdoj.gov/publicationsRedesign.xhtml.” Retain each table’s suggested citation. |
| Test fetch | Ready. The held 2022 public ZIP matches its original receipt. Distribute without charge, retain DEA’s citation and fee restriction, and do not use the registered system. [Q-013](../../../QUESTIONS.md#q-013-ruled). [Original ZIP](evidence/zip-2022.zip) and [request ledger](requests.json). |
| Native geography | [Public-use tables][zip-2022] report national estimates and state report counts by drug. State names, not county identifiers. Laboratory submissions, not population prevalence. County vintage not applicable. |
| Area covered | The [public-use note][zip-2022] describes 50 participating state systems. The 2022 tables include named states and DC. Complete geographic coverage per table and year, including territories, not verified. |
| Native time step | Annual [public data sets][inventory-filter]. Monthly submissions by participating laboratories are not monthly public observations. |
| First and last period | [Search results][inventory-filter] and [last page][inventory-page-two] list 2007–2022 data years, 16 entries. The most recent listed is 2022. No listed 2023–2025 edition. |
| Collection period held | [Inventory][inventory-filter]: 2017–2022 data years. The 2017 release is dated September 2018, 2018 November 2019, 2019 September 2020, 2020 November 2021, 2021 September 2022 and 2022 October 2023. The catalog also lists 2007–2016 packages with dates in 2017 or 2018. Latest release actually published before January 2017 not verified. |
| Release schedule | [Listing][inventory-filter] gives publication month and year; lag varies. Annual data years. Fixed release date not stated. |
| Revisions | [Use note][zip-2022] reserves DEA’s right to update without notice; the update date will be specified. Provisional/final labels not established. |
| History kept | [Publication search][inventory-filter] retains 16 annual packages. No inventory of superseded versions confirmed. |
| Suppression | [2022 Table 1][zip-2022] describes precision and reliability criteria. A consistent suppression rule or marker across years and tables was not verified. Do not interpret missing drugs or states as zeros. |
| Definition breaks | No comprehensive change history verified. The [2022 package][zip-2022] includes a May 2023 public-use note describing 2007–2021 and CSV. The actual package contains tables labeled 2022 in XLSX and PDF. |
| Size | [2022 ZIP][zip-2022-head] advertised 2,298,037 bytes, matching the GET. Total size for the collection period and largest file across releases not verified. |
| Rate limits | Not stated for the signed-out archive; [NFLIS robots][nflis-robots] returned 404. |
| Needs from Luke | None for the tested route. [Q-013](../../../QUESTIONS.md#q-013-ruled). [Original ZIP](evidence/zip-2022.zip) and [request ledger](requests.json). |
| Result | Ready. The held 2022 public ZIP matches its original receipt. Distribute without charge, retain DEA’s citation and fee restriction, and do not use the registered system. [Q-013](../../../QUESTIONS.md#q-013-ruled). [Original ZIP](evidence/zip-2022.zip) and [request ledger](requests.json). |

## Request evidence

The [request ledger](requests.json) records each address, UTC time, status, available headers and original or public hash. For labeled sanitized copies, it records both sizes and hashes and counts by replaced session field. The original session-bearing responses remain in account-only quarantine. Numerical data were not redacted. The ZIP was initially withheld.

| Request | UTC | Status | Saved evidence |
|---|---|---|---|
| [nflis-robots][nflis-robots] | 2026-12-03T02:39:31.866372+00:00 | 404 | [sanitized copy](evidence/nflis-robots.sanitized.body) |
| [nflis-public][nflis-public] | 2026-12-03T02:39:32.645367+00:00 | 200 | [sanitized copy](evidence/nflis-public.sanitized.body) |
| [dea-robots][dea-robots] | 2026-12-03T02:39:33.251851+00:00 | 403 | [original](evidence/dea-robots.body) |
| [justice-robots][justice-robots] | 2026-12-03T02:39:33.369705+00:00 | 200 | [original](evidence/justice-robots.body) |
| [nflis-terms][nflis-terms] | 2026-12-03T02:40:05.057453+00:00 | 200 | Initial body not retained. See subsequent sanitized response. |
| [nflis-drug][nflis-drug] | 2026-12-03T02:40:05.810815+00:00 | 200 | Initial body not retained. See subsequent sanitized response. |
| [nflis-publications][nflis-publications] | 2026-12-03T02:40:06.621921+00:00 | 200 | Initial body not retained. See subsequent sanitized response. |
| [dea-policy][dea-policy] | 2026-12-03T02:40:07.514500+00:00 | 403 | [original](evidence/dea-policy.body) |
| [justice-policies][justice-policies] | 2026-12-03T02:40:07.624111+00:00 | 200 | [original](evidence/justice-policies.body) |
| [nflis-terms-retried][nflis-terms-retried] | 2026-12-03T02:40:12.626380+00:00 | 200 | [sanitized copy](evidence/nflis-terms-retried.sanitized.body) |
| [nflis-drug-retried][nflis-drug-retried] | 2026-12-03T02:40:13.387689+00:00 | 200 | [sanitized copy](evidence/nflis-drug-retried.sanitized.body) |
| [nflis-publications-retried][nflis-publications-retried] | 2026-12-03T02:40:14.022012+00:00 | 200 | [sanitized copy](evidence/nflis-publications-retried.sanitized.body) |
| [nflis-home][nflis-home] | 2026-12-03T02:40:23.630361+00:00 | 200 | [sanitized copy](evidence/nflis-home.sanitized.body) |
| [nflis-privacy][nflis-privacy] | 2026-12-03T02:40:24.273039+00:00 | 200 | [sanitized copy](evidence/nflis-privacy.sanitized.body) |
| [nflis-faq][nflis-faq] | 2026-12-03T02:40:24.918740+00:00 | 200 | [sanitized copy](evidence/nflis-faq.sanitized.body) |
| [nflis-citation][nflis-citation] | 2026-12-03T02:40:25.582575+00:00 | 200 | [original](evidence/nflis-citation.body) |
| [inventory-form][inventory-form] | 2026-12-03T02:41:19.953960+00:00 | 200 | [sanitized copy](evidence/inventory-form.sanitized.body) |
| [inventory-filter][inventory-filter] | 2026-12-03T02:41:21.728822+00:00 | 200 | [sanitized copy](evidence/inventory-filter.sanitized.body) |
| [zip-2022-head][zip-2022-head] | 2026-12-03T02:41:44.263300+00:00 | 200 | Headers in request ledger |
| [zip-2022][zip-2022] | 2026-12-03T02:41:49.094003+00:00 | 200 | Held until Q-013; now public |
| [inventory-paging-form][inventory-paging-form] | 2026-12-03T02:42:16.880696+00:00 | 200 | [sanitized copy](evidence/inventory-paging-form.sanitized.body) |
| [inventory-paging-filter][inventory-paging-filter] | 2026-12-03T02:42:18.645568+00:00 | 200 | [sanitized copy](evidence/inventory-paging-filter.sanitized.body) |
| [inventory-page-two][inventory-page-two] | 2026-12-03T02:42:21.821859+00:00 | 200 | [sanitized copy](evidence/inventory-page-two.sanitized.body) |
| [dqs-registration-guide][dqs-registration-guide] | 2026-12-03T02:42:32.692202+00:00 | 200 | [original](evidence/dqs-registration-guide.body) |


[dea-policy]: https://www.dea.gov/website-policy
[dea-robots]: https://www.dea.gov/robots.txt
[dqs-registration-guide]: https://www.nflis.deadiversion.usdoj.gov/nflisdata/docs/2022NFLISPublicUserGuide.pdf
[inventory-filter]: https://www.nflis.deadiversion.usdoj.gov/publicationsRedesign.xhtml
[inventory-form]: https://www.nflis.deadiversion.usdoj.gov/publicationsRedesign.xhtml
[inventory-page-two]: https://www.nflis.deadiversion.usdoj.gov/publicationsRedesign.xhtml
[inventory-paging-filter]: https://www.nflis.deadiversion.usdoj.gov/publicationsRedesign.xhtml
[inventory-paging-form]: https://www.nflis.deadiversion.usdoj.gov/publicationsRedesign.xhtml
[justice-policies]: https://www.justice.gov/legalpolicies
[justice-robots]: https://www.justice.gov/robots.txt
[nflis-citation]: https://www.nflis.deadiversion.usdoj.gov/nflisdata/docs/2k17NFLISCitationsGuide.pdf
[nflis-drug]: https://www.nflis.deadiversion.usdoj.gov/drug.xhtml
[nflis-drug-retried]: https://www.nflis.deadiversion.usdoj.gov/drug.xhtml
[nflis-faq]: https://www.nflis.deadiversion.usdoj.gov/faq.xhtml
[nflis-home]: https://www.nflis.deadiversion.usdoj.gov/home.xhtml
[nflis-privacy]: https://www.nflis.deadiversion.usdoj.gov/privacy-statement.xhtml
[nflis-public]: https://www.nflis.deadiversion.usdoj.gov/publicDQSinfo.xhtml
[nflis-publications]: https://www.nflis.deadiversion.usdoj.gov/publicationsRedesign.xhtml
[nflis-publications-retried]: https://www.nflis.deadiversion.usdoj.gov/publicationsRedesign.xhtml
[nflis-robots]: https://www.nflis.deadiversion.usdoj.gov/robots.txt
[nflis-terms]: https://www.nflis.deadiversion.usdoj.gov/terms-of-use.xhtml
[nflis-terms-retried]: https://www.nflis.deadiversion.usdoj.gov/terms-of-use.xhtml
[zip-2022]: https://www.nflis.deadiversion.usdoj.gov/nflisdata/docs/publications/2022%20Public%20Data.zip
[zip-2022-head]: https://www.nflis.deadiversion.usdoj.gov/nflisdata/docs/publications/2022%20Public%20Data.zip
