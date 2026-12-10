# Row 47: 2020–2024 American Community Survey Summary File county tables

## Scope and finding

Source: U.S. Census Bureau, 2020–2024 American Community Survey 5-Year Estimates, Detailed Tables. Cite the specific Detailed Table ID when using its values. The observation window is January 1, 2020 through December 31, 2024. The geographic vintage is 2024. This is not five independent annual observations.

The candidate includes 28 parsed tables out of 1,199 in the whole national ZIP. The ZIP, geography file and shell file remain whole and unmodified. The parser verified their SHA-256 hashes and sizes against the registered originals. It reconciled the saved publication receipt for all nine assets. It did not make a new remote availability, download, or terms request. Local input size was 12,467,131,251 bytes. The parser did not rehash the split parts separately because it used and hashed the staged whole ZIP. The noncounty data are available through the same published originals and are not emitted as county records.

## How to read the candidate

- `batch/shared/county-geography.parquet` holds every published geography field for the 3,222 Census `SUMLEVEL=050`, `COMPONENT=00` rows. The roster exactly matches the row 1 codes for vintage 2024. It includes 78 Puerto Rico municipios and nine Connecticut planning regions; the candidate does not harmonize vintages. Join a table's exact `GEO_ID` to this file. For a five-digit native county code, concatenate the text fields `STATE` and `COUNTY`. Do not strip leading zeros or use names as keys.
- `batch/shared/table-shells.parquet` holds all 28,626 rows of the publisher's shell in source order. This includes outline-only rows with a blank `Unique ID`, and all native label, universe, title, indentation and type values. `batch/shared/table-catalog.json` is the variable crosswalk. It links every native field to its one-based data-row position in the shell, excluding the header from the count. Use those positions and the shell ID together to retain the full indentation and label path. `Type` is a publisher data type, not a uniform unit. Units are table-specific. Preserve the source title, universe and label; do not infer a unit from `int` or `float`.
- `batch/<TABLE_ID>/county.parquet` is a wide, all-string table in native field and source row order. Estimate and margin-of-error field names are unchanged. They remain separate in a long-form view. Read release and period metadata from the corresponding `receipt.json`. A catalog entry alone does not mean a table has been parsed.
- For all 1,199 members, the ZIP header inventory contains 28,437 estimate fields and 27,990 margin-of-error fields. All estimate and margin fields have a publisher shell ID. There are 447 estimate IDs without a published margin field across 111 tables. Do not fill those fields.
- The 28 candidate tables contain 83,671 county table records, 1,623,259 estimate cells, and 1,613,593 margin cells. They retain 2,360 estimate spellings of `-666666666`, 2,360 margin spellings of `-222222222`, and 19,371 margin spellings of `-555555555`. No blank or other marker-like field spelling was found by the audit rule in this batch. The audit counts literal spellings; it does not map each code to a substantive flag. Use publisher documentation to establish flag meanings. Do not coerce or reconstruct these values.
- Two completed tables (`B12007A` and `B98014`) have no published county rows. `B08503` has 3,199 county rows. `B07004H` has 3,144. Read the exact absent identifiers in the corresponding receipts. Nothing was filled. The 10,887,235 noncounty rows traversed in these 28 members remain in the national ZIP.

## Repeat or resume locally

Use Python 3.12 and PyArrow 20.0.0. The existing `~/substancenet-parquet/bin/python` is suitable. Use a private working directory on `/mnt/substancenet_data`. Use the three verified whole originals from `/mnt/substancenet_data/substancenet-release-staging/first-2025-12/acs-summary-file/2024`, or use another directory with the same filenames and hashes. If acquiring the ZIP from permanent storage later, rejoin its seven registered parts using the Git-tracked `5YRData.zip.reassembly.json` and its reassembly instructions. Keep the originals read-only to the parser.

```sh
REPO=/home/substancenet/SubstanceNet
ORIGINALS=/mnt/substancenet_data/substancenet-release-staging/first-2025-12/acs-summary-file/2024
PYTHON="$HOME/substancenet-parquet/bin/python"
"$PYTHON" -B ./parse_acs_2024_counties.py \
  --repository "$REPO" --originals "$ORIGINALS" --output batch --limit 24
"$PYTHON" -B ./verify_acs_2024_candidates.py \
  --batch batch --parser parse_acs_2024_counties.py --plan integration-next.json
```

The first command continues in sorted table-ID order. It writes up to 24 new tables by default and accepts a limit of 1–64. To use a new workspace without previously processed tables, supply explicit IDs with `--tables` from `remaining_table_ids` in `integration-plan.json` after excluding any other already indexed IDs. Keep it a bounded batch. Parsing hashes the three immutable inputs once per invocation, not once per table. The private output path must be a subdirectory of the current working directory. There is a 5 GB free-space reserve plus a per-member allowance. No credentials are required for this offline operation.

Each completed table directory and `shared/` are exposed atomically, after the output round trip and receipt. A `.pending-*` directory is not a candidate. An interrupted invocation may leave verified table directories even if `last-invocation.json` is absent or stale. Resume with the same parser bytes and original hashes. The tested resume revalidated four finished directories by receipt hash and added four new tables without rewriting any finished output. Do not bypass a mismatched receipt, modify an existing original, or start the same output directory concurrently.

## Coordinator integration

1. Review `parse_acs_2024_counties.py`, `verify_acs_2024_candidates.py`, and `integration-plan.json`. Install the two scripts under `collectors/` without changing their bytes during this integration. Place this guidance under `collection_records/acs-summary-file/`. The plan binds the parser and the three originals to the published receipt and row 1 reference hashes. The candidate table files were checked against `batch/` after reading Parquet back, and the helper screened the logical output, raw candidate payloads and scripts for credential indicators. Reuse these checks while the candidate bytes and relevant code stay unchanged.
2. For each `candidate_files` entry, use `relative_to_batch` under `batch/` as the source path. The key supplies the exact repository destination under `snapshots/first-2025-12/row_47/2020-2024/`. Verify source size and SHA-256 before copying. Require a new destination or an identical already registered file. Compare SHA-256 after copying. Do not copy `last-invocation.json`, pending directories, or originals into Git. The shared dictionary is registered only once. There are 60 candidate files totaling 16,221,369 bytes, including receipts.
3. Insert the copied paths and hashes in `snapshots/first-2025-12/row_47/manifest.json` under `files`, with keys relative to `row_47/`. Preserve every earlier edition and original entry. The coordinator can then run `/usr/bin/python3 -B collectors/index_changed_source.py first-2025-12 row_47` from the repository root to update the snapshot manifest using the existing source-scoped check. No manifest or publication action was performed by this worker.
4. Keep row 47 in progress. Queue the 1,171 still-unparsed members of this edition. Reuse the proven parser and update the issue counts from completed receipts. This batch does not close gaps in other ACS editions. Keep the existing staged originals until the coordinator completes the applicable publication and storage lifecycle checks.

## Execution evidence

The first run (`first-attempt.log`) produced 24 requested partitions. The second run (`resume.log`) checked four existing partitions and added four. Each run reconciled the registered originals, validated the 2024 county roster, and checked all 1,199 member headers against the full table-shell inventory. Each parsed member was read to EOF through its ZIP CRC check. For every emitted table, canonical native field order, rows and string values reconstructed from Parquet to the same SHA-256 as the selected source rows. Only line-break encoding was normalized in the reconstruction digest. The original bytes were not altered. The separate offline candidate check generated `integration-plan.json`. No collection-wide check ran. Publisher-wide suppression flag semantics were not verified.

The shared checkout advanced independently during the job. Its six relevant snapshot-index entries for the row 47 manifest, publication receipt, three registered input records, and the row 1 reference matched at the assigned base and final observed HEAD. This worker made no repository writes.
