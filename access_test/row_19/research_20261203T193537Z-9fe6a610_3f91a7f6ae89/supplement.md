# Row 19: SAMHSA NSDUH substate estimates — HHS metadata history

**Deferred.** The HHS archive history provides no different first-party edition or attachment address. It points back to the three SAMHSA report pages that already returned HTTP 403. No numerical estimate or geographic file was requested. This supplement does not replace the [row 19 access record](../research_20261203T022819Z-35c5d659_d396bbe929ef/record.md).

## The archive responses

The program queried the public HHS resource endpoint for each of the three archive views. These are the metadata change records, not the earlier column profiles. Each URL requests up to 20 records and returned two. The [request log](requests.jsonl) records the exact addresses, UTC request times, status, sizes, and SHA-256 hashes. The three preserved bodies are unchanged.

| HHS archive request | Response | Only first-party destination in both records |
|---|---|---|
| [Estimate tables, `x767-vwv2`](https://healthdata.gov/resource/x767-vwv2.json?$limit=20) | [HTTP 200 JSON, 3,648 bytes](evidence/tables.body) | [2016–2018 estimate tables](https://www.samhsa.gov/data/report/2016-2018-nsduh-substate-region-estimates-tables) |
| [Region definitions, `4rnq-haht`](https://healthdata.gov/resource/4rnq-haht.json?$limit=20) | [HTTP 200 JSON, 3,536 bytes](evidence/definitions.body) | [2016–2018 region definitions](https://www.samhsa.gov/data/report/2016-2018-nsduh-substate-region-definitions) |
| [Region shapefile, `5bna-vb8z`](https://healthdata.gov/resource/5bna-vb8z.json?$limit=20) | [HTTP 200 JSON, 4,016 bytes](evidence/shapes.body) | [2016–2018 region shapefile](https://www.samhsa.gov/data/report/2016-2018-nsduh-substate-region-shapefile) |

Each history contains an entry dated July 30, 2025, and another dated September 5, 2025. The first entry has no recorded changes. The second adds `Harvest Source Title`, `Harvest Source URI`, and `Last Harvest Performed`. No entry reports a metadata update or deletion. The column-level metadata and change lists are empty. The archive link, published source descriptor, and harvest URI all point to the same report page for that product. The only other URL in each history is the HHS archive view itself. No distribution descriptor gives a different edition, an attachment, or a direct download.

The dates are catalog history, not data release dates or survey periods. No archive record contains an NSDUH prevalence estimate, confidence interval, region assignment, or polygon. These six records neither establish a 2021–2023 edition nor prove it does not exist. They do not change any period or geography finding in the access record.

## Authorization and next step

The retained [HHS portal robots file](../../row_12/evidence/hhs-robots.txt) ([address, time, hash and status](../../row_12/requests/hhs-robots.json)) applies to `healthdata.gov`. It does not exclude `/resource/` and requires a one-second crawl delay. Both intervals between request starts exceeded one second. Requests sent the Q-002 User-Agent and did not follow redirects.

The archived access-rights statement is “Public - No restrictions on access”. It does not grant redistribution rights for the numerical product. No new reuse or automation condition was found in these metadata. The previously unread SAMHSA terms remain a documentation gap. Ordinary citation and non-endorsement are owner-approved; no additional product permission was established. The [prior request log](../research_20261203T022819Z-35c5d659_d396bbe929ef/requests.jsonl) records HTTP 403 for each of the three destinations. None was retried. No account, credential, agreement, or manual handoff was identified.

Wait for a genuinely new SAMHSA publication or attachment address or a material change in access. Check applicable terms and robots rules before testing the smallest released substate table. Do not treat HHS catalog records as a substitute for SAMHSA data. No new owner question is needed on this evidence.

## Checks run

- [History query program](history_probe.py): three requests ran; all returned HTTP 200. The largest saved response was 4,016 bytes. No credential-pattern match was detected. No redaction or quarantine was needed.
- `python3 -B validate_history.py`: the first run failed because the earlier log uses `url` rather than `address`. After correction, the [validator](validate_history.py) passed offline. It checked all three response hashes and byte counts, six records against the retained column profiles, request timing, the retained robots receipt, historical edits, and links against the earlier failed addresses. It found no new first-party address. The successful requests were not repeated.
- No numerical test ran. Edition availability, suppression rules, release dates, and data sizes remain unverified. Cross-source checks and registration are for the coordinator.
