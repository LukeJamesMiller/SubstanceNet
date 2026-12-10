# Q-042: December 2022 CDC county overdose archive test

**The authorized replay succeeded. It recovered none of the 36 missing ending months.** This is a coverage gap, not an access denial. Do not add this replay to the observation snapshot.

The one GET started at 03:40:51 UTC on December 10, 2026. The exact [Wayback replay](https://web.archive.org/web/20221207211649id_/https://data.cdc.gov/api/views/gb4e-yj24/rows.csv?accessType=DOWNLOAD) returned HTTP 200, `text/csv`, and `Content-Encoding: gzip`. The response identified December 7, 2022 at 21:16:49 UTC as the archive capture. The archived CSV labels its underlying analysis `Data as of 10/02/2022`. Archive capture, source analysis, and agent retrieval are separate dates. No redirect, repeat GET, or version comparison was performed.

The exact encoded response is 567,911 bytes, with SHA-256 `612836bbfbba43eedd4d312390b2ebe965b37f931ead0e8c6d8ca9634d630fef`. Its SHA-1 in base32 matches the CDX capture digest `BU45IXVGSXBHUTCG4JRHQ2DRTYS5TW36`. The gzip stream passed integrity validation. The decoded CSV is 13,874,445 bytes, with SHA-256 `3765d7beb2377f6d977e6416baeef2cb681b0b0614339ac7e7248bb81f58afae`. No decoded copy replaced the original.

The CSV contains 84,888 records and all 17 expected fields. It contains 3,144 source records at each of 27 month ends, from January 31, 2020 through March 31, 2022. The first rolling interval starts February 1, 2019, but that interval ends in January 2020. It does not supply a 2019 ending month. The 14,715 historical completeness caveats refer to provisional 2019 data; they are not observations ending in 2019. All 36 ending months from January 2017 through December 2019 remain absent. The prior 72-of-108 result remains unchanged.

The identifier check found 3,142 native FIPS strings and 51 state and district labels. Two county code strings each identify two source labels within a month. The original keeps all of them. The count check found 39,807 empty death fields with the published confidentiality footnote, 13,093 explicit zeros, and 31,988 nonzero released counts. No blank was treated as zero. The check verified month ends, year and month fields, code components and the pending-investigation percent range. It found no credential-pattern matches in the archived response, decoded CSV, retrieval receipt, or sidecar.

Q-042 accepts the Internet Archive agreement for this source and authorizes this test. Q-009 governs CDC reuse. The retained Wayback robots response is HTTP 404, which sets no rule under Q-002. No new owner action is required. Do not replay the same capture or collect overlapping editions to compare revisions. Pursue the independent DataLumos deposit only if a materially changed, permitted route can expose its project notices and exact CSV. Its previously tested project page returned HTTP 403 and was not requested here. There is no verified alternative file containing the missing months.

## Handoff files

- `private_quarantine/wayback-20221207211649.body` and `private_quarantine/wayback-20221207211649.body.sidecar.json`: unchanged response and provenance. Retain as private test evidence.
- `receipts/wayback-20221207211649.json`: exact request, response, times, hash and scope.
- `q042-capture-checks.json`: parsed archive coverage, geography, suppression, credential checks, and the missing calendar targets. No observation table was created because there are no gap records.
- `q042-evidence-manifest.json`: private evidence inventory and hashes; not a snapshot manifest.
- `validate_q042_capture.py`: offline validation. Run `PYTHONDONTWRITEBYTECODE=1 python3 validate_q042_capture.py --repository /home/substancenet/SubstanceNet` in this workspace. This reads the saved replay and recorded authority. Do not rerun the network command for reproduction.
- `archive_transport.py`: exact copy of the checked-in transport used for the single execution.

The paths above refer to the retained private production workspace `20261210T030948Z-cddc94dc-fa848048e6cd`. This directory in Git contains the validator, manifest, check results and replay receipt, not the overlapping original or private policies. The transport in the parent directory matches the executed copy.
