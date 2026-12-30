# Restoring the BLS quarterly By Area archives

The [source manifest](../../snapshots/first-2025-12/row_35/manifest.json) indexes eight unchanged ZIP archives. The Bureau of Labor Statistics is the publisher. Luke transferred the originals to Google Drive. The sidecars give the public Drive download address, file ID, publisher address, size, hash and actual Drive retrieval time. The precise publisher retrieval time is unknown.

From the repository root, run `python3 collectors/qcew_by_area.py first-2025-12 2025-12`. Allow at least 3.3 GB of local storage for all eight original ZIPs. The program stores local copies under `~/.substancenet-drive/<Drive file ID>/`. It checks a restored copy against the receipt before using it. It does not replace an existing verified copy or its retrieval receipt. No Google account credential is needed for the public attachments. The QCEW access record identifies the product-specific CC0 declaration.

The coverage check uses the archive inventory and the Autauga County CSV. It is not an enumeration of all county-industry observations. Do not treat a numeric zero as proof of disclosure: retain the disclosure fields with the values. Neither the required predecessor nor the 2023 ZIP is registered.

## Restoring BLS Local Area Unemployment Statistics

Run `python3 collectors/laus_county.py first-2025-12 2025-12` from the repository root. The [source manifest](../../snapshots/first-2025-12/row_34/manifest.json) identifies nine external originals. Allow 344 MB for local originals and 106 MB for the compressed derived tables. The collector verifies prior transfers and uses the same private directory as the quarterly By Area collector. The derived tables are partitioned by state code; the source row number preserves their original order. Footnote codes accompany the raw, padded value cells. No date filter is applied to the original county file.

For row 35, run `python3 collectors/parse_qcew_area.py first-2025-12` to parse the next partition in archive order. Each `-values.csv.gz` is a long table. Join its context ID to the matching `-context.csv.gz` for the original area, ownership, industry, size, titles and three disclosure codes. Context IDs are local to a partition. The check file identifies the source members and input hashes. Check free space before running another partition: the first 72 members produced about 45 MB compressed.
