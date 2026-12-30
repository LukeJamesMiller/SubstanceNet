# CMS Medicare Part D prescribers: 2017 address table

This is a private handoff for integrating the 2017 address table. It neither publishes files nor completes the other years of row 18. The Centers for Medicare & Medicaid Services (CMS) published the original `mup_dpr_ry21_p04_v20_dy17_npi.csv`. The original stays in the approved GitHub Release storage under Q-030. Its asset, publisher URL, original retrieval time, release, and hashes are in `snapshots/first-2025-12/row_18/address-2017/manifest.json`. No network request was made for this derivation.

## Output and reading order

- `parse_cms_part_d_2017.py` builds or verifies the address table from the saved original. The program uses the Python standard library. This run used Python 3.12.3; `snapshots/first-2025-12/row_18/address-2017/manifest.json` also records the zlib version and the program hash.
- `snapshots/first-2025-12/row_18/address-2017/manifest.json` lists the 10 ordered gzip parts, inclusive logical row ranges, sizes, and SHA-256 hashes. The parts total 255,258,072 bytes. The largest part is 27,575,252 bytes. Each part is independently readable and begins with the same ordered header. Read the header once when combining parts and skip the header on later parts.
- `snapshots/first-2025-12/row_18/address-2017/part-001.jsonl.gz` through `snapshots/first-2025-12/row_18/address-2017/part-010.jsonl.gz` contain 1,162,898 records, each with all 84 source cells as an ordered array of strings. No address was normalized, deduplicated, assigned to a county, or dropped. Source blanks are `""`. Literal source values, such as `"0.0"`, `"#"`, and `"*"`, are unchanged. The data period is January 1 through December 31, 2017. Native geography is the prescriber address, not a beneficiary location.
- `snapshots/first-2025-12/row_18/address-2017/verification.json` records the checks and aggregate profiles. It contains no prescriber names or address values.

## Validation and source caveats

The local original matched the published sidecar and snapshot manifest: 631,867,428 bytes and SHA-256 `90851551a3726ae6fa95ab4589c965cbb564a0323a9a2410a52a6a434a899451`. The source collection record and sidecar agreed on the original hash and release metadata. Independent reading of every stored gzip record matched every original logical field in order. A CSV rebuilt from the stored fields matched the full original SHA-256, including its header. The two first-100 digests and the prior job's identifier, flag/dependent-field, and opioid blank profiles also matched. Every part's size, checksum, and contiguous range passed. Screening read-back part contents and generated JSON for credential indicators passed.

The table contains 1,162,898 distinct 10-digit NPIs. It retains 206,170 leading-zero state FIPS strings and 115,217 leading-zero ZIP strings, as well as 1,063 blank state FIPS strings and 52 blank ZIP strings. No nonblank identifier had unexpected width or nondigits. Source state and country labels remain unchanged, including 166 records whose country label is not `US`.

All 11 literal suppression flag columns and their dependent fields are recorded in `snapshots/first-2025-12/row_18/address-2017/manifest.json`. In this file, every `#` or `*` flag has blanks in all its mapped dependent fields, totaling 6,919,905 flag-associated blank cells. No value was inferred. `Opioid_Tot_Clms` has 328,557 blank strings and 342,510 literal `0.0` values. `Opioid_LA_Tot_Clms` has 446,032 blank strings and 608,573 literal `0.0` values. The address table does not assign a reason to an unqualified blank, even where later CMS documentation describes suppression for a measure. The earlier collection profile did not count `Antpsyct_GE65_Bene_Suprsn_Flag` because its spelling differs from the other flag names. The full-table profile includes it and records 710,961 `*` and 451,937 blanks.

The locally saved April 2025 CMS RY25 by-provider dictionary PDF matched its saved retrieval hash. Its saved text contains all 84 exact 2017 field names. Its address, NPI, ZIP, and flag-dependent definitions are consistent with the mapping used here. The definition for `Othr_Sprsn_Flag` mentions legacy names `other_claim_count` and `other_drug_cost`; its title uses the actual header names. Later documentation describes blanks used for suppressed opioid claims and related measures. This is corroborating documentation, not a verified dictionary for the 2017 release. It does not justify converting any source blanks in this address table.

## Repeat offline

Run from a writable private directory. For verification of this exact bundle, use a read-only checkout at `934658bccd9cfce40f6c1bdcfe675e0d42085bd2` for `--repository`. Its pre-integration source manifest hash is part of the recorded provenance. It contains the row 18 snapshot manifest, sidecar, and collection record. Provide the local byte-for-byte copy of the original from staging or the approved release. The build refuses to overwrite an existing output directory and writes the output manifest only after verification succeeds. The verification command rechecks an existing bundle without writing. The optional `--prior-receipt` argument rechecks the prior aggregate prefix profiles; both prefix digests are always checked.

```sh
python3 -B /path/to/SubstanceNet/collectors/parse_cms_part_d_2017.py build \
  --repository /path/to/SubstanceNet \
  --original /path/to/mup_dpr_ry21_p04_v20_dy17_npi.csv \
  --output row18-2017-repeat

python3 -B /path/to/SubstanceNet/collectors/parse_cms_part_d_2017.py verify \
  --repository /path/to/SubstanceNet \
  --original /path/to/mup_dpr_ry21_p04_v20_dy17_npi.csv \
  --output row18-2017-repeat
```

Integrate the program, ordered parts, manifest, and verification record together. Keep each part's basename unchanged or update its manifest entry. Keep original publication metadata separate from the derived output. This run did not investigate other annual files or source-wide completion.
