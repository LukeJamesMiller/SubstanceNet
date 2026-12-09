# CMS Medicare Part D prescribers: 2018 address table

This private handoff covers only the CMS Medicare Part D Prescribers – by Provider 2018 table. It does not change the 2017 work or complete row 18. No network request was made.

## Outputs

- `parse_cms_part_d_2018.py` adapts the offline 2017 parser from private job `de0c4589a337` for the 2018 release. It uses the Python standard library. This run used Python 3.12.3 and zlib 1.3.
- `snapshots/first-2025-12/row_18/address-2018/manifest.json` lists the original's GitHub Release asset, publisher URL, retrieval time, observation period, dictionary evidence, and ten ordered gzip parts. The gzip parts total 263,003,531 bytes. The largest is 27,390,607 bytes. Each part starts with the same ordered JSON header array. Read the header once when combining parts; skip it in subsequent parts.
- `snapshots/first-2025-12/row_18/address-2018/part-001.jsonl.gz` through `snapshots/first-2025-12/row_18/address-2018/part-010.jsonl.gz` contain 1,204,935 records with all 84 source fields as ordered arrays of strings. The observation period is January 1 through December 31, 2018. Geography is the published prescriber address, not beneficiary geography. No address was normalized, attributed to a county, deduplicated, or filtered.
- `snapshots/first-2025-12/row_18/address-2018/verification.json` records the full check and aggregate profiles. It does not expose prescriber names or addresses.
- `reconstructed-2018.csv` is a private byte-for-byte reconstruction from the gzip parts. It duplicates the published original and is not intended for Git. `build.log` records the successful run. `build-initial.log` records the initial preflight mismatch: the staging sidecar still says `staged only`, while the published sidecar says `published Release asset`. The parser checks that expected transition and compares the remaining staging fields exactly.

## Verification

The local original was 652,962,830 bytes and its SHA-256 was `45df94324257e77b3b6e3f68a6b3d5dfe3110af09b21bd1e1dbb59716dfb974a`, matching the snapshot manifest, collection receipt, and published sidecar. All ten part checksums and contiguous record ranges passed. Every stored gzip record was read back and its 101,214,540 cells matched the source fields in order. The reconstructed CSV, including the header, has the original SHA-256. An independent `cmp` against the local original also passed. The saved collection profile and credential screening passed.

The table retains 1,204,935 distinct, nonblank 10-digit NPIs. State FIPS has 215,340 leading-zero strings and 1,439 blanks. ZIP has 117,468 leading-zero strings and 212 blanks. No nonblank NPI, state FIPS, or ZIP has an unexpected width or nondigit. The table keeps all published geography labels, including 321 records whose country label is not `US`.

## Dictionary and suppression

The saved CMS 2018 resource catalog links the exact data file, April 2025 RY25 by-provider data dictionary, and April 2026 RY26 current methodology. The catalog JSON and both PDFs matched their saved retrieval hashes and sizes. All 84 source column names appeared in the saved dictionary extract. The dictionary identifies the prescriber address lines as reported in NPPES. Its suppression definitions support the eleven flag/dependent-field mappings in the manifest. The `Othr_Sprsn_Flag` definition uses legacy names in its description; its heading uses the published column names. This is later documentation linked by CMS for 2018, not verification of a contemporaneous 2018 dictionary.

The methodology describes blank suppressed values and both primary and complementary suppression. The reviewed descriptions do not map the literal `#` and `*` to reasons in the 2018 file. The parser retains both literals and does not infer withheld values or the reason for any individual blank. All flagged dependent fields were blank, totaling 7,206,923 cells. `Antpsyct_GE65_Bene_Suprsn_Flag` had 740,634 `*` values and 464,301 blanks; the earlier collection profile did not list it because of its distinct spelling. The dictionary describes suppression for 1–10 opioid claims. `Opioid_Tot_Clms` had 341,734 blanks and 391,108 literal `0.0` values. `Opioid_LA_Tot_Clms` had 448,862 blanks and 657,570 literal `0.0` values. Source blanks and zeros are distinct in the derived table.

## Repeat offline

For this exact bundle, use a read-only checkout at `2a7f0b80c95ce6144cc0aa991b8fde7161674f71` as the repository and the saved GitHub Release original. Run from a writable private directory. `build` refuses to overwrite an existing bundle. `verify` reads an existing bundle without modifying it. Omit `--reconstructed-csv` to verify the reconstructed hash without writing a duplicate CSV.

```sh
python3 -B /path/to/SubstanceNet/collectors/parse_cms_part_d_2018.py build \
  --repository /path/to/SubstanceNet \
  --original /path/to/mup_dpr_ry21_p04_v20_dy18_npi.csv \
  --output row18-2018-repeat \
  --reconstructed-csv reconstructed-2018-repeat.csv

python3 -B /path/to/SubstanceNet/collectors/parse_cms_part_d_2018.py verify \
  --repository /path/to/SubstanceNet \
  --original /path/to/mup_dpr_ry21_p04_v20_dy18_npi.csv \
  --output row18-2018-repeat
```

Integrate the program, handoff, manifest, verification receipt, and ordered gzip parts together. Keep the reconstructed CSV and logs private. The published original remains in the approved GitHub Release storage under Q-030.
