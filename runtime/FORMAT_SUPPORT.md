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

## Recovery for a blocked reservation and reporting conflict

The cumulative [Linux ZIP](SubstanceNet_Agent_Merge.zip) includes the native readers, prompts, request sizing and report synchronization. Use this package on the stopped installation.

- On the December 18 installation, the installer checks all four installed SHA-256 digests as a group. It applies the [reviewed edits](tools/reader_merges.json) to the installed converters in memory. The edits keep the source-specific handlers, CMS occurrence links, and local reader constants. The file contains only the changed code and line ranges. Each range uses a zero-based start and an exclusive stop.
- The installer computes the original and updated reader fingerprints from the two versions of the actual installed module. It checks the mappings with the Parquet interpreter before writing. Existing reader keys continue to identify completed work. A subsequent installation checks the saved backup and the installed bytes before skipping the edits.
- For earlier installations, the installer checks the four converter modules against both the root checkout and the runtime source at GitHub revision `7fa87fba70cd8130b39753bebfe55d8bee683061`, using the original runtime source at `57ac692a30304d8a278b899c663292c9eb77493d` as the pre-update baseline. It can preserve independent local edits. It prints the installed SHA-256 if an overlap prevents installation.
- Missing reader helpers and unmodified earlier dependencies are restored from verified sources. Local variants are retained. The installer imports the staged readers and checks five routes before updating live modules.
- After a refused reservation, the controller keeps the input bound and uses the installed pricing code to fit the output to the recovery, run and project limits. It reserves the full adjusted request before it sends the same output limit to the model. It keeps the original pending amounts. When the previous conversation leaves too little room for a reply, the controller can shorten the context once and retry admission.
- The installer can synchronize report history with GitHub while the controller is stopped. It saves private copies of the affected runtime mirrors and contract, preserves non-overlapping edits, and keeps overlapping mirror edits in the printed backup folder. It stops on conflicting owner instructions, staged files or unrelated incoming changes. It does not push, reset or stash the checkout.

Run this in the droplet shell as `substancenet`. If the controller is active, stop it first with `~/SubstanceNet/substancenet stop` in a second SSH session.

```bash
(
  set -e
  cd "$(mktemp -d "$HOME/substancenet-merge.XXXXXXXX")"
  echo "Installation directory $PWD"
  curl -qfsSL --retry 3 -o SubstanceNet_Agent_Merge.zip https://raw.githubusercontent.com/LukeJamesMiller/SubstanceNet/main/runtime/SubstanceNet_Agent_Merge.zip
  echo "a6bafe82b823ad2dc2ce764a576bdeda1fe2a4e7ad59a87623d9448bc35e71f9  SubstanceNet_Agent_Merge.zip" | sha256sum -c -
  python3 -IB SubstanceNet_Agent_Merge.zip --apply --sync-reports
  ~/SubstanceNet/substancenet check
  python3 -IB SubstanceNet_Agent_Merge.zip --readers --apply --system-gdal
)
```

The installer waits up to two minutes for the stop locks. It leaves the controller stopped. Keep the printed backup paths. Run `~/SubstanceNet/substancenet resume` to resume the same run after a successful check. The resume command permits paid work within the existing limits.

For a local file preview, run the same ZIP with `--check`. To undo the deployed source changes, run it with `--rollback /absolute/path/to/format-backup --apply`. Restoring deployed sources leaves the Git history intact.

## Dependencies

The source installer reports available readers. The separate `--readers --apply` command installs missing openpyxl and pypdf wheels in the existing Parquet environment. Adding `--system-gdal` requests the missing system GIS packages through apt using sudo. Run only the apt command as an administrator. If sudo is unavailable, the helper prints the exact administrator command. Use `--readers` alone to verify the result. The data interpreter is `~/substancenet-parquet/bin/python`. The production environment uses PyArrow 20.0.0 and xlrd 2.0.2. The preview tools use openpyxl and pypdf. FileGDB needs GDAL with OpenFileGDB in the data interpreter or in `/usr/bin/python3`. GIS preview uses `ogrinfo` from gdal-bin. Resolve any missing dependency before processing the affected format.

Run the offline tests with the existing data environment, controller modules and unchanged repository modules on the Python path. Use the runtime modules first. The disposable installer tests require Linux. The bind-mount integration check needs an isolated mount namespace and a separate filesystem.
