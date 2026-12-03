# Row 18: CMS Medicare Part D prescribers storage audit

**Ready for access by the previously tested public API. Storage ruling recommended under section 2.9.** This is an offline scope and sizing audit. No documentation or data were refetched. No collector, bulk data, release asset, or storage allocation was created.

## What the receipts cover

The [original access record][record] establishes the terms and the provider-level route. The source is CMS [Medicare Part D Prescribers - by Provider][product]. Its observations are annual provider summaries keyed by NPI. The provider ZIP is not the beneficiary county. The separate provider-and-drug product is not included in this inventory. The [CMS methodology][methodology] distinguishes those products. Row 16 publishes county rates; it does not preserve provider observations.

The retained [CMS catalog][catalog] has 12 annual CSVs and 12 corresponding dated APIs for data years 2013–2024. It also lists one `latest` API alias. The alias is not a second file. No data year 2025 was listed. All 12 dated CSV entries show modification on August 3, 2026. The dates embedded in titles track data-year labels, not independently verified publication dates. Do not read the candidate's October lead as a verified schedule.

The [inventory](inventory.csv) gives the exact CSV, dated API and resource endpoint addresses for every listed year. It joins the file address from the catalog to the size advertised by the [CMS resource endpoint for that year][resources-example]. It includes request receipt paths, timestamps and metadata-body hashes. The saved 2024 bulk HEAD was HTTP 200 with no `Content-Length`. Its zero recorded body bytes do not measure the CSV. The 2024 API test was a 145-byte response with one provider and six requested fields, not a complete provider record or a row count. Both tested opioid measures store the string `"0"`. No original annual CSV byte count, checksum, full row count, geographic roster or compression ratio was measured.

| Data year | CSV advertised bytes | Scope note |
|---|---:|---|
| 2013 | Not checked | Outside the data period. |
| 2014 | 579,596,506 | Current reissue of the latest verified pre-2017 data year. Not the original release. |
| 2015 | Not checked | Outside the data period. The first publication date is unverified. |
| 2016 | 615,073,458 | Outside the data period. No evidence that its release preceded January 2017. |
| 2017 | 631,867,428 | In-period data year. |
| 2018 | 652,962,830 | In-period data year. |
| 2019 | 671,751,347 | In-period data year. |
| 2020 | 675,822,659 | In-period data year. |
| 2021 | 694,392,872 | In-period data year. |
| 2022 | 737,566,989 | In-period data year. |
| 2023 | 761,185,821 | In-period data year. |
| 2024 | 786,130,236 | In-period data year. Largest listed file with a saved size receipt. |
| 2025 | Not listed | No file, size or date verified. |

The **eight currently listed in-period provider CSVs total 5,611,680,182 advertised bytes** (5.61 GB; 5.23 GiB). Adding the **current 2014 reissue** would make nine CSVs totaling **6,191,276,688 advertised bytes** (6.19 GB; 5.77 GiB). This is a sizing scenario, not a choice to substitute the reissue for the predecessor. The ten resource receipts also list 11 distinct associated PDFs and workbooks totaling 822,440 advertised bytes. They are not provider observation CSVs and are not included in either subtotal. Their inclusion in this count is not a scope decision.

The [CMS August 18, 2016 announcement][2014-announcement] documents the 2014 data release. The verified public evidence is an explicitly sanitized newsroom response, not an original dataset download. CMS documents later revisions affecting old periods, including suppression revisions. The historical inventory is not exhaustive. The original predecessor address, bytes and hash, any later pre-2017 edition, and exact scope and sizes of releases first published or superseded during 2017–2025 remain unverified. Thus neither subtotal is a complete budget for all releases in the specification. A current-period distribution is not an original publication vintage. Leave unresolved years and versions visibly unresolved.

## Section 2.9 storage options

| Option | What it preserves or leaves out |
|---|---|
| (a) Filter | Example: omit the two lag years, 2017 and 2018. That drops two entire CSVs and 1,284,830,258 advertised bytes, before considering the predecessor. It loses the input for the specified early lags. An opioid-only column projection would instead drop other original fields and break byte-for-byte preservation. A filter to positive published opioid counts would remove observed zeros as well as rows with no released count. The one-provider test proves that the positive-count filter would remove at least one observation, but national row and byte savings are unknown. These are scope changes, not download methods. |
| (b) Aggregate | Keep only a prescriber ZIP-year or county-year table. It drops NPI-level variation, source provider rows, addresses, other measures and row-level suppression markers. A county version would also require a separate attribution decision. ZIP or county aggregation cannot recover a suppressed count and should not imply equivalence to the published row 16 county series. Output size and row counts are unmeasured. Replacing originals needs an explicit exception. |
| (c) Host outside tracked Git using GitHub Release assets **(recommended)** | Keep one unchanged CSV per asset, with no loss of periods, rows or fields from the selected and verified releases. Keep the collector, provenance, source and release addresses, byte counts and SHA-256 manifest in Git. A single release could contain the eight measured in-period files, or split release groups by vintage as needed. Include the actual predecessor only after verifying its identity and size. Do not use the API projection as a substitute for original CSV bytes. |
| (d) Leave this source out | Drops all annually published provider-level observations in row 18. It leaves row 16 county rates as a separate candidate, not a replacement for ZIP- or provider-level analysis. |

[GitHub's repository guidance][git-limits] blocks tracked files above 100 MiB and strongly recommends keeping repositories under 5 GB. Each of the ten sized files is above the individual tracked-file limit. Splitting the eight in-period files into 99 MiB pieces would take 59 parts, or 65 if the current 2014 reissue were included. It does not reduce the byte count before Git compression. Actual Git pack size was not measured and cannot be inferred from uncompressed CSV totals. The recommendation to keep raw files out of regular Git is not a claim that the total necessarily hits a hard Git repository cap.

[GitHub Release asset guidance][release-limits] gives **under 2 GiB per asset** (strictly under 2,147,483,648 bytes) and up to 1,000 assets per release. The largest sized CSV is 786,130,236 bytes, leaving 1,361,353,412 bytes to the 2 GiB threshold. Eight or nine single-file assets fit this plan; the 2 GiB threshold applies per file, not to the release total. The platform constraints are planning inputs consistent with the existing row 56 transfer plan. They were not refetched or live-tested here. Q-024 governs row 56 only, not row 18.

If Luke authorizes Release assets and selects row 18, rediscover the official file addresses and distinguish data years from actual publication vintages before collection. Stage the original bytes outside the Git checkout. Measure and hash each original, verify actual sizes against the asset limit, and verify publicly retrievable asset bytes against the source SHA-256 before declaring publication complete. Run the size check again when an unseen file is identified. Record discrepancies, missing vintages and any real platform failure. If a later file exceeds the cap, split it losslessly only within the authorized storage plan, and record part order, lengths, hashes and the whole-file hash. Never clip an original or publish a replacement projection to pass a size check.

## Offline checks

Run `python3 audit_receipts.py inventory` to regenerate the address and size inventory and `python3 audit_receipts.py checks` to repeat the [checks](checks.txt). The inventory is derived metadata, not a snapshot table. The checks validated the catalog hash, all ten resource receipts, the HEAD and API records, the sanitized historical evidence, scope counts and size arithmetic. An initial check used the wrong sanitization metadata fields. An intermediate edit left a stale field reference. The corrected reader passed against the nested receipt. A separate first-pass assertion expected numeric zero; the saved JSON has string `"0"`. The final validation retained the source type. No network, collection, asset transfer, platform capacity or complete source coverage checks ran. This supplement does not replace the coordinator's phase-wide checks.

[record]: ../research_20261203T022819Z-35c5d659_70da8b8920f1/record.md
[product]: https://data.cms.gov/provider-summary-by-type-of-service/medicare-part-d-prescribers/medicare-part-d-prescribers-by-provider
[methodology]: https://data.cms.gov/sites/default/files/2026-05/MUP_DPR_RY26_20260421_Methodology_508.pdf
[catalog]: https://data.cms.gov/v1-1-data.json
[resources-example]: https://data.cms.gov/data-api/v1/dataset-resources/2d38b6fd-f7a9-4edd-98f6-06ae3b4d1b8c
[2014-announcement]: https://www.cms.gov/newsroom/fact-sheets/updated-prescriber-level-medicare-data
[git-limits]: https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github
[release-limits]: https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases
