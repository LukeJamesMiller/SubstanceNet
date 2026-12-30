# Row 34 — BLS Local Area Unemployment Statistics: Drive recovery

**Result: Deferred.** The new owner handoff establishes an original county-file lead and companion dictionary leads. It does not establish access from this worker. No LAUS original was downloaded or validated. County-month unemployment rates and labor-force observations remain absent from the first collection.

## Evidence and authorization

- The [prior access record](../research_20261203T022819Z-35c5d659_f0b6a9e2fcce/record.md) retains all original access fields, BLS request outcomes, and source links. The [BLS-published federal catalog entry](https://catalog.data.gov/dataset/local-area-unemployment-statistics) says `https://creativecommons.org/publicdomain/zero/1.0/` for the LAUS data resources. This satisfies the CC0 reuse category. The separate API and interactive hosts disallow automation. The earlier Delaware file and documentation routes returned HTTP 403. None was retried.
- The [December 4 owner recovery guide](../../../SubstanceNet_Deferred_Source_Recovery.zip) reports a publisher HTTP 200 header result with an advertised `338,548,716` bytes for [`la.data.64.County`](https://download.bls.gov/pub/time.series/la/la.data.64.County). That is owner-supplied header evidence, not a new worker HTTP result or a verified Drive byte count. The guide identifies tab-delimited text, `M01`–`M12` as months and `M13` as an annual average. It also distinguishes the annual-average workbooks and the rolling 14-month report from the historical monthly observations. The ZIP contains no LAUS original.
- The [owner-authorized Drive folder](https://drive.google.com/drive/folders/1bvZm4DISzN42ZxqBFVIiuROpzLsU6NMi?usp=sharing) is a handoff and storage location, not the data publisher. The [captured inventory](../../../collection_records/drive/visible-files.json) lists the county file and nine companion dictionaries. It lists no smaller LAUS observation file. The [matched leads](laus-drive-leads.json) retain Drive display names, file IDs, viewer URLs, and the publisher names and URLs in the guide. Some Drive display names have an appended `.txt`; no payload check established the exact byte match or whether any other change occurred.
- Owner controls at revision `66a696c5` authorize processing the owner handoff and keeping its originals outside Git. The owner reports downloading the files from the publisher moments before uploading. No verified upload time is available. The precise owner retrieval time is unknown. There was no agent payload retrieval time or payload SHA-256 to record.

## Bounded access test

| Request | UTC start, December 4, 2026 | Response |
| --- | --- | --- |
| [Drive county viewer](https://drive.google.com/file/d/1o65UX6AjG89bvjYF1xAoKAelHF6K8Gif/view) | 16:54:36.428203 | HTTP 200 `text/html`; 83,324 preview-page bytes, not the county data file. No eligible attachment link or named byte count extracted. |
| [Drive series viewer](https://drive.google.com/file/d/1cWOgB_p2Esz5onDHiHVeXvDOMIgD00Q_/view) | 16:54:37.791019 | HTTP 200 `text/html`; 83,444 preview-page bytes, not the series dictionary. No eligible attachment link or named byte count extracted. |
| [Drive attachment robots](https://drive.usercontent.google.com/robots.txt) | 16:54:57.487689 | HTTP 200 `text/plain`; [26 bytes](attachment-robots.txt), `User-agent: *` and `Disallow: /`. |

The [previously saved Drive robots rules](../../../collection_records/drive/robots.txt) allow `/file` viewer pages, specify a one-second crawl delay and disallow `/uc` through the general `Disallow: /`. The [viewer request log](probe.json) records metadata and hashes for the two HTML pages. The transient HTML was not retained or represented as data. The [attachment log](download-probe.json) records the public attachment leads and why no request was made. No HEAD or GET was sent for either attachment. No signed redirect, access workaround, credential or sign-in was used. The reported county size also exceeds the 10 MB access-test limit. No private processing copy was created.

## Remaining technical work

Use an allowed original-file route or an unchanged copy staged outside Git, rather than retrying the blocked attachment path or treating the viewer as a payload. The existing permission covers the owner-supplied copies; no new reuse ruling is needed. For local processing use `~/.substancenet-drive/<file-ID>/<Drive filename>` and record provenance, payload digests, and sizes. For a new access test, first prefer a permitted small actual observation file (for example, the official Delaware file if access changes) or an authorized header-only county-file check. Do not download the oversized county body during access testing.

After original access, join the published series and area identifiers and check the measure and period dictionaries against the numerical file. Verify the county and county-equivalent codes, measure units, seasonal status, first and last monthly periods, the 2017–2025 window, missing and footnote markers, full geographic coverage, and publication dates separately. Release schedule, county vintage, predecessor release, revisions, suppression, method changes, full size and rate limits remain unverified, as detailed in the earlier access record. A dictionary by itself would not verify an actual monthly observation.

## Checks run

- `/usr/bin/python3 probe.py` checked the saved Drive robots hash and allowed viewer URLs and made the two bounded viewer requests. Both returned HTML. Neither returned LAUS bytes.
- `/usr/bin/python3 download_probe.py` made one attachment robots request. The returned directive blocked both file addresses. No attachment request ran.
- `/usr/bin/python3 validate.py` matched the guide's SHA-256 against its package inventory, verified 10 distinct Drive leads against the guide, confirmed two bounded HTTP 200 HTML results, and verified the saved attachment robots size, SHA-256 and exclusions. No payload format, series, geography, coverage or suppression checks could run.
