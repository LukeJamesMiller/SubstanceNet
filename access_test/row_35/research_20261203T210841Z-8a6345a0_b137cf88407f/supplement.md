# Row 35 — BLS Quarterly Census of Employment and Wages recovery under Q-034

**Result: Deferred.** The official CSV-slice documentation request and both quarterly By Area archive header requests returned HTTP 403. No source data were received. This is a technical access obstacle, not a new redistribution restriction or evidence that the files do not exist.

This supplement updates the [row 35 access record](../research_20261203T022819Z-35c5d659_1089209081ad/record.md). Under Q-034, the changed input was the quarterly By Area option, not the previously denied quarterly Singlefile ZIP, and the dedicated CSV-slice documentation page, not the previously denied Open Data Access home page. The [historical BLS bulk index](https://www.bls.gov/cew/downloadable-data-files.htm) and [Open Data Access home page](https://www.bls.gov/cew/additional-resources/open-data/home.htm) already returned HTTP 403 in the [earlier receipts](../research_20261203T022819Z-35c5d659_1089209081ad/requests.json). Neither address was retried. The listing could not corroborate the candidate ZIP URLs or enumerate its files.

## Terms and route rules

The [BLS catalog](https://catalog.data.gov/dataset/quarterly-census-employment-and-wage-qcew) identifies county employment and wages by industry and declares `https://creativecommons.org/publicdomain/zero/1.0/` for the dataset and the file distribution. The [prior catalog capture](../research_20261203T022819Z-35c5d659_1089209081ad/evidence/catalog-bls.sanitized.body) retains that declaration. The earlier BLS usage and copyright requests were denied; no new terms text was verified. No agreement, account, payment, or credential was used. No QCEW-specific numerical request limit was verified.

The [prior BLS robots receipts](../../row_34/research_20261203T022819Z-35c5d659_f0b6a9e2fcce/requests.json) apply to these hosts. `https://www.bls.gov/robots.txt` returned HTTP 403. Q-002 treats that reply as no robots rule. `https://data.bls.gov/robots.txt` and `https://api.bls.gov/robots.txt` returned HTTP 200 with `User-agent: *` and `Disallow: /`. No requests went to either excluded host. The owner-required User-Agent was used throughout, and automatic redirects were disabled.

## Historical quarterly By Area files

| Probe | Public address | UTC request time | Result |
| --- | --- | --- | --- |
| HEAD, first in-scope observation year | <https://www.bls.gov/cew/data/files/2017/csv/2017_qtrly_by_area.zip> | 2026-12-03T21:13:00.287428+00:00 | HTTP 403, `text/html`, `Content-Length: 1325`; no body requested |
| HEAD, final in-scope observation year | <https://www.bls.gov/cew/data/files/2025/csv/2025_qtrly_by_area.zip> | 2026-12-03T21:13:03.322754+00:00 | HTTP 403, `text/html`, `Content-Length: 1325`; no body requested |

The 1,325 bytes describe the denial, not the archives. The 2017 and 2025 URL labels are test inputs, not verified observations, publications or revision dates. No in-scope quarter, archived release vintage, or latest publication before January 2017 was verified. No sample established county codes, county boundary vintage, jurisdiction coverage, industry codes, wage units, or disclosure markers. Total storage and largest file size remain unverified. The catalog's county-by-industry description is product documentation, not numerical validation.

## Current CSV slices

The [CSV-slice documentation](https://www.bls.gov/cew/additional-resources/open-data/csv-data-slices.htm) returned HTTP 403 at `2026-12-03T21:12:57.244720+00:00`. The [original HTML denial](evidence/csv-slice-documentation.body) has 1,325 bytes and SHA-256 `9ef78c8197074bde6a38eff9c465927ec12d21d8e0deca342bea37b3f25bfa94`. The earlier [county-slice lead](https://data.bls.gov/cew/data/api/2025/4/area/01001.csv) is on the excluded interactive host. No current slice request ran, and the exact rolling coverage remains unverified. Even a successful current slice would not establish archive coverage or retention of the original 2017–2025 releases.

## Collection effect and next action

The first collection will lack BLS Quarterly Census of Employment and Wages county-by-industry quarterly employment and wage observations. No substitute was tested. No owner action or question is proposed; no necessary account, agreement, payment, or manual-only distribution was established.

There is no concrete untried permitted data endpoint verified by this pass. Wait for a publisher-confirmed first-party historical listing or changed access. Then verify archive periods and original publication dates separately, including the predecessor before January 2017. Check applicable terms and the smallest county-quarter file, or retain headers only if the smallest available archive exceeds 10 MB. Do not repeat the failed URLs on unchanged evidence or request slices from a disallowed host.

## Checks

- `python3 probe.py` issued three new requests. Three returned HTTP 403. It saved one documentation denial unchanged and kept two header-only receipts. No data response was retained.
- `python3 -B validate.py` passed. It verified the preceding catalog and three robots hashes, exact new URLs, UTC receipts, at least three seconds between requests, response size and SHA-256, and the credential screen for the retained denial. No redaction was needed. No request went to an excluded host.
- The [receipts](requests.json) record the URLs, times, statuses, headers and saved body provenance. A data integrity or historical coverage check could not run without a working route. Repository-wide access-test checks are outside this worker's scope.
