# Row 19: SAMHSA NSDUH substate estimates

**Deferred.** SAMHSA's release index and three catalog-confirmed 2016–2018 report pages returned HTTP 403 from the droplet. Official HHS catalog metadata identify SAMHSA's numerical tables and geography products, but do not return the files. No owner action is established. Retry only when there is a newly verified official file URL, an official publication page on another host, or changed access to SAMHSA's index. Resolve the terms, then test the smallest released substate table and check the edition-specific definitions and shape files.

| Field | Finding |
|---|---|
| Row | [19](../../../protocols/candidate_sources.md). |
| Source | [SAMHSA NSDUH substate estimates][index]. The [2016–2018 overview][overview] describes model-based small-area prevalence estimates for 15 substance-use and mental-health measures, not direct county estimates. The [table description][hhs-tables] identifies 95% confidence intervals and age-specific populations. |
| Official pages | [SAMHSA release index][index]; [2016–2018 tables][tables], [region definitions][definitions], and [shapefile][shapes]; [SAMHSA website policies lead][policy]; [HHS website policies][hhs-policy]. The [HHS catalog][catalog] contains SAMHSA-published metadata, including the [2016–2018 overview][overview] and [2018–2020 withdrawal notice][withdrawal]. [Request log](requests.jsonl) lists the exact addresses, UTC request times, statuses, and body hashes of all 24 probes. |
| Routes | Published tabular files through the [SAMHSA tables report][tables]. Geographic reference files through the [SAMHSA definitions report][definitions] (PDF and HTML maps/tables; additional SAS and Excel documentation per the [HHS catalog entry][hhs-definitions]) and the [SAMHSA shapefile report][shapes] (GIS geometry, prevalence rates, map classifications, and legend bounds per the [HHS catalog entry][hhs-shapes]). Exact attachment URLs and availability not verified. The [HHS tables record][hhs-tables] is a link to the original, not a numerical API. HHS archive profiles for the [tables][archive-tables], [definitions][archive-definitions], and [shapes][archive-shapes] describe metadata tracking; they supplied no attachment address or substate values. No separate estimates API, web form, or manual-only route identified in the [catalog][catalog]. |
| Barrier | None stated for the official files in the [HHS catalog][catalog]; it lists public access. Technical barrier: [SAMHSA's release index][index], [tables][tables], [definitions][definitions], and [shapefile][shapes] GETs all returned 403. No account, key, payment, agreement prompt, CAPTCHA, or manual-only requirement observed. There is no passing route. |
| Terms files | [SAMHSA robots denial](evidence/robots.txt) at [robots.txt][robots], 2026-12-03 02:39:23.748079 UTC, SHA-256 `58bf2215b395dcac74c009aa98701854e43cbe54a1cd3a95fee6a647ca9910d4`. [SAMHSA policy lead denial](evidence/policies.html) at [policy][policy], 02:39:29.153285 UTC, same date and SHA-256. [HHS policies denial](evidence/hhs-policy.html) at [HHS policy][hhs-policy], 02:39:46.127338 UTC on the same date. The [request log](requests.jsonl) includes its hash and the other robots outcomes. No product license statement was found. The [saved HHS catalog response](evidence/catalog-substate.json) records SAMHSA's access-rights statement; its [address][catalog], time and hash are in the [request log](requests.jsonl). |
| Terms result | Not classified. The [HHS catalog][catalog] gives “Public - No restrictions on access” for the tables, definitions and shapefile. This describes access, not redistribution. The returned catalog entries were silent on reuse; the [policy lead][policy] and [HHS policy][hhs-policy] were unreadable. Do not characterize unread pages as silent or infer a product license. |
| Automated access | [SAMHSA robots][robots] returned HTTP 403, which sets no robots rule under Q-002; this does not negate separate application-level HTTP 403 replies. SAMHSA website terms on automated access not stated in readable material. [HHS data portal robots evidence](../../row_12/evidence/hhs-robots.txt) from [healthdata.gov][hhs-robots] ([earlier request, UTC and SHA-256](../../row_12/requests/hhs-robots.json)) says “Crawl-delay: 1”; its disallow rules do not address the tested catalog and metadata API paths. [Data.gov catalog robots](evidence/catalog-robots.txt) says “Crawl-Delay: 10”. No redirects into a new data route were followed. |
| Attribution wording | Not stated in the [HHS catalog entries][catalog]. No citation wording verified in the unread [SAMHSA tables report][tables]. Ordinary citation and non-endorsement conditions are already owner-approved. |
| Test fetch | None. The terms and direct file address were not established. The [2016–2018 table report][tables] GET at `2026-12-03T02:40:32.859868+00:00` returned 403, 118 bytes of HTML ([saved denial](evidence/tables-2016-2018.html)). The [region definitions][definitions] and [shapefile][shapes] GETs likewise returned 403 with 118 bytes each. The [2021–2023 report-path lead][latest-lead] was inferred from the older URL and returned HTTP 403, 118 bytes of HTML, at `2026-12-03T02:40:41.994804+00:00` ([saved denial](evidence/candidate-2021-2023.html)); it was not found in the catalog. No numerical response or boundary file was saved. |
| Native geography | Survey-defined substate regions; the [2016–2018 overview][overview] describes using county and census block group/tract-level inputs for small-area estimation. The [edition-specific definitions][hhs-definitions] and [polygon product][hhs-shapes] are separate from the estimates. Region identifier scheme, Census vintage, exact parent membership, and changes in boundary definitions between editions are not verified. Do not treat the underlying inputs as proof that every region equals a county or that tract splits are absent. No county join was made. |
| Area covered | The [2014–2016 definitions entry][earlier-definitions] states “each state and the District of Columbia.” The [2008–2010 entry][old-definitions] explicitly says 50 states and the District of Columbia. The accessible [2016–2018 entries][catalog] do not enumerate jurisdiction-level coverage for this edition. Territorial coverage and total substate counts not stated in the examined 2016–2018 material. |
| Native time step | Pooled three-year survey estimates, e.g., combined 2016, 2017 and 2018 in the [overview][overview]. Not individual year estimates or monthly observations. |
| First and last period | Earliest period attested in the [returned metadata][catalog] is 2002–2004, in a [published comparison][old-comparison], not verified as the first-ever release. Latest numerical period attested in the metadata is 2016–2018. SAMHSA's [2018–2020 catalog notice][withdrawal] says the estimates are no longer available. The [unconfirmed 2021–2023 lead][latest-lead] is not evidence of a release or its absence. |
| Collection period held | [2016–2018][hhs-tables] includes 2017 and 2018 in one pool that also uses 2016. The [2014–2016 tables entry][earlier-tables] describes that earlier three-year pool; it precedes 2016–2018 by survey period, but catalog ingestion in 2025 does not prove the original publication date. The latest release dated before January 2017 is not verified; [2012–2014][earlier-overview] is another preceding period lead. The [2018–2020 pool][withdrawal] is unavailable in the publisher's catalog notice. Consequently, 2019–2020 are unrepresented in the verified available-edition inventory; no numerical substate release covering 2021–2025 was verified in the [catalog][catalog] or the [2021–2023 test][latest-lead]. The catalog's lack of a title is not proof of no coverage. |
| Release schedule | The [catalog][catalog] documents several overlapping three-year periods with endpoints two years apart through 2018. A formal cadence, exact publication dates, and lag after the final survey year are not stated in the accessible source material. HHS catalog created/updated times are not original release dates. |
| Revisions | Provisional or final labels and numerical revision policy not stated in the [HHS tables entry][hhs-tables]. The [HHS tables archive profile][archive-tables] documents updates to metadata, not proof of revised estimates. The [publisher's 2018–2020 notice][withdrawal] says the estimates are no longer available. |
| History kept | The [HHS catalog][catalog] retains older edition entries; the inaccessible [SAMHSA index][index] prevents checking historical file retention. The [2018–2020 notice][withdrawal] documents nonavailability of one period. The HHS archive metadata profiles do not prove retention of numeric files. |
| Suppression | Not stated in the readable [table entry][hhs-tables] or [methods entry][methodology]. No table footnotes or suppression markers verified. |
| Definition breaks | SAMHSA's [2018–2020 notice][withdrawal] documents a COVID-19 survey-mode break: all responses in 2020 Q1 came from in-person interviews; most in Q4 were online. Later analysis undermined the assumption that the mode effect was similar across groups. SAMHSA says pooling these years could mislead. Edition-specific measure and geography changes remain unverified in the [definitions][definitions] and [tables][tables]. |
| Size | Collection-period total and largest file not stated in the [catalog][catalog]. Sizes in the [request log](requests.jsonl) are metadata or denial bodies, not product file sizes. |
| Rate limits | SAMHSA numerical rate limits not stated in readable material. The [HHS data portal robots file][hhs-robots] specifies a one-second crawl delay. [Data.gov's catalog robots file](evidence/catalog-robots.txt) specifies ten seconds. |
| Needs from Luke | None established. No credentials or environment variables requested. Do not request a manual copy or special permission solely because the [website and policy lead][policy] returned HTTP 403. |
| Result | **Deferred.** Technical failure: documented SAMHSA pages returned HTTP 403. HHS catalog responses contained leads and release descriptions, not data files. Next action: seek a newly verified official publication or direct attachment link, or recheck on changed access conditions. Establish reuse and automation terms before a small numeric test. Confirm actual release dates and availability, especially the pre-2017 release and the 2021–2023 lead. See the [release index][index] and [request log](requests.jsonl). |

## Additional technical outcomes

The [request log](requests.jsonl) records Data.gov’s legacy-path catalog query (404) and the catalog search redirect (301 to `/`). Search.gov's [SAMHSA affiliate query][search] returned an empty 202. The Research Library and bare SAMHSA hosts returned 403 for robots requests. The old datafiles robots endpoint redirected to `www.samhsa.gov/data/robots.txt`, which returned 403. The separate `data.samhsa.gov` robots request failed DNS, blocking that host under Q-002. None yielded another official data route. The [expanded HHS query][catalog] returned all 217 hits reported for that query. Its absence of a 2021–2023 substate entry does not establish that the agency never issued one.

## Local checks

`python3 -B validate.py` passed. All 24 fields are nonempty. Inline local links resolve. All 24 request records have addresses and UTC times. All 23 saved bodies match their recorded sizes and SHA-256 hashes; the uncaptured DNS failure is logged. The largest saved body is 1,178,791 bytes. No credential-pattern match was found by the local screen. The expanded catalog returned all 217 hits it reported; five cited edition leads were validated as link records. The first shell invocation failed because `python` is not installed; the successful runs used `python3`. No numerical response or boundary payload was tested. Cross-source inventory and publication checks are for the coordinator.

[index]: https://www.samhsa.gov/data/data-we-collect/nsduh-national-survey-drug-use-and-health/substate-releases
[robots]: https://www.samhsa.gov/robots.txt
[policy]: https://www.samhsa.gov/about-us/website-policies
[hhs-policy]: https://www.hhs.gov/web/policies-and-standards/hhs-web-policies/index.html
[hhs-robots]: https://healthdata.gov/robots.txt
[catalog]: https://healthdata.gov/api/catalog/v1?search_context=healthdata.gov&q=NSDUH%20substate&limit=250
[tables]: https://www.samhsa.gov/data/report/2016-2018-nsduh-substate-region-estimates-tables
[definitions]: https://www.samhsa.gov/data/report/2016-2018-nsduh-substate-region-definitions
[shapes]: https://www.samhsa.gov/data/report/2016-2018-nsduh-substate-region-shapefile
[latest-lead]: https://www.samhsa.gov/data/report/2021-2023-nsduh-substate-region-estimates-tables
[hhs-tables]: https://healthdata.gov/d/rm7a-84gv
[hhs-definitions]: https://healthdata.gov/d/pvqa-v9a4
[hhs-shapes]: https://healthdata.gov/d/tzbx-w9xp
[archive-tables]: https://healthdata.gov/api/views/x767-vwv2.json
[archive-definitions]: https://healthdata.gov/api/views/4rnq-haht.json
[archive-shapes]: https://healthdata.gov/api/views/5bna-vb8z.json
[overview]: https://healthdata.gov/d/xbs4-kpzw
[methodology]: https://healthdata.gov/d/bqib-ncrg
[withdrawal]: https://healthdata.gov/d/cv7q-ntie
[earlier-tables]: https://healthdata.gov/d/nnik-wabh
[earlier-definitions]: https://healthdata.gov/d/p5qh-bdt5
[earlier-overview]: https://healthdata.gov/d/6g4k-n8eb
[old-comparison]: https://healthdata.gov/d/9n8p-p6de
[old-definitions]: https://healthdata.gov/d/2vev-wwcf
[search]: https://search.usa.gov/search?affiliate=samhsa&query=NSDUH+substate

## Verified release evidence

Six HHS metadata-history records returned HTTP 200. All point to the same three SAMHSA pages that returned HTTP 403. The archive supplies neither replacement links nor reuse terms. No numerical test ran. Wait for a new official attachment or changed access before testing. See the [evidence and checks](../research_20261203T193537Z-9fe6a610_3f91a7f6ae89/supplement.md).

## Q-034 recovery pass

Six new SAMHSA documentation requests returned HTTP 403. Neither HHS catalog response supplied a verified attachment or applicable reuse terms. Wait for a publisher-confirmed table attachment or changed access. No substate prevalence estimates or region definitions enter collection. See the [recovery evidence](../research_20261203T210841Z-8a6345a0_071e931bb15e/supplement.md).

## Owner Drive recovery

[Recovery evidence](../research_20261204T135333Z-0ab42e79_a76374f8f7ee/record.md). Three SAMHSA policy or methods requests returned HTTP 403. Drive returned only a document viewer; attachment requests are disallowed. No numerical table tested. Validate privately staged SAMHSA notices and methodology before testing a workbook. Result: Deferred.
