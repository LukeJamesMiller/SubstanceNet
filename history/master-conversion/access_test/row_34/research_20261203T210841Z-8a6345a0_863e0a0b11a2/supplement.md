# Row 34 — BLS Local Area Unemployment Statistics: Q-034 recovery

**Result: Deferred.** The distinct Delaware state bulk file returned HTTP 403 on a header request. Neither of the new BLS documentation pages was readable. The pass did not recover monthly county unemployment rates or labor-force estimates for the initial collection.

## New route and applicable rules

The [prior access record][prior] documents the county-wide file and current county report denials. This pass tested the [Delaware file][delaware] identified in the Q-034 override instead. The [bulk directory][bulk] and [format readme][readme] had already returned HTTP 403. Those addresses were not repeated.

The [BLS-published product catalog][catalog] lists the LAUS data home page distribution and dataset license as `https://creativecommons.org/publicdomain/zero/1.0/`. That is a passing CC0 reuse finding for the LAUS data resources, not permission to circumvent an access denial or acceptance of separate API terms. The [prior receipts][priorlog] retain provenance for the license and for the BLS copyright and usage-policy denials. The two new documentation responses repeat: “Therefore, bot activity that doesn't conform to BLS usage policy is prohibited.” They do not state the usage-policy limits. No numeric BLS rate limit was verified. The [probe](recovery_probe.py) sent the Q-002 User-Agent and waited at least 10 seconds between requests.

The previously recorded [download host robots reply][downloadrobots] and [main site robots reply][wwwrobots] both returned HTTP 403. Q-002 treats those replies as setting no robots rule; they do not negate the later content denials. The [API robots file][apirobots] and [interactive host robots file][interactiverobots] both state `User-agent: *` and `Disallow: /`. The [API documentation][apiguide] request went only to `www.bls.gov`, not the API or interactive hosts. No API call, registration, consent, API key or sign-in was attempted.

## Requests and outcomes

All timestamps are UTC. The [request receipts](requests.json) give headers and hashes. The two saved 1,325-byte bodies are original documentation denial responses, not copies of the documentation or LAUS data.

| Request | Time | Response | Evidence |
| --- | --- | --- | --- |
| GET [state bulk guide][stateguide] | 2026-12-03 21:10:11.714182 | HTTP 403, `text/html`, 1,325 bytes | [Original denial](evidence/state-bulk-guide.body), SHA-256 `732d73a1cb0d9c2e50ee1a04e58422e8171c9ac1783161611153b013070fded9` |
| GET [API documentation][apiguide] | 2026-12-03 21:10:21.760686 | HTTP 403, `text/html`, 1,325 bytes | [Original denial](evidence/api-documentation.body), SHA-256 `a3e596c07f25831a6436909c82c052e67a7e5759cb8db5179c038bd3d2104bec` |
| HEAD [Delaware data][delaware] | 2026-12-03 21:10:31.799702 | HTTP 403, `text/html`, advertised 1,325 bytes for the denial | [Header receipt](requests.json); no body requested |

The Delaware reply is not a successful oversized-file check. It establishes neither the data file's size nor the presence of county-month observations. The pass stopped the bulk route at the Delaware denial. No request was made for the [series dictionary][series] or [area dictionary][area] on that same host. A dictionary alone would not prove the route returns monthly county measures. The requested January 2017 to December 2025 coverage, preceding release, identifiers, flag meanings, and actual file sizes remain unverified. See the [prior record][prior] for the remaining fields and source references.

**Reason:** The newly specified Delaware data can neither be retrieved nor verified by its headers from the droplet. Both new documentation leads were denied. The API and interactive routes remain disallowed for automated requests.

**Next action:** No concrete new access attempt is established. On a publisher-confirmed new bulk route or materially changed access, check that host's rules and request the Delaware file headers. If the file passes and is within 10 MB, obtain the original file and the permitted dictionaries needed to link its monthly rate and labor-force series to counties. For an oversized file, retain successful headers and the stated size only. Do not repeat the failed addresses on unchanged access. No new owner action or question is identified in this pass.

## Checks run

- Verified three distinct request receipts with UTC timestamps and actual response headers. Two GETs and one HEAD returned HTTP 403. There was no data body or successful data header.
- Recomputed the two saved response sizes and SHA-256 hashes and confirmed both responses are denial pages. Both are below 10 MB. No credential pattern matched either body in the scan.
- Verified the prior catalog hash and CC0 indicators and the recorded applicable main and bulk host robots replies. Verified the exact API and interactive robots directives in their retained bodies. Verified the request spacing from the receipt timestamps.
- Numerical values, county geography, dates, and file sizes were not validated. The recovery does not pass the Ready criterion.

[prior]: ../research_20261203T022819Z-35c5d659_f0b6a9e2fcce/record.md
[priorlog]: ../research_20261203T022819Z-35c5d659_f0b6a9e2fcce/requests.json
[catalog]: https://catalog.data.gov/dataset/local-area-unemployment-statistics
[bulk]: https://download.bls.gov/pub/time.series/la/
[readme]: https://download.bls.gov/pub/time.series/la/la.txt
[delaware]: https://download.bls.gov/pub/time.series/la/la.data.14.Delaware
[series]: https://download.bls.gov/pub/time.series/la/la.series
[area]: https://download.bls.gov/pub/time.series/la/la.area
[stateguide]: https://www.bls.gov/lau/lausad.htm
[apiguide]: https://www.bls.gov/developers/
[downloadrobots]: https://download.bls.gov/robots.txt
[wwwrobots]: https://www.bls.gov/robots.txt
[apirobots]: https://api.bls.gov/robots.txt
[interactiverobots]: https://data.bls.gov/robots.txt
