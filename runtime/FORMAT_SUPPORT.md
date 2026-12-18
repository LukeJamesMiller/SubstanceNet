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

Sign in to the droplet as `substancenet`. Keep the agent stopped. Download the [Linux update ZIP](SubstanceNet_Agent_Update.zip) directly from GitHub. This archive includes the deployed sources from `73274a908926c5c1b4f23756780258f69c8909b7` and the merge bases from `57ac692a30304d8a278b899c663292c9eb77493d`. The ZIP entry point is [format_zip_main.py](tools/format_zip_main.py).

```bash
(
  set -e
  cd "$(mktemp -d "$HOME/substancenet-update.XXXXXXXX")"
  echo "Installation directory $PWD"
  curl -qfsSL --retry 3 -o SubstanceNet_Agent_Update.zip https://raw.githubusercontent.com/LukeJamesMiller/SubstanceNet/main/runtime/SubstanceNet_Agent_Update.zip
  echo "5e0bef46f1b5b933ea2a03b89642e9ffbe97e90d3e500d27f0dfe3fbb930396d  SubstanceNet_Agent_Update.zip" | sha256sum -c -
  python3 -IB SubstanceNet_Agent_Update.zip --apply
)
```

Replace `--apply` with `--check` for a dry run. Keep the printed backup path. Pass `--rollback /absolute/backup/path --apply` to restore that backup. The installer checks the stop marker, controller locks, file hashes and Python syntax. It saves each replaced file before writing. It rejects conflicting local edits and leaves owner controls, data, receipts and spending unchanged.

## Dependencies

The installer reports available readers. It makes no changes to installed packages. The data interpreter is `~/substancenet-parquet/bin/python`. The production environment uses PyArrow 20.0.0 and xlrd 2.0.2. The preview tools use openpyxl and pypdf. FileGDB needs GDAL with OpenFileGDB in the data interpreter or in `/usr/bin/python3`. GIS preview uses `ogrinfo` from gdal-bin. Resolve any missing dependency before processing the affected format.

Run the offline tests with the existing data environment, controller modules and unchanged repository modules on the Python path. Use the runtime modules first. The disposable installer tests require Linux. The bind-mount integration check needs an isolated mount namespace and a separate filesystem.
