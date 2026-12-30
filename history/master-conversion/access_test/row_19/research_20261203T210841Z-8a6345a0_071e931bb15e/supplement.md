# Row 19 recovery pass: SAMHSA NSDUH substate estimates

**Result: Deferred.** The new SAMHSA 2016–2018 edition page returned HTTP 403. New 2021–2023 edition and definitions leads also returned HTTP 403. No verified attachment address, applicable reuse terms, or original workbook or CSV was obtained. No owner action or credential is established. This does not establish that the data are unavailable or that reuse is forbidden.

## Recovery routes under Q-034 and owner override `288902b`

The new release lead was the [2016–2018 edition page]. The owner also identified the [2016–2018 tables report] and the [2021–2023 tables report]. The [original record] already documents HTTP 403 from both exact report addresses and the [2016–2018 definitions report]. The [metadata-history follow-up] found no alternative attachment. Those failed requests were not repeated. This pass tested the edition-index route, a 2021–2023 sibling definitions lead, and official attachment-discovery channels.

| New documentation request | Actual response |
| --- | --- |
| [2016–2018 edition page] | HTTP 403; 118 bytes of HTML. No attachment list returned. |
| [2021–2023 edition page lead] | HTTP 403; 118 bytes of HTML. The URL pattern alone does not establish that this edition exists. |
| [2021–2023 definitions report lead] | HTTP 403; 118 bytes of HTML. No region definitions returned. |
| [SAMHSA site map] and [SAMHSA data site map] | Each returned HTTP 403; 118 bytes of HTML. Neither returned a site map. |
| [SAMHSA Library search] | HTTP 403; 118 bytes of HTML. No release listing returned. |
| [HHS period-and-topic catalog search] | HTTP 200; 541,326 bytes of metadata. It returned 100 results out of 431 reported. None of the first 100 was the requested 2021–2023 substate release. A 2021–2023 race/ethnicity companion report and state prevalence comparisons are not substate estimates. |
| [HHS quoted period-and-topic catalog search] | HTTP 200; 130 bytes of metadata. It returned zero matches. A search miss does not prove that no 2021–2023 release exists. |

The [request receipts](requests.jsonl) give the exact addresses, UTC times, headers, byte counts, and SHA-256 hashes. The bodies are unchanged documentation responses under `evidence/`. These requests did not contact an API serving estimates, accept an agreement, or start a download of data or boundaries. No header test of a numerical file could run because no verified original attachment address or applicable terms were found.

## Terms and permitted automation

The captured [SAMHSA robots receipt](../research_20261203T022819Z-35c5d659_d396bbe929ef/requests.jsonl) and [SAMHSA Library robots receipt](../research_20261203T022819Z-35c5d659_d396bbe929ef/requests.jsonl) show HTTP 403. Under Q-002 these replies set no robots rule. They do not override the HTTP 403 application responses. The [HHS catalog robots evidence](../../row_12/evidence/hhs-robots.txt) gives a one-second crawl delay. The new requests used the Q-002 User-Agent and a delay of at least one second between calls. No site account, credential, CAPTCHA, or human-only download prompt appeared.

The [SAMHSA website policy lead](https://www.samhsa.gov/about-us/website-policies), [SAMHSA data terms lead](https://www.samhsa.gov/data/about-us/terms-use), and [HHS website policy lead](https://www.hhs.gov/web/policies-and-standards/hhs-web-policies/index.html) previously returned HTTP 403. The [original record] and the [SAMHSA data terms request receipt](../../row_20/research_20261203T022819Z-35c5d659_0d8801ba93bb/requests.jsonl) preserve those findings. The HHS entries say “Public - No restrictions on access”; that describes access, not permission to redistribute numerical files. The reusable metadata do not supply file-specific notices. The terms result remains unclassified. The ordinary attribution and non-endorsement override is not approval of an unseen restriction. Do not assume that the unread pages were silent.

## Coverage and next step

- The [publisher’s 2016–2018 catalog entry] documents a pooled three-year model-based estimate for 15 measures of substance use and mental illness, with 95% confidence intervals. Survey-defined substate areas are not necessarily counties. The [publisher’s 2016–2018 geography entry] documents maps, tables and additional SAS and Excel documentation, not native identifiers or boundary vintage verified from a file. No county attribution was attempted.
- The [publisher’s withdrawal notice] says the 2018–2020 estimates are no longer available because of concerns about pooling across survey modes. This pass did not request the withdrawn release or substitute state-level results. The 2021–2023 release itself, its geographic coverage and definitions, and any coverage of 2024–2025 remain unverified. The latest qualifying publication before January 2017, file-specific suppression markers, release cadence, and file sizes remain unverified. See the [original record] for earlier edition leads.
- If this row remains outside the first collection under Q-034, the first snapshot will lack this source's below-state prevalence and mental-health estimates, confidence intervals, and release-specific substate definitions. There is no verified untried direct attachment now. The next useful attempt requires a publisher-confirmed attachment or material access change. Review applicable terms before testing the smallest original table, then confirm pooled periods and native geography against the edition’s documentation. No manual handoff or new question is proposed solely because of the denials.

## Checks

`python3 -B validate_recovery.py` first failed because the earlier metadata-history log stores addresses under `address`, not `url`. The corrected run passed. All eight new documentation receipts match the saved sizes and SHA-256 hashes. Each has a recorded UTC time and URL. The largest saved response is 541,326 bytes. Both catalog counts match the saved response bodies. No URL was repeated from the two prior row 19 logs. No credential-pattern match was found by the local screen. No numerical response was tested. Full access-record and cross-source checks are for the coordinator.

[original record]: ../research_20261203T022819Z-35c5d659_d396bbe929ef/record.md
[metadata-history follow-up]: ../research_20261203T193537Z-9fe6a610_3f91a7f6ae89/supplement.md
[2016–2018 edition page]: https://www.samhsa.gov/data/data-we-collect/nsduh-national-survey-drug-use-and-health/substate-releases/2016-2018
[2016–2018 tables report]: https://www.samhsa.gov/data/report/2016-2018-nsduh-substate-region-estimates-tables
[2016–2018 definitions report]: https://www.samhsa.gov/data/report/2016-2018-nsduh-substate-region-definitions
[2021–2023 tables report]: https://www.samhsa.gov/data/report/2021-2023-nsduh-substate-region-estimates-tables
[2021–2023 edition page lead]: https://www.samhsa.gov/data/data-we-collect/nsduh-national-survey-drug-use-and-health/substate-releases/2021-2023
[2021–2023 definitions report lead]: https://www.samhsa.gov/data/report/2021-2023-nsduh-substate-region-definitions
[SAMHSA site map]: https://www.samhsa.gov/sitemap.xml
[SAMHSA data site map]: https://www.samhsa.gov/data/sitemap.xml
[SAMHSA Library search]: https://library.samhsa.gov/search?search=NSDUH%20Substate%20Region%20Estimates
[HHS period-and-topic catalog search]: https://healthdata.gov/api/catalog/v1?search_context=healthdata.gov&q=2021-2023%20NSDUH%20substate&limit=100
[HHS quoted period-and-topic catalog search]: https://healthdata.gov/api/catalog/v1?search_context=healthdata.gov&q=%222021-2023%22%20%22Substate%22&limit=250
[publisher’s 2016–2018 catalog entry]: https://healthdata.gov/d/rm7a-84gv
[publisher’s 2016–2018 geography entry]: https://healthdata.gov/d/pvqa-v9a4
[publisher’s withdrawal notice]: https://healthdata.gov/d/cv7q-ntie
