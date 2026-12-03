# Row 15: CDC buprenorphine and naloxone dispensing rates

**Deferred.** [Q-012](../../../QUESTIONS.md#q-012-ruled) authorizes the two published CDC state series. Separate GET requests to the current maps both returned HTTP 403. The saved bodies are HTML denials, not tables. Neither numerical route is verified from the droplet. The access failure does not revoke the approval.

Both CSV controls were observed but neither was activated. Neither numerical response nor an export address was supplied. The separate droplet tests remain HTTP 403. Wait for a new official export address or a material access change; do not substitute national or county observations. See the [evidence and checks](../research_20261203T193537Z-9fe6a610_fd769b89c993/supplement.md).

| Field | Finding |
|---|---|
| Row | [15 in the candidate list](../../../protocols/candidate_sources.md#drug-use-prescribing-and-supply). |
| Source | CDC buprenorphine and naloxone dispensing rates. The products are [Buprenorphine Dispensing Rate Maps][b-map] and [Naloxone Dispensing Rate Maps][n-map]. |
| Official pages | The [CDC national overview][overview] and the [buprenorphine][b-map] and [naloxone][n-map] pages are the original indexed addresses. The [Use of Agency Materials][policy] and [CDC website policies][policies] were previously requested. See the [earlier request log](../discovery.md#request-log) for CDC Search, catalog, syndication and robots addresses. |
| Routes | The CDC [buprenorphine][b-search] and [naloxone][n-search] excerpts describe a state map with a corresponding data table for each medicine. The [national overview][overview] is a separate national summary, not a state test. The [earlier catalog and syndication search](../discovery.md#route-search) did not identify a public file, export link or API for either state table. No archive, mirror or different measure was used. |
| Barrier | No sign-in, key, payment, agreement or mandatory manual download is stated in the two CDC Search excerpts. The known public routes returned HTTP 403 on the droplet. The response does not establish a need for credentials or manual downloading. See the [buprenorphine][b-search] and [naloxone][n-search] descriptions and the [buprenorphine request](buprenorphine-get.json) and [naloxone request](naloxone-get.json). |
| Terms files | The [earlier request log](../discovery.md#request-log) provides paths, addresses, times, and SHA-256 hashes for the CDC website policy denials, [CDC Search reuse excerpt](../evidence/notice-rights.txt), and robots replies. The browser observations for both maps are now registered; see the [evidence and checks](../research_20261203T193537Z-9fe6a610_fd769b89c993/supplement.md). No terms were newly accepted. |
| Terms result | **Other conditions on publication, approved for the two published state aggregates by [Q-012](../../../QUESTIONS.md#q-012-ruled).** The [CDC policy excerpt][rights] says “You may not change the substantive content of the materials” and “You must state that the material is otherwise available on the agency website for no charge.” It separately describes third-party material restrictions. This excerpt is not a table-specific license. Preserve original observations, definitions, units, geography and caveats. Keep original observations separate from outputs labeled as SubstanceNet calculations. |
| Automated access | The CDC website [robots reply](../requests/web-robots.json) was HTTP 403. Under [Q-002](../../../QUESTIONS.md#q-002-ruled), the reply supplies no robots rule. The [CDC policy excerpt][rights] does not identify an automated-access rule for these two tables. The map-page denials were not bypassed. |
| Attribution wording | The [CDC policy excerpt][rights] gives “Source: CDC” and “Materials developed by CDC” as examples. [Q-012](../../../QUESTIONS.md#q-012-ruled) requires CDC/IQVIA attribution, a non-endorsement disclaimer, and notice that the originals are available free from CDC. Cite each [CDC buprenorphine map][b-map] and [CDC naloxone map][n-map] separately. Exact table credit and footnote wording were not verified. |
| Test fetch | Two separate GETs to the [CDC buprenorphine map][b-map] and [CDC naloxone map][n-map]. Each returned HTTP 403, with a saved HTML denial and request metadata. See the table below. Neither response contained a numerical table. |
| Native geography | State and District of Columbia, not county, according to the [buprenorphine][b-search] and [naloxone][n-search] excerpts. Preserve prescriber-location attribution under [Q-012](../../../QUESTIONS.md#q-012-ruled). The actual identifier fields were not verified. County boundary vintage is not applicable. A state observation is not an independently measured county value. |
| Area covered | Both CDC Search descriptions say “each of the 50 states and the District of Columbia.” No territories are listed. Actual returned state-year coverage was not verified. See the [buprenorphine][b-search] and [naloxone][n-search] descriptions and the [buprenorphine request](buprenorphine-get.json) and [naloxone request](naloxone-get.json). |
| Native time step | Annual retail pharmacy-dispensed prescriptions per 100 persons per year in the [buprenorphine][b-search] and [naloxone][n-search] excerpts. The unit is neither patients nor doses. |
| First and last period | 2019 and 2024 for both current state maps, as described in the [buprenorphine][b-search] and [naloxone][n-search] excerpts. Evidence for a differently defined older naloxone study is not evidence for additional years of this series. |
| Collection period held | Documented span: 2019 through 2024 inclusive for both [buprenorphine][b-search] and [naloxone][n-search]. The excerpts do not list 2017, 2018, or 2025. No earlier edition dated before January 2017 was identified. Separate annual release dates and numerical completeness were not verified. |
| Release schedule | The [buprenorphine][b-search] and [naloxone][n-search] pages are indexed with “Aug. 11, 2026” and report annual observations. Release schedule and lag after year end: not stated. |
| Revisions | Both [buprenorphine][b-search] and [naloxone][n-search] excerpts say “Note: Data are subject to change with future updates.” Numerical revision history and provisional or final labels: not stated. |
| History kept | Both excerpts describe the six current annual periods. Older versions or a retention schedule for prior tables: not stated. See the [buprenorphine][b-search] and [naloxone][n-search] descriptions and the [buprenorphine request](buprenorphine-get.json) and [naloxone request](naloxone-get.json). |
| Suppression | Thresholds and markers are not stated in the [buprenorphine][b-search] or [naloxone][n-search] excerpt. Handling of missing or zero values was not verified. |
| Definition breaks | Dated breaks are not stated in either search excerpt. [Q-012](../../../QUESTIONS.md#q-012-ruled) requires preserving the exclusion of pain-specific buprenorphine formulations and of over-the-counter naloxone, and prescriber-location attribution. The test retrieved no definitions or table notes that could independently corroborate these details. Do not interpret the prescription measure as all naloxone supplied. |
| Size | The described coverage implies 306 possible jurisdiction-year cells per series, not a verified count of published values. Largest table response and total collection-period bytes: not stated. The GET sizes below are denials only. See the [buprenorphine][b-search] and [naloxone][n-search] descriptions and the [buprenorphine request](buprenorphine-get.json) and [naloxone request](naloxone-get.json). |
| Rate limits | No limit is stated for the current map routes in the available documents. The earlier portal catalog and HHS requests followed their [one-second crawl delays](../discovery.md#request-log). The two authorized map requests were made sequentially with a one-second minimum host preflight delay. |
| Needs from Luke | None identified. Q-012 is approved. No credential or manual download is requested. See the [buprenorphine][b-search] and [naloxone][n-search] descriptions and the [buprenorphine request](buprenorphine-get.json) and [naloxone request](naloxone-get.json). |
| Result | Deferred under Q-012. Both CSV controls were observed but neither was activated. Neither numerical response nor an export address was supplied. The separate droplet tests remain HTTP 403. Wait for a new official export address or a material access change; do not substitute national or county observations. See the [evidence and checks](../research_20261203T193537Z-9fe6a610_fd769b89c993/supplement.md). |

## Q-012 requests

The GET requests followed the saved CDC website robots result. Each used the prescribed SubstanceNet User-Agent with no sign-in or redirects. No table rows, units, or caveats were extracted from either denial.

| Request | UTC | HTTP | Format and body bytes | SHA-256 | Evidence |
|---|---|---:|---|---|---|
| GET [CDC Buprenorphine Dispensing Rate Maps][b-map] | 2026-12-03T02:30:38+00:00 | 403 | `text/html`, 479 bytes | `b2b14fda6b07cf818b592a841016083b9b24db44b4a1845fe2f808194bd48b63` | [denial](buprenorphine-get.html), [request](buprenorphine-get.json) |
| GET [CDC Naloxone Dispensing Rate Maps][n-map] | 2026-12-03T02:30:39+00:00 | 403 | `text/html`, 483 bytes | `30d120698e89baa2ac0495443a83b4da7e474dfeb0e11b5b13f01af675d4076f` | [denial](naloxone-get.html), [request](naloxone-get.json) |

## Checks run

- The [test program](test_q012.py) ran for each medicine. Both invocations exited with status 1 because the GET failed to return a successful table response. The request records and original denials were saved.
- The [earlier row 15 validation program](../validate.py) verified both CDC Search excerpts, geographic coverage and period statements, the revision note, the prior catalog results, and the general CDC policy excerpt. It does not verify numerical coverage.
- Offline validation verified both exact request addresses, HTTP statuses, access-denial text, absent HTML table tags, saved sizes, and SHA-256 hashes. Both responses were below 10 MB. The credential-pattern scan of the new artifacts found no matches.
- All 24 access record fields are populated. The numerical series, table-specific attribution, revisions, flags, and exact field names remain unverified. The first field-count check expected 23 fields in error; the corrected check passed with 24. Repository-wide candidate inventory and shared question checks belong to the coordinator.

[b-map]: https://www.cdc.gov/overdose-prevention/data-research/facts-stats/buprenorphine-dispensing-maps.html
[n-map]: https://www.cdc.gov/overdose-prevention/data-research/facts-stats/naloxone-dispensing-rate-maps.html
[overview]: https://www.cdc.gov/overdose-prevention/data-research/facts-stats/us-dispensing-rate-maps.html
[policy]: https://www.cdc.gov/other/agencymaterials.html
[policies]: https://www.cdc.gov/other/policies.html
[b-search]: https://search.cdc.gov/srch/internet/browse2?wt=json&q=%22buprenorphine+dispensing+rate%22&fl=title%2Curl%2Cdescription&rows=12
[n-search]: https://search.cdc.gov/srch/internet/browse2?wt=json&q=%22naloxone+dispensing+rate%22&fl=title%2Curl%2Cdescription&rows=12
[rights]: https://search.cdc.gov/srch/internet/browse2?wt=json&q=%22copyright%22+AND+%22CDC%22+AND+%28%22public+domain%22+OR+%22permission%22%29&fq=title%3A%28%22CDC+Materials%22+OR+%22Use+of+Agency+Materials%22+OR+%22Use+of+CDC+Materials%22+OR+%22Use+of+Materials%22+OR+%22Use+of+Content%22+OR+%22Copyright%22+OR+%22Website%22+OR+%22Policies%22%29&rows=10&fl=title%2Curl%2Cdescription

## Current finding

Both CSV controls were observed but neither was activated. Neither numerical response nor an export address was supplied. The separate droplet tests remain HTTP 403. Wait for a new official export address or a material access change; do not substitute national or county observations. See the [evidence and checks](../research_20261203T193537Z-9fe6a610_fd769b89c993/supplement.md).

## Q-034 recovery pass

Both Q-012 export controls lack captured file addresses. A CDC attachment search timed out before headers. Neither authorized state CSV was obtained. Use a verified export address or the optional signed-out browser handoff in the supplement; do not repeat the denied map requests. See the [recovery evidence](../research_20261203T210841Z-8a6345a0_0a7ea92efaf2/supplement.md).
