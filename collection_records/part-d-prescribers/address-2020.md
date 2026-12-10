# CMS Medicare Part D prescribers: 2020 address table

This private handoff covers only the 2020 data year for Medicare Part D Prescribers – by Provider. The input was the staged publisher original from private job `20261209T232920Z-5be5a609-16ed25c35af6`. No network request, Release operation, or shared write was made. The original was staged, not published, at collection. The planned Release address in its sidecar is not a verified publication address.

## Outputs

- `parse_cms_part_d_2020.py` adapts the committed 2018 parser at `be8caef80f9b5574e597c8c313394b575a161a58`. It uses only the standard library. This build used Python 3.12.3 and zlib 1.3.
- `address-2020/manifest.json` inventories eleven ordered gzip parts, source receipt hashes, and the dictionary evidence. The parts total 270,833,560 bytes. The largest is 27,097,852 bytes, below the configured 95,000,000-byte ceiling. Each part starts with the same ordered JSON header array. The data rows are ordered arrays of strings. Read the header only once if concatenating the parts.
- `address-2020/verification.json` records full source-to-derived checks and aggregate profiles. `collection_records/part-d-prescribers/address-2020-source-receipts/` contains unchanged local copies of the collection receipt, transfer receipt, and staged sidecar referenced by the manifest.
- `reconstructed-2020.csv` is a private duplicate reconstructed from the derived parts. Do not add it to Git. `build.log` and `cmp.log` record the executed checks.

## Checks

The staged sidecar, collection and transfer receipts, saved CMS 2020 catalog, and the original agreed on the applicable provenance fields. The original's 675,822,659 bytes matched the transfer and catalog byte counts. Its SHA-256 was `46cee933e33cd5b2503f2c8a47bd28b5ca11318f6de1d1d59134bbbd39dc9198`. The eleven ordered part hashes and record ranges passed. All 105,434,700 cells across 1,255,175 records and 84 fields matched the original as text. The reconstructed CSV, including its header, matched the original size and SHA-256 on readback. An independent `cmp` passed. Credential pattern and available environment-secret screening of the decoded parts and their receipts passed.

The observation period is calendar year 2020 according to the dated CMS distribution. The CSV has no row-level date. Geography is the published prescriber address. No geography was filtered, normalized, or attributed to a county. All 1,255,175 NPIs are distinct ten-digit strings. ZIP has 120,473 leading-zero strings and 45 blanks. State FIPS has 224,753 leading-zero strings and 1,130 blanks. All nonblank ZIP and state FIPS values matched the expected ASCII digit widths. The original includes 137 rows whose country label is not `US`.

The saved CMS 2020 catalog links this exact original, the April 2025 by-provider dictionary, and the April 2026 methodology. All three saved responses matched their retrieval hashes and byte counts. All 84 column names were found in the saved dictionary extract. A contemporaneous 2020 dictionary was not verified. This is an offline check of the saved evidence, not a fresh publisher request.

All eleven suppression flag fields and their dependent blank patterns matched the staged profile. The derived table preserves `#`, `*`, and blank strings exactly. All dependent values paired with a nonblank flag were blank, totaling 7,702,609 cells. No withheld value was reconstructed. `Opioid_Tot_Clms` retained 347,133 blanks and 470,735 literal `0.0` values. `Opioid_LA_Tot_Clms` retained 432,770 blanks and 738,838 literal `0.0` values.

Source: Centers for Medicare & Medicaid Services (CMS). No endorsement implied.

## Repeat offline

From a writable private directory, use the read-only repository as the dictionary evidence root. Supply the staged original, and use the archived `collection_records/part-d-prescribers/address-2020-source-receipts/` directory even if the original is subsequently registered as a Release asset. Use `verify` in place of `build` to check an existing bundle. Omit `--reconstructed-csv` to check the reconstructed hash without writing a duplicate CSV.

```sh
/usr/bin/python3 -B /path/to/SubstanceNet/collectors/parse_cms_part_d_2020.py build \
  --repository /path/to/SubstanceNet \
  --original /path/to/mup_dpr_ry22_p04_v20_dy20_npi.csv \
  --receipts /path/to/SubstanceNet/collection_records/part-d-prescribers/address-2020-source-receipts \
  --output address-2020-repeat \
  --reconstructed-csv reconstructed-2020-repeat.csv
```

The registered [derived table](../../snapshots/first-2025-12/row_18/address-2020/manifest.json) is separate from the staged publisher original. Register original publication separately under the existing storage ruling. This handoff does not complete row 18.
