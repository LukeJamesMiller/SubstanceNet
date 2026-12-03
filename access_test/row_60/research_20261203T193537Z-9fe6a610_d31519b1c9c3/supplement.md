# Row 60: Meta Social Connectedness Index, January 2026 county file

**Q-023 header test passed. The historical routes remain technically Deferred.** The [January 2026 file](https://data.humdata.org/dataset/e9988552-74e4-4ff4-943f-c782ac8bca87/resource/97dc352f-c9c5-47d6-a6ef-88709e14006c/download/us_counties.csv) returned HTTP 200 at the storage host. Its headers identify a CSV and advertise 245,352,210 bytes, matching the catalog. This is a reported length, not a measured file size. The release is outside the collection period. Do not include it or substitute it for a historical release.

## Terms and automated access

The [main access record](../research_20261203T022819Z-35c5d659_408bb756f286/record.md) gives the full source assessment. The [saved Meta package receipt](../research_20261203T022819Z-35c5d659_408bb756f286/evidence/hdx-package.json) identifies the county CSV and declares “Public Domain / No restrictions (CC0).” The declaration passes under the public-domain or CC0 rule. Preserve Meta attribution and the [package citations](../research_20261203T022819Z-35c5d659_408bb756f286/citations.md). The general Humanitarian Data Exchange term pages remain documentation gaps as described in the main access record.

The [Humanitarian Data Exchange robots receipt](../../row_53/research_20261203T022819Z-35c5d659_dd1b5a43bce0/evidence/hdx-robots.json) records an empty HTTP 202 reply from `https://data.humdata.org/robots.txt` at `2026-12-03T04:02:18.914511+00:00`. The [storage robots receipt](../../row_53/research_20261203T193537Z-9fe6a610_aeed8d4d4d9f/evidence/storage-robots.json) records HTTP 403 from `https://s3.us-east-1.amazonaws.com/robots.txt` at `2026-12-03T19:47:09.396239+00:00`. That is the same HTTPS origin as the verified January CSV destination. Under Q-002 neither reply sets a robots rule. Both saved responses passed size and SHA-256 verification before the test. No stated rate limit for the tested paths was verified.

## Test responses

| Receipt | Request | UTC | Reply |
|---|---|---|---|
| [Public broker](broker-head.json) | HEAD to the exact unsigned January 2026 file address above | 2026-12-03T19:51:44.643375+00:00 | HTTP 302. Media type `text/html`. The reported length of 1,539 bytes is for the redirect, not the CSV. |
| [Storage](storage-head.json) | HEAD to `s3.us-east-1.amazonaws.com/hdx-production-filestore/resources/97dc352f-c9c5-47d6-a6ef-88709e14006c/us_counties.csv`, signed query withheld | 2026-12-03T19:51:45.647941+00:00 | HTTP 200. Media type `text/csv`. Reported content length 245,352,210 bytes. |

The [executed probe](probe_head.py) used the required User-Agent, stopped automatic redirects and allowed only the previously identified storage origin and object path. The broker issued a temporary signed query without a login, project credential, payment or agreement. The probe kept it in memory. Neither request read or saved a body. There are no data responses, body hashes, measured file bytes or 2026 observations. Headers do not verify county identifiers, boundary vintage, coverage, row count, duplicate pairs, suppression markers or actual content. No GET route was tested.

## Historical access and result

The [August 2020 receipt](../research_20261203T022819Z-35c5d659_408bb756f286/evidence/us-counties-2020-head.json) and the [later October 2021 receipt](../research_20261203T022819Z-35c5d659_408bb756f286/evidence/us-counties-2021-head.json) each record HTTP 404. The [distinct October 13, 2021 receipt](../research_20261203T022819Z-35c5d659_106db9bbf806/october-13-2021-counties-head.json) also records HTTP 404. No historical URL was retried. The [publisher's current package](https://data.humdata.org/api/3/action/package_show?id=social-connectedness-index) says it does not provide older versions or backfill. No in-scope county-pair file route passed. The expected in-scope size remains a catalog estimate, not a measurement. The [historical supplement](../research_20261203T022819Z-35c5d659_106db9bbf806/follow-up.md) distinguishes the two October resource IDs and catalog sizes.

Recommend **Deferred** for row 60. The out-of-scope HEAD success does not resolve the three in-scope HTTP 404s. Wait for a new publisher-confirmed historical file address or changed historical access evidence. Do not repeat the failed URLs without a new lead. Q-023 is implemented and can close. No owner credential, manual step or new ruling is needed for this technical result.

## Checks

The first local command failed because `python` was not installed as a command name. It made no request. `python3` executed the probe successfully. The [offline check](verify_evidence.py) reruns the prerequisite validations without network access. It verifies exact allowed provenance fields and statuses, times and reported file length. It verifies that the three prior historical receipts are HTTP 404 and that only the two new HEAD receipts exist. It scans the new artifacts for signed query and incidental credential patterns. The coordinator retains responsibility for project-wide checks.

All four offline checks passed. No credential pattern matched the five new artifacts. No new data body was saved, so the 10 MB body limit was met.
