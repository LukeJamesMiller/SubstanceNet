# Historical HRSA health center site files

The Internet Archive provided the two initially verified files from HRSA’s direct health center download. These are snapshots of **sites**, not patients or county totals. No records were carried forward.

| File | Warehouse record create date | Archive capture (UTC) | Whole bytes | Distinct site IDs | Named fields |
|---|---|---|---:|---:|---:|
| [Excel workbook](wayback-xlsx-20210318-original.json) | 2021-03-17 | 2021-03-18 00:41:04 | 5,387,116 | 15,022 | 66 |
| [CSV](wayback-csv-20251117-original.json) | 2025-11-16 | 2025-11-17 02:26:18 | 13,583,750 | 18,640 | 55 |

Both responses matched the archived publisher content lengths, CDX payload digests and retrieval SHA-256 hashes. Each file has one internal refresh date and covers the 50 states and DC, with additional areas listed in the profiles. The CSV has a trailing comma only in its header. Each data record has exactly 55 fields. No empty field was appended to any record.

The receipt `body` paths identify the private acquisition workspace. Stable processing copies retain HRSA’s filenames under `/mnt/substancenet_data/hrsa-sites/first-2025-12/<warehouse-date>/`. Both originals are registered in the [row 28 snapshot manifest](../../../snapshots/first-2025-12/row_28/manifest.json). Keep capture, refresh and agent retrieval times separate.

Owner control `f03bcd13` authorizes historical archive recovery. The [row 28 access record](../../../access_test/row_28/research_20261203T022819Z-35c5d659_498793f20be4/record.md) records the direct-file notice, not the locator API license. The [archived terms evidence](ia-terms-metadata-response.json) concerns access through the Internet Archive; it does not license HRSA’s data. Cite Internet Archive as the recovery route. Luke accepted the archive access conditions in Q-041. The sidecars cite the Internet Archive and identify the original HRSA addresses. The CDX responses list capture leads, not additional verified observation dates.

The [local reconstruction checks](parsed-table-checks.json) cover every parsed field in both address tables. The workbook also has a two-column dictionary sheet with 67 non-header rows. The parser preserves workbook date serials, rather than storing a derived calendar date in place of the original field. Run `python3 collectors/parse_hrsa_sites.py /mnt/substancenet_data/hrsa-sites/first-2025-12 NEW_OUTPUT_DIRECTORY` to reproduce the private tables. The three checked outputs are staged under `/mnt/substancenet_data/hrsa-sites/parsed-20261210/`. No county assignment was made. The snapshot contains both originals and the three checked tables. To reproduce the tables from Git, place each original under its warehouse-date directory before running the parser. The dates describe two site inventories only. Other as-of dates are not represented.

## January 2022 site inventory

The [January 21 workbook](../../../snapshots/first-2025-12/row_28/2022-01-21/) adds 15,767 sites at a third warehouse refresh. The workbook has 66 native site fields and a 67-row dictionary. All fields reconstruct. Its [profile](sites-20220121165227-profile.json) reports 15,325 federally qualified health centers and 442 look-alike sites by site type. These are site records, not distinct parent organizations. The [April 29 CSV request](sites-20220429160614.json) returned HTTP 200 but stopped at 7,995,392 of 12,924,522 bytes. No April records were registered. The archive capture dates alone establish no observation dates. Next: test the indexed 2023 and 2024 files for missing inventories.
