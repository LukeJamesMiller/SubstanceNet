# Row 32: CDC PLACES county release scale

**Ready remains unchanged. No storage question is supported by measured file sizes.** The six verified county editions hold 1,251,074 rows. Their whole-file sizes and the largest file by bytes are not known. This is an offline supplement to the [access record](../research_20261203T022819Z-35c5d659_61f630071b82/record.md).

## Edition, portal dates and survey year

Dates are UTC. “Portal publication date” is the profile's `publicationDate`, checked against the catalog's `publication_date`. “Portal rows updated” is the corresponding data-update date. Neither reliably dates the original edition launch. For example, the active 2025 asset (`swc5-untb`) was created on 2020-09-25 and lists publication on 2024-08-23, while its rows were updated on 2025-12-04. The historical asset labeled 2024 lists portal publication on 2025-12-04. Do not identify original publication years or apply a release-date cutoff using these fields alone. The shared `Common Core` `Issued` date of July 27, 2023 also does not distinguish the editions. The original launch day or month of each edition remains unverified.

| CDC edition / profile | Portal publication date | Portal rows updated | BRFSS year: rows | Total rows | Measures described | Columns |
|---|---|---|---|---:|---:|---:|
| 2020 [dv4u-3x3q](https://data.cdc.gov/api/views/dv4u-3x3q.json) | 2021-09-29 | 2021-10-07 | 2017: 25,144; 2018: 150,864 | 176,008 | 27 | 21 |
| 2021 [pqpp-u99h](https://data.cdc.gov/api/views/pqpp-u99h.json) | 2022-10-11 | 2022-10-04 | 2018: 50,288; 2019: 137,368 | 187,656 | 29 | 21 |
| 2022 [duw2-7jbt](https://data.cdc.gov/api/views/duw2-7jbt.json) | 2023-06-15 | 2023-06-15 | 2019: 24,968; 2020: 163,488 | 188,456 | 29 | 21 |
| 2023 [h3ej-a9ec](https://data.cdc.gov/api/views/h3ej-a9ec.json) | 2024-07-15 | 2024-07-10 | 2020: 50,304; 2021: 178,466 | 228,770 | 36 | 21 |
| 2024 [fu4u-a9bh](https://data.cdc.gov/api/views/fu4u-a9bh.json) | 2025-12-04 | 2025-09-11 | 2021: 24,624; 2022: 216,262 | 240,886 | 40 | 22 |
| 2025 [swc5-untb](https://data.cdc.gov/api/views/swc5-untb.json) | 2024-08-23 | 2025-12-04 | 2022: 31,450; 2023: 197,848 | 229,298 | 40 | 24 |

The exact profiles are linked above. Their original response bytes, retrieval times and SHA-256 hashes are indexed in the [retained request log](../research_20261203T022819Z-35c5d659_61f630071b82/record.md#request-provenance). The [retained catalog results](../research_20261203T022819Z-35c5d659_61f630071b82/evidence/catalog.request.json) and [2026 search results](../research_20261203T022819Z-35c5d659_61f630071b82/evidence/catalog-2026.request.json) each contain these six county-edition titles. Those are limited result pages, not the full catalog or proof that no other revision existed.

The Behavioral Risk Factor Surveillance System (BRFSS) reference years form a continuous 2017–2023 span across these editions. The two survey years within each edition reflect questions asked in alternating years. The existence of rows for a year does not mean each measure or county is covered that year. No 2024 or 2025 survey year or pre-January-2017 county edition is established. The [2025 jurisdiction counts](../research_20261203T022819Z-35c5d659_61f630071b82/evidence/coverage-2025.request.json) show Kentucky and Pennsylvania missing from its 2023 subset, not from its 2022 subset. The table uses profile counts, not unique county counts. “Measures described” uses the publisher's descriptions, not cached `measureid` cardinality; for example, the 2024 cache reports cardinality equal to the total row count even for `year`, which has only two values in its frequency table.

## Storage

The 2024 edition is largest by cached row count (240,886 rows), not necessarily by bytes. All six retained CSV HEAD replies returned HTTP 200 with `Content-Length: 0`, without a content encoding or body. That does not measure either an empty dataset or a compressed file. The six profiles and the corresponding catalog entries exposed no named compressed county package or documented byte size. No uncompressed total, compressed total or largest-bytes file is verified. The earlier modeled byte range is not a transfer measurement and is not used here to make a storage decision.

If selected, measure each complete publisher export as retrieved and use ordinary lossless parts if an individual file exceeds GitHub's file limit. Ask about alternative storage if measured aggregate size or a concrete platform constraint makes repository storage impractical even after splitting. Current evidence does not justify filtering, aggregation, external hosting or exclusion. No new approval, credentials or manual work is needed for the tested API route.

## Checks

- The [prior validator](../research_20261203T022819Z-35c5d659_61f630071b82/check.py) passed: 24 receipts, 18 original bodies, six public-domain profiles, six county estimates, 102 year-by-jurisdiction groups, nine Connecticut codes in each checked release and three dictionary records. Its saved-body credential-pattern scan also passed.
- `PYTHONDONTWRITEBYTECODE=1 python3 <this directory>/validate_inventory.py` passed: verified eight original JSON bodies against their receipts and reused six CSV HEAD receipts. It matched the six inventory rows, reconciled the portal timestamps across both metadata formats, and confirmed the source-row totals and reference-year union. It found no documented size in the reviewed metadata. No HTTP request ran, no bulk file was fetched, and no evidence was sanitized. Original edition launch dates and actual compressed and uncompressed sizes were not verified.
