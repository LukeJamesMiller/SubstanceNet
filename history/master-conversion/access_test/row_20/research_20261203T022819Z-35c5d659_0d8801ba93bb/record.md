# Row 20: SAMHSA Treatment Episode Data Set, admissions

**Deferred.** SAMHSA documents annual state-level treatment admissions and a later report with admissions by primary substance and geography. Its report and study landing pages returned HTTP 403. HHS supplied official metadata, not numerical tables or public-use microdata. Metropolitan-area coverage was not verified. No owner action is established.

| Field | Finding |
|---|---|
| Row | [20](../../../protocols/candidate_sources.md). |
| Source | SAMHSA Treatment Episode Data Set, admissions. The [TEDS-A study catalog entry][hhs-study] identifies an admission as the unit, not a person. The [2017 report catalog entry][hhs-2017] says the series does not include all substance use treatment, and that repeat admissions count as separate episodes. This record covers admissions only, including admission tables within combined reports; it does not test discharge records. |
| Official pages | [SAMHSA series index][series], [2022 annual report][report], [2021 detailed tables][tables], and the [SAMHDA study][study] and its [current destination][moved-study]. [HHS catalog][catalog], [broader catalog search][long-catalog], [metro catalog search][metro-query], and [archive profile][archive] supplied or tested supporting metadata. Also checked the [Research Library search][library], [datafiles index lead][puf], and [2023 annual report lead][report-2023]. Every new address and request time is in the [request log](requests.jsonl). |
| Routes | (1) Published report and table files linked from the [series index][series], [2022 report][report] and [2021 detailed tables][tables]. Attachment addresses, formats and direct file availability were not verified. (2) SAMHDA public-use study files via the legacy [TEDS-A study page][study]. The legacy address redirected through `www.datafiles.samhsa.gov` to the [current study address][moved-study]. That address and the [datafiles index lead][puf] returned HTTP 403. No current download address was verified. (3) The [HHS catalog][catalog] is a metadata API. The [2022 report archive profile][archive] has update dates, row and column changes, metadata and archive-link columns, not treatment observations. No numerical API, web form or manual-only route was identified. |
| Barrier | No key, sign-in, consent screen, signed agreement, payment or manual requirement was observed. The [HHS catalog][catalog] declares public access. The technical barrier is HTTP 403 on the [SAMHSA report][report], [tables][tables], [study][moved-study] and [series index][series]. The [Research Library search][library] also returned HTTP 403. The barrier at the actual file download is not stated because no file link was verified. |
| Terms files | The [product terms lead][terms] returned HTTP 403 at `2026-12-03T02:49:22.335666+00:00`. The [Research Library about page][library-about] returned HTTP 403 at `2026-12-03T02:49:53.635009+00:00` ([request log](requests.jsonl)). Both denial bodies have SHA-256 `58bf2215b395dcac74c009aa98701854e43cbe54a1cd3a95fee6a647ca9910d4` ([product](evidence/terms-data.html), [library](evidence/library-terms.html)). No product license statement was verified. Saved [HHS catalog evidence](evidence/teds-short.json) from [this URL][catalog] at `2026-12-03T02:49:21.049148+00:00` has SHA-256 `bb9dcfdc8d1886fffe04b9c298447691f25609338d5566fe420f5c5e8e2faf9d`. Reused applicable SAMHSA and HHS robots and policy attempts with original UTC, addresses and hashes in the [row 19 log][prior-log] and [HHS robots log][hhs-robot-log]; see route details below. |
| Terms result | Not classified. The [HHS report catalog][hhs-2022] says “Public - No restrictions on access”; the [study catalog][hhs-study] marks public access. These statements describe access rather than redistribution. The returned entries were silent on reuse. The [product terms lead][terms], [SAMHSA policy lead][agency-policy] and [HHS policy page][hhs-policy] were unreadable. Do not characterize unread pages as silent. |
| Automated access | [SAMHSA robots][agency-robots] and the legacy robots redirect destination `/data/robots.txt` returned HTTP 403 in the [row 19 log][prior-log]. The [bare SAMHDA robots][legacy-bare-robots] and [www SAMHDA robots][legacy-robots] returned HTTP 301 in this run. The latter points to the already-tested `/data/robots.txt`. [Research Library robots][library-robots] returned HTTP 403. These denials set no robots rule under Q-002, but do not authorize bypassing application-level HTTP 403. [HHS catalog robots][hhs-robots] says “Crawl-delay: 1”; its disallows do not cover the tested API paths. No other automated-access terms were readable. |
| Attribution wording | Not stated in the [HHS report or study entries][catalog]. Citation wording on the [SAMHSA report][report] and [study][moved-study] was not readable. Ordinary source citation and non-endorsement are authorized. |
| Test fetch | None. Product terms and a direct file URL were not established. The [2022 report][report] returned HTTP 403 with 118 bytes of HTML at `2026-12-03T02:49:23.478041+00:00` ([saved denial](evidence/latest-confirmed-report.html)). The [2021 tables][tables] returned HTTP 403 with 118 bytes of HTML at `2026-12-03T02:50:10.960076+00:00` ([saved denial](evidence/teds-detailed-2021.html)). The [current study landing page][moved-study] returned HTTP 403 with 118 bytes of HTML at `2026-12-03T02:50:19.129289+00:00` ([saved denial](evidence/legacy-2004-current.html)). These are documentation requests, not test fetches of the data. No numeric or microdata response was requested. |
| Native geography | State or reporting jurisdiction for annual aggregates, as documented in the [2017–2020 report catalog entries][catalog]. The agency describes [2021][hhs-2021] and [2022][hhs-2022] tables by geographic distribution of the top six primary substances. This does not verify a metro field or its availability by year. The [metro-specific HHS query][metro-query] returned zero matches. State identifiers, any metro identifier or Census boundary vintage, facility versus residence assignment, and county definitions are not stated in the material retrieved. No county attribution was applied. |
| Area covered | The [2021 detailed tables metadata][hhs-tables] describes the United States, District of Columbia and Puerto Rico. That description is not a guarantee of a complete panel. The [2015 state report metadata][hhs-2015] reports 45 states, the District of Columbia and Puerto Rico; Georgia, Kansas, Oregon, Pennsylvania and South Carolina did not report sufficient 2015 admissions for that report. Reporting coverage by jurisdiction in 2017–2025 and coverage of other territories are not verified in the [edition metadata][catalog]. |
| Native time step | Annual calendar-year admission episodes, per the [TEDS-A study metadata][hhs-study] and the [2017 report metadata][hhs-2017]. The latter explicitly distinguishes repeat episodes and describes annual trends. |
| First and last period | The [TEDS-A study metadata][hhs-study] names 1992 as the first admissions year. The latest period confirmed by this catalog search is 2022, in the [2022 report metadata][hhs-2022]. The [2023 report path][report-2023] was a lead and returned HTTP 403. Neither that denial nor the [catalog inventory][catalog] proves 2022 is the latest published year. |
| Collection period held | Annual editions documented, not downloaded: [2017][hhs-2017], [2018][hhs-2018], [2019][hhs-2019], [2020][hhs-2020], [2021][hhs-2021] with [detailed tables][hhs-tables], and [2022][hhs-2022]. The 2022 report also describes annual trends for 2018–2022. The 2020 catalog entry labels its edition 2020 and also says “trend data from 2010 to 2021.” Do not treat that line as additional coverage without the tables. Edition dates, actual numerical coverage for each state and metro, and full set of in-period releases are unverified. No release for 2023–2025 was verified in the [catalog][catalog]. The [2016 report][hhs-2016] used records processed through March 16, 2018, so it is not a release dated before January 2017. The [focused catalog][catalog] lists eight older SAMHDA editions (1993, 1994, 2004, 2005, 2006, 2009, 2010, and 2011) with `Common-Core_Issued` 2016-05-23. That date is a metadata lead, not proof of the latest pre-2017 release. The [2014][hhs-2014] and [2015][hhs-2015] state reports are other historical leads; do not use HHS harvest timestamps as original dates. |
| Release schedule | Annual reports, per the [catalog entries][catalog]. Processing cutoffs are November 21, 2018 for [2017][hhs-2017], November 18, 2019 for [2018][hhs-2018], November 3, 2020 for [2019][hhs-2019], November 22, 2021 for [2020][hhs-2020], October 18, 2022 for [2021][hhs-2021], and October 17, 2023 for [2022][hhs-2022]. These are processing dates, not publication dates. Actual publication lag and an announced schedule are not stated in the readable material. |
| Revisions | Provisional or final labels and numerical revision policy are not stated in the [readable catalog entries][catalog]. Two metadata update dates in the [HHS archive profile][archive] do not establish revised numerical estimates. Overlapping historic report trends are not treated as the same release. |
| History kept | The [HHS catalog][catalog] preserves old edition listings. The old [SAMHDA study link][study] redirects to SAMHSA's data site. Neither that redirect nor the [archive profile][archive] verifies retention of numerical files. |
| Suppression | Not stated in the [2021 table metadata][hhs-tables] or [2022 report metadata][hhs-2022]. The [2015 state metadata][hhs-2015] documents exclusions for insufficient reporting, not a rule for small cells. No markers or thresholds were verified. |
| Definition breaks | The [2017 metadata][hhs-2017] describes a treatment episode and the reporting frame, and [2021][hhs-2021] and [2022][hhs-2022] advertise a top-six primary-substance breakdown. The readable entries do not establish continuity of categories, state reporting rules, or disclosure treatment. No in-period break was verified; check annual methods and codebooks before comparing years, including 2020. |
| Size | Total collection size and largest single file are not stated in the [catalog][catalog]. The [request log](requests.jsonl) records metadata and denial sizes. These do not estimate the size of the data. No file HEAD was possible without an identified attachment. |
| Rate limits | SAMHSA request limits are not stated in readable material. The [HHS catalog robots file][hhs-robots] specifies “Crawl-delay: 1”. Requests were bounded and serialized. |
| Needs from Luke | None established. No environment variable, account or agreement requested. The HTTP 403 denials from the [report][report] and [study][moved-study] are technical failures, not evidence that the source requires a person, credentials or an owner decision. |
| Result | **Deferred.** The official report and migrated study landing pages returned HTTP 403; no numerical route or terms finding was established. On changed access or discovery of an official attachment or codebook, verify product terms before a smallest-file or header test. Then check year-specific state/metro geography, publication dates, suppression, historical vintage retention, and file sizes. See [SAMHSA report][report]. |

## Terms and provenance details

- [Row 19 SAMHSA robots evidence][prior-robot] from [robots.txt][agency-robots], `2026-12-03T02:39:23.748079+00:00`, and [SAMHSA policy denial][prior-policy] from [policy lead][agency-policy], `2026-12-03T02:39:29.153285+00:00`, both have SHA-256 `58bf2215b395dcac74c009aa98701854e43cbe54a1cd3a95fee6a647ca9910d4`. They are host-wide evidence, not evidence of a TEDS-specific license.
- [Row 19 HHS policy denial][prior-hhs-policy] from [HHS policy][hhs-policy], `2026-12-03T02:39:46.127338+00:00`, has SHA-256 `b272ff14e15430c8a60d1b5d190cc51bdcbf42510549162fb4465e69729add4a`.
- [Row 12 HHS catalog robots evidence][hhs-robot-file] from [healthdata.gov/robots.txt][hhs-robots], `2026-12-03T01:06:01+00:00`, has SHA-256 `89abbe87b9ce8754a6cc60266c07569fe2a108aadf0be29af6fbcd90ee31c8e0`. Its scope covers the HHS catalog host, not SAMHSA or SAMHDA.
- [Row 19 `/data/robots.txt` denial][prior-target] from [this address][legacy-target], `2026-12-03T02:40:15.770139+00:00`, has SHA-256 `58bf2215b395dcac74c009aa98701854e43cbe54a1cd3a95fee6a647ca9910d4`. The new [bare](evidence/bare-samhda-robots.txt) and [www](evidence/samhda-robots.txt) SAMHDA robots redirect bodies have SHA-256 `34ccdc351dc93dbf30a8630521968421091e3ed19c31a16e32c2eabb55c6a73a`. Their exact URLs and request times are in the [request log](requests.jsonl), along with the [Research Library robots denial](evidence/library-robots.txt).
- The [focused HHS catalog query][catalog] returned all 114 hits it reported. The [broader phrase query][long-catalog] returned only the first 250 of 2,345 hits. These searches are not authoritative release inventories. No substitute dataset or unofficial mirror was used.

## Local checks

`python3 -B validate.py` passed. The record has all 24 nonempty fields and its local links resolve. All 18 saved documentation and metadata responses have addresses and UTC times. Their lengths and SHA-256 hashes match the request log. The largest saved body is 1,489,508 bytes. The validator checked the redirects and denials, catalog result counts, seven annual report labels, and metadata archive fields. All 22 importable artifacts passed the local credential-pattern screen, including Mapbox patterns. No numerical test file was saved. These checks do not establish redistribution terms, metro geography, or numerical coverage. Cross-source checks remain for the coordinator.

[catalog]: https://healthdata.gov/api/catalog/v1?search_context=healthdata.gov&q=TEDS&limit=250
[long-catalog]: https://healthdata.gov/api/catalog/v1?search_context=healthdata.gov&q=Treatment%20Episode%20Data%20Set&limit=250
[metro-query]: https://healthdata.gov/api/catalog/v1?search_context=healthdata.gov&q=TEDS%20metropolitan&limit=100
[archive]: https://healthdata.gov/api/views/rjf5-hf6f.json
[hhs-study]: https://healthdata.gov/d/a8q5-8qe6
[hhs-2014]: https://healthdata.gov/d/2q4e-8849
[hhs-2015]: https://healthdata.gov/d/ketb-cijv
[hhs-2016]: https://healthdata.gov/d/j5yp-8d4c
[hhs-2017]: https://healthdata.gov/d/8sc2-zngt
[hhs-2018]: https://healthdata.gov/d/atxd-669z
[hhs-2019]: https://healthdata.gov/d/n7fy-qrjg
[hhs-2020]: https://healthdata.gov/d/7pdz-5es7
[hhs-2021]: https://healthdata.gov/d/gsvn-yyy3
[hhs-tables]: https://healthdata.gov/d/fr5x-k794
[hhs-2022]: https://healthdata.gov/d/jqdg-y95v
[hhs-policy]: https://www.hhs.gov/web/policies-and-standards/hhs-web-policies/index.html
[hhs-robots]: https://healthdata.gov/robots.txt
[hhs-robot-file]: ../../row_12/evidence/hhs-robots.txt
[hhs-robot-log]: ../../row_12/requests/hhs-robots.json
[agency-robots]: https://www.samhsa.gov/robots.txt
[agency-policy]: https://www.samhsa.gov/about-us/website-policies
[prior-log]: ../../row_19/research_20261203T022819Z-35c5d659_d396bbe929ef/requests.jsonl
[prior-robot]: ../../row_19/research_20261203T022819Z-35c5d659_d396bbe929ef/evidence/robots.txt
[prior-policy]: ../../row_19/research_20261203T022819Z-35c5d659_d396bbe929ef/evidence/policies.html
[prior-hhs-policy]: ../../row_19/research_20261203T022819Z-35c5d659_d396bbe929ef/evidence/hhs-policy.html
[prior-target]: ../../row_19/research_20261203T022819Z-35c5d659_d396bbe929ef/evidence/gov-dat-robots.txt
[legacy-robots]: https://www.datafiles.samhsa.gov/robots.txt
[legacy-bare-robots]: https://datafiles.samhsa.gov/robots.txt
[legacy-target]: https://www.samhsa.gov:443/data/robots.txt
[study]: https://datafiles.samhsa.gov/study/treatment-episode-data-set-admissions-teds-2004-nid13579
[moved-study]: https://www.samhsa.gov:443/data/study/treatment-episode-data-set-admissions-teds-2004-nid13579
[library]: https://library.samhsa.gov/search?search=Treatment%20Episode%20Data%20Set
[library-about]: https://library.samhsa.gov/about
[library-robots]: https://library.samhsa.gov/robots.txt
[series]: https://www.samhsa.gov/data/data-we-collect/teds-treatment-episode-data-set
[puf]: https://www.samhsa.gov/data/data-we-collect/teds-treatment-episode-data-set/datafiles
[terms]: https://www.samhsa.gov/data/about-us/terms-use
[report]: https://www.samhsa.gov/data/report/2022-teds-annual-report
[report-2023]: https://www.samhsa.gov/data/report/2023-teds-annual-report
[tables]: https://www.samhsa.gov/data/report/2021-teds-detailed-tables

## Catalog history check

The two HHS catalog changes for the 2022 admissions report point to the same SAMHSA landing page that returned HTTP 403. Neither supplies an attachment or product reuse terms. No data request ran. Check applicable terms and the smallest file when a new official attachment or a material change in access is verified. See the [request and verification](../research_20261203T193537Z-9fe6a610_ba9b22f4d79d/supplement.md).

### Q-034 recovery pass

Deferred. The 2022 detailed tables and year-specific admissions interface returned HTTP 403. Four HHS metadata replies established neither a permitted attachment nor redistribution terms. Annual state and any published metro admissions counts by primary substance will be absent from the first collection. Wait for an official aggregate attachment with applicable terms or materially changed access. [Request evidence](../research_20261203T210841Z-8a6345a0_2f4ec2a2f2da/supplement.md).

## Owner handoff recovery

[Handoff evidence](../research_20261204T135333Z-0ab42e79_6a749fc0816c/record.md). Three SAMHSA documentation requests returned HTTP 403. The two listed TEDS-A episode packages do not establish access to published admissions aggregates. Obtain applicable terms and a permitted published state or metro aggregate file; do not reconstruct counts from episodes. Result: Deferred.
