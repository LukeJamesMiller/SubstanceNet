# Native format support for the stopped master

This change targets the installed Next Review 04 controller and the existing private master. The runtime paths mirror the owner's home directory. The supervisor keeps the existing assignment ID and ledger. The instructions take effect when the owner next starts the controller.

## Agent actions

1. Run `format_coverage`. Compare unresolved table IDs with saved jobs and the actual conversion dispatcher. Reuse accepted outputs.
2. Both Astra and Sol can inspect the assigned file. Only Astra can start a production conversion. Run `inspect_source` on a retained input if its layout is unclear. Select a member by its exact name. Use `!` between nested names.
3. Queue eligible table IDs through `start_conversion`. Use normal admission for a missing job. Retry only the failed or held IDs in the same group. Resume an existing request by its receipt.
4. Keep the native fields, identifiers and positions. Write Parquet and the direct source map. A preview or a planned job earns no completion credit.
5. For ambiguous tables, compare the source, archive members and retained receipts. Correct the binding or reader. Record a specific blocker when evidence is missing. Use the existing five-attempt rule.

## Reader coverage

| Input | What the agent can do |
| --- | --- |
| XLS and XLSX | Read BIFF8 cell types, cached values, formula payloads and sheet coordinates. Keep the existing IRS and XLSX readers. Detect Census List 1 by column headings, county codes and the footer. Save one-based bounds in Parquet schema metadata under `substancenet_worksheet_layout` and in the table validation record. Preserve every native row. |
| CSV, TSV, TAB, TXT and PSV | Use the recorded delimiter and encoding. Recognize the two Gazetteer layouts. Preserve codes and leading zeros. |
| Fixed-width records | Use native field widths for the NOAA county series, including the final December field. Keep the existing fixed-width and FBI readers. |
| JSON, JSONL, NDJSON and XML | Read objects, arrays, metadata, line records and bound XML members. Keep repeated items and native positions. |
| ZIP, TAR, GZIP and TAR.GZ | Inspect listings and nested members. Stream selected data. Read ACS sequence partitions and geography files using the census selectors. Match archive summaries to accepted outputs before admitting new work. |
| FileGDB and Shapefile | Read the selected HUD geodatabase layer, feature IDs, attributes, geometry in WKB and CRS. Inspect other GIS layers with GDAL. |
| PDF | Inspect page text and identify supporting documents or HTTP metadata. Table extraction from an arbitrary PDF requires a confirmed layout. |
| Parquet and SQLite | Read Parquet schema and file counts. Inspect local SQLite catalogs read-only. Use retained evidence for accepted tables. |

## Installation

Use the owner installer on the stopped machine. For a source checkout, stage the changes below in a separate directory. Use the reviewed baseline for the merge bases. This does not switch the working tree.

```bash
set -eu
repo="$HOME/SubstanceNet"
git -C "$repo" fetch origin refs/heads/codex/native-format-support
rev=$(git -C "$repo" rev-parse FETCH_HEAD)
stage=$(mktemp -d)
mkdir "$stage/base"
git -C "$repo" archive "$rev" AGENTS.md FORMAT_MANIFEST.json runtime | tar -x -C "$stage"
git -C "$repo" archive 57ac692a30304d8a278b899c663292c9eb77493d AGENTS.md runtime | tar -x -C "$stage/base"
python3 "$stage/runtime/tools/apply_format_support.py" --check
```

Use `--apply` on the same installer to install. Keep the printed backup path. Pass `--rollback /absolute/backup/path --apply` to restore that backup. The installer checks the stop marker, controller locks, file hashes and Python syntax. It saves each replaced file before writing. It rejects conflicting local edits and leaves owner controls, data, receipts and spending unchanged.

## Dependencies

The installer reports available readers. It makes no changes to installed packages. The data interpreter is `~/substancenet-parquet/bin/python`. The production environment uses PyArrow 20.0.0 and xlrd 2.0.2. The preview tools use openpyxl and pypdf. FileGDB needs GDAL with OpenFileGDB in the data interpreter or in `/usr/bin/python3`. GIS preview uses `ogrinfo` from gdal-bin. Resolve any missing dependency before processing the affected format.

Run the offline tests with the existing data environment, controller modules and unchanged repository modules on the Python path. Use the runtime modules first. The disposable installer tests require Linux. The bind-mount integration check needs an isolated mount namespace and a separate filesystem.
