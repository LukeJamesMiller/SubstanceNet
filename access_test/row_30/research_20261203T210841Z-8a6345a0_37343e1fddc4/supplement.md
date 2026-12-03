# Row 30: SAMHSA treatment facility listings — Q-034 recovery

**Deferred.** The [owner-supplied migrated 2024 N-SUMHSS directory page][migrated] returned HTTP 403 before it exposed an Excel attachment or a reuse notice. The first collection will lack this source’s annual historical facility addresses and service listings. No verified next file request is available. Wait for a publisher-confirmed original attachment and applicable notices, or materially changed access. This is a technical and documentation gap, not a permanent rejection. No owner handoff or new ruling is required on the current evidence.

## New route and applicable terms

The new address sits under the National Substance Use and Mental Health Services Survey series. It differs from the [2024 SAMHSA report page][legacy], which returned HTTP 403 in the earlier test and was not retried. The [probe](probe.py) sent one GET to the migrated page at `2026-12-03T21:15:38.402827+00:00` with the Q-002 User-Agent. It returned 118 bytes of HTML headed “403 Forbidden.” No redirect, sign-in, payment, credential, or agreement occurred. See the [receipt](requests.jsonl) and [original denial](evidence/directory-2024-migrated.body). The denial has SHA-256 `58bf2215b395dcac74c009aa98701854e43cbe54a1cd3a95fee6a647ca9910d4`.

The retained [SAMHSA robots request](../../row_19/research_20261203T022819Z-35c5d659_d396bbe929ef/requests.jsonl) at [the same host's robots address][robots] returned HTTP 403 on `2026-12-03T02:39:23.748079+00:00`. Under Q-002, that response sets no robots rule. It does not override the edition page denial. The [SAMHSA website policy][policy] also previously returned HTTP 403. The [base access record](../research_20261203T022819Z-35c5d659_9645a24ca7ae/record.md) links the prior receipts. The [HHS catalog profile][profile] says “Public - No restrictions on access”; this is not a reuse statement. The [catalog history check](../research_20261203T193537Z-9fe6a610_77fc8dbccffc/supplement.md) establishes neither an attachment nor publication terms. Ordinary citation and non-endorsement are approved. Applicable annual workbook reuse terms remain unclassified. No annual workbook header or data request ran. The access controls and license on the current locator were not assumed to apply to the historical files.

## Edition inventory from retained HHS catalog documentation

Each linked catalog entry identifies an edition. The survey year is taken from that entry's description, not calculated from the title. The catalog harvest and revision timestamps do not establish original release dates. In particular, the 2016 entries are candidates for the preceding release, not verified by release date.

| Edition label | Substance use treatment facility directory and underlying survey | Parallel mental health treatment facility directory and underlying survey |
|---|---|---|
| 2016 | [Programs](https://healthdata.gov/d/wtri-ceqa), 2015 NSSATS as labeled; [Facilities](https://healthdata.gov/d/mbah-sf2h), 2015 N-SSATS. | [Facilities](https://healthdata.gov/d/8c5r-et7h), 2015 N-MHSS. |
| 2017 | [Facilities](https://healthdata.gov/d/imky-7e98), 2016 N-SSATS. | [Facilities](https://healthdata.gov/d/8pqk-7wt7), 2016 N-MHSS. |
| 2018 | [Facilities](https://healthdata.gov/d/3uqn-u879), 2017 N-SSATS. | [Facilities](https://healthdata.gov/d/mxmm-vz2c), survey year not stated. |
| 2019 | [Facilities](https://healthdata.gov/d/stvm-9k3q), 2018 N-SSATS. | [Facilities](https://healthdata.gov/d/mj9n-24tu), 2018 N-MHSS. |
| 2020 | [Facilities](https://healthdata.gov/d/gcih-8ja6), 2019 N-SSATS. | [Facilities](https://healthdata.gov/d/sbxr-dd7f), 2019 N-MHSS. |
| 2021 | [Facilities](https://healthdata.gov/d/b57x-hkvq), 2020 N-SSATS. | [Facilities](https://healthdata.gov/d/9uyx-aqen), 2020 N-MHSS. |
| 2022 | [Facilities](https://healthdata.gov/d/fyvz-fdsf), 2021 N-SUMHSS. | [Facilities](https://healthdata.gov/d/vyhi-q9v4), 2021 N-SUMHSS. |
| 2023 | [Facilities](https://healthdata.gov/d/j5g5-ydt3), 2022 N-SUMHSS. | [Facilities](https://healthdata.gov/d/e2vu-6y6k), 2022 N-SUMHSS. |
| 2024 | [Facilities][profile], 2023 N-SUMHSS. | [Facilities](https://healthdata.gov/d/xy4t-vs86), 2023 N-SUMHSS. |
| 2025 | Not verified in the [HHS 2025 directory search][catalog-2025]. | Not verified in the [HHS 2025 directory search][catalog-2025]. |

N-SSATS is the National Survey of Substance Abuse Treatment Services. N-MHSS is the National Mental Health Services Survey. N-SUMHSS is the National Substance Use and Mental Health Services Survey. The 2022 editions reflect the transition to N-SUMHSS; the implications for coverage and service-code comparability remain unverified. An October publication schedule is not established.

The [2024 substance use directory profile][profile] describes facility-reported service codes, with a separate code-key tab in Excel. It describes listings arranged by state, city, and facility name. It limits inclusion to survey respondents approved by state substance use agencies. Workbook address columns, actual jurisdictions, individual facility locations, the exact service definitions, revision history, markers and file sizes could not be validated without the original. No current locator or aggregate survey report was substituted.

## Checks

`python3 -B validate.py` passed. It verified the new address against prior row-30 receipts, the User-Agent, UTC timestamp, status, response size, SHA-256 and credential-pattern screen. The single saved response is 118 bytes. The offline catalog check verified 19 edition entries and checked the complete retained search results with 68 and 56 entries. Neither result set contains a directory title labeled 2025. That is not proof that an edition was never published. No data-response or workbook checks could run. The next test, on new evidence only, is to check the original attachment’s host rules, reuse terms and size, then obtain either the smallest permitted whole file or headers for a file over 10 MB.

[migrated]: https://www.samhsa.gov/data/data-we-collect/n-sumhss-national-substance-use-and-mental-health-services-survey/national-directories/2024
[legacy]: https://www.samhsa.gov/data/report/2024-national-directory-drug-and-alcohol-use-treatment
[robots]: https://www.samhsa.gov/robots.txt
[policy]: https://www.samhsa.gov/about/laws-regulations-policies/website
[profile]: https://healthdata.gov/d/4p2u-z9ym
[catalog-2025]: https://healthdata.gov/api/catalog/v1?search_context=healthdata.gov&q=%222025%20National%20Directory%22&limit=100
