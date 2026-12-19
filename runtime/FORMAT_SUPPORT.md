# Native format support for the stopped master

This change targets the installed Next Review 04 controller and the existing private master. The runtime paths mirror the owner's home directory. The supervisor keeps the existing assignment ID and ledger. The instructions take effect when the owner next starts the controller.

## Final assembly and private Google Drive delivery

[SubstanceNet_Master_Drive.zip](SubstanceNet_Master_Drive.zip) has SHA-256 `b7d15d65d7bdd4432d84985374c58cb14aac39cee2ecd18acdeec513f189e0ee`. Use the existing Parquet interpreter with the controller stopped. Keep the current output and source map mounts in place.

```bash
~/substancenet-parquet/bin/python -IBu SubstanceNet_Master_Drive.zip --drive
```

This revision repairs the 20 missing Medicare Part D table links from the first assembly. The completed catalog contains 102,108 scan tables, eight FBI archive associations and 20 private CMS occurrences. Each CMS production copy matches a registered JSONL.GZ part by restoration SHA-256, byte count, schema, edition, partition and row count. The ten 2017 parts contain 1,162,898 records. The ten 2018 parts contain 1,204,935. These 2,367,833 records already have Parquet output.

Before installation, the runner compares the actual gap with the exact 20 expected IDs and exercises all links against the existing source index. It preserves the active map builder in a private backup and adds the CMS resolver without replacing unrelated edits. The new map signature triggers assembly even if the conversion journal has stayed unchanged. The metadata key `cms_occurrence_links`, the `cms_occurrence` field on the 20 matching locators and the exported `cms-occurrences.csv` preserve the relationships. Either table ID selects the same Parquet part. Record namespaces, native line numbers and the source document actually read stay unchanged.

Use `--assemble-only` to finalize locally without accessing Drive. The runner holds the stopped controller and conversion locks. It uses the installed builder, the retained conversion receipts, and the mappings to 15 FBI parts for eight archives. The runner requires full coverage of the 34,976 files and 102,136 credited catalog IDs. It checks the required IDs against the assembled index. It does not launch a controller, read original documents again, call a model, change the ledger, or prepare a public release.

The installed storage helper uses the existing `substancenet_drive` remote. The destination is a new owner-only folder `SubstanceNet-Master-first-2025-12-118f5e67` under the approved root. The log includes the private folder URL and exact planned bytes. The uploader checks capacity when Drive reports it. It only reads selected master files. It preserves every Parquet payload byte, including adopted files kept by reference. It streams independent TAR volumes by source row, targeting 2 GiB per data volume and 256 MiB per manifest volume. A large individual member stays whole. The source index, document CSV, original metadata, portable list, reader, and [reading instructions](tools/master_drive_readme.txt) accompany the master.

Keep the private transfer state in `~/.substancenet-private/drive-master-517bfebe48b5ebafe1c6/`. A file named `PAUSE` there requests a stop at the next transfer boundary. Remove only that pause marker before resuming. Run the same ZIP and command again to resume. The runner checks saved Drive object IDs against remote size and digests. An interrupted object can restart. The program does not overwrite unrelated files or remove local data. The last upload is `COMPLETE.json` with the file inventory and checksums. Wait for the terminal `COMPLETE |` line before treating the transfer as finished.

Rebuild with `python3 -B runtime/tools/build_master_drive.py`. Run the offline delivery tests with `PYTHONPATH=runtime/tools:runtime/SubstanceNet python3 -B -m unittest test_cms_occurrence_map test_master_finalization test_master_volumes test_master_drive test_read_master`.

## Retained profiles, dictionaries and headers

After the HRSA pass, leave the controller stopped and use [SubstanceNet_Profiles.zip](SubstanceNet_Profiles.zip) with SHA-256 `3b324a9b4fab1d09b8c6972b7785ba6a91c6fa0c72d47aa08a84f08d83ac9be1`. Omit `--run` for a preview. The command checks the current workspace and the live list of unfinished table IDs. It stages the reader and checks the routing of all nine selectors before installing changes. It backs up local code and uses the existing GitHub reporting integration.

```bash
~/substancenet-parquet/bin/python -IB SubstanceNet_Profiles.zip --run
```

Only the exact catalog IDs in [the profile reader](SubstanceNet/substancenet_master_profiles.py) qualify. Each selector writes one source-native JSON object to Parquet. The normal JSON reader preserves each property as its original JSON value text. Arrays and nested objects stay intact. The agent processes one source at a time, skips validated work and leaves the controller stopped. No model requests or source payload scans are needed.

| Source | Selected JSON metadata | Rows | Properties per row |
|---|---|---:|---:|
| 05 HUD | `national-archive-profile.json`, the 2023, 2024 and 2025 layer objects with `fields` and `geometries` | 3 | 2 |
| 11 CDC | `psx4-wq38.profile.json`, complete publisher profile for each of two catalog occurrences | 2 | 43 |
| 49 USDA | `variables-2013.json` and `variables-2023.json`, complete variable dictionaries | 2 | 6 |
| 36 BEA | `layout.json` for `CAINC35__ALL_AREAS_1969_2022.csv`, preserving header, trailer, input digest and member | 1 | 4 |
| 61 NOAA | `climdiv-tmpccy-v1.0.0-20261207.sidecar.json`, only `/request/headers` | 1 | 3 |

All nine rows are metadata. They add no county, climate, boundary or health observations. CDC's two occurrences share identical bytes and retain separate source IDs. The private occurrence requires the matching restoration receipt. The BEA and NOAA rows identify their JSON sources separately from the parent archive and climate file.

HUD, CDC and BEA describe data with a different schema from their metadata. Keep the original census schema and use a separate physical schema named by the table ID plus `-profile-v1`. USDA and NOAA retain the original field IDs. The existing master stores each output under the journal's `output_root` for `row-NN-retained-profile`. Resolve the journal's relative `manifest` and its `data_files[].relative_path` under that root. Per-table source associations are recorded during conversion. The final lines report file and table coverage, existing map size and free space. The command leaves the assembled map unchanged.

Build with `python3 -B runtime/tools/build_profiles.py`. Run offline checks with `PYTHONPATH=runtime/SubstanceNet python3 -B runtime/tools/test_profiles.py`. The preceding HRSA ZIP can still be rebuilt byte for byte.

## HRSA historical capture metadata

Run [SubstanceNet_HRSA.zip](SubstanceNet_HRSA.zip) on the stopped master once all twelve FCC observation tables and their twelve metadata selectors have validated. The ZIP SHA-256 is `9ea07fc2c43328204d51736d2bcadaa940de9ce37a6ef441d9f81ea070ecddfd`. Omit `--run` for an import and selector preview.

```bash
~/substancenet-parquet/bin/python -IB SubstanceNet_HRSA.zip --run
```

The four open PDF catalog entries select HTTP response headers. Read the exact Git sidecar at `snapshots/first-2025-12/row_27/historical-evidence/<capture>/<filename>.sidecar.json`, pointer `/retrieval_receipt/headers`. Each output keeps the six original field IDs and JSON values for `content-length`, `content-type`, `date`, `memento-datetime`, `x-archive-orig-content-length` and `x-archive-src`. Each row points to its JSON source. The retained PDF asset remains identifiable separately.

| Archive capture | Document | Census table |
|---|---|---|
| 20240303095511 | Primary care | `row-27-table-bfea569dab309a6454f9eeaa` |
| 20240303095514 | Mental health | `row-27-table-a2cc8b7c02c87b5af34dbaac` |
| 20240929000210 | Primary care | `row-27-table-eb41c36f9ac78677db9ca16a` |
| 20240929062104 | Mental health | `row-27-table-7f2a26519c3b738863cb41cf` |

The capture report has a separate four-element string array at `/reused_capture_timestamps`. The existing JSON reader writes its values in order under `$value` for `row-27-table-f2cd5001828b5786551e08d0`. Only that ID can receive a failed-job retry. Retain the two previously converted report tables. The output families are `row-27-hrsa-headers` and `row-27-json`. Use the existing master journal and per-table source associations.

These eight records describe archive retrieval. Keep all four original PDFs. Their shortage-area listings remain outside these metadata tables. No verified observation date binds the four captures. Do not use HTTP or archive timestamps as observation dates.

The runner checks the active run and stop locks, stages the reader imports, backs up changes and preserves local edits. It attempts the existing GitHub reporting synchronization, then requests only the missing row 27 metadata selectors. Each conversion uses the deterministic controller and returns to a stopped state. A failed header, a held job or an ambiguous journal requires review. A rerun skips validated tables.

Rebuild with `python3 -B runtime/tools/build_hrsa.py`. Run offline tests with `PYTHONPATH=runtime/SubstanceNet python3 -B runtime/tools/test_hrsa.py`.

## Final FCC observation archive

Use [SubstanceNet_FCC_Last.zip](SubstanceNet_FCC_Last.zip) with SHA-256 `85dce6f2afb21c738095855e4ec3aec86c70e982260440edd67b2251bd052895` on the stopped master after the FCC group command returns. Leave the installed readers and the private master in place. Omit `--run` to inspect the journal only.

```bash
~/substancenet-parquet/bin/python -IB SubstanceNet_FCC_Last.zip --run
```

The command accepts only `fcc-ehbi-rr4z-api-pages-0001.tar` as the last pending FCC archive. All twelve metadata selectors and the other eleven observation tables must already have validated. If all twelve observation tables are complete, it exits without staging or dispatching. It runs one deterministic worker on source 50, table `row-50-table-da9b274a699a40f78755d252`. It uses the existing FCC reader and its row-to-source mapping. The expected result is 69,548,702 additional observations across 1,391 pages and a total of 583,627,489 observations in the twelve TARs.

The runner checks both volumes before transfer and again before dispatch. With the default 512 MiB reserve and 128 MiB margin per device, the primary volume needs 3,444,461,605 available bytes for the full Parquet reservation and possible sidecar. The data volume needs 2,021,539,840 bytes for the 1,350,451,200-byte TAR and free space. Larger configured reserves take precedence. The runner downloads GitHub release asset 863912179 directly into the verified cache on the data volume. It checks the size and SHA-256 while streaming. The controller reads the cache receipt and writes through the existing primary output mount. For this invocation, `--target-free-gib 0` skips automatic cache relocation. Worker disk and memory reserves still apply.

An existing verified input is reused and retained. A new temporary copy may be released only by the same process after both selectors validate and the independent outputs and input identity match. The command prints the measured release. If free space is insufficient or no result was recorded, the command reports the deferral and leaves the outstanding table pending. It does not retry failed jobs, request model work or update installed code.

Rebuild with `python3 runtime/tools/build_fcc_last.py`. Run the offline checks from the repository root with `PYTHONPATH=runtime/SubstanceNet python3 -B runtime/tools/test_fcc_last.py`.

## FBI NIBRS archive associations

Use [SubstanceNet_FBI.zip](SubstanceNet_FBI.zip) with SHA-256 `a7cec1b543617e4560aa373cfe6a14151a55f39b27f309d1e80d74bc373ad61a`. Wait for the FCC command to return to the droplet prompt. Leave the controller stopped. Run the verified ZIP with the installed Parquet Python.

```bash
~/substancenet-parquet/bin/python -IB SubstanceNet_FBI.zip --apply
```

The installer checks the run, locks, stop marker and FCC receipts. It will also accept a terminal disk deferral from the pinned FCC runner if the log and remaining counts agree. All outstanding FCC IDs stay pending. Omit `--apply` for a preview. The first installation prints the path of a private code backup. To restore that version, use `--apply --rollback "$BACKUP"` with the printed path. This restores the code and refreshes coverage. Saved FBI associations stay available for reinstallation.

The census describes eight whole archives without a CSV member selector. Each archive already has separate derived Parquet parts in the same frozen catalog. The repair binds those exact accepted outputs to the original ZIP, member and one-based data record. It keeps all part IDs, namespaces and column values. It writes no new observation rows or conversion jobs. An absent, changed or ambiguous part stays pending.

| Archive | Original CSV member | Retained columns | Parquet parts | Records |
| --- | --- | ---: | ---: | ---: |
| CA-2024.zip | NIBRS_SUSPECTED_DRUG.csv | 32 | 1 | 91,687 |
| CA-2025.zip | NIBRS_SUSPECTED_DRUG.csv | 32 | 2 | 105,031 |
| TX-2020.zip | TX/NIBRS_SUSPECTED_DRUG.csv | 24 | 2 | 116,812 |
| TX-2021.zip | NIBRS_SUSPECTED_DRUG.csv | 23 | 2 | 153,756 |
| TX-2022.zip | NIBRS_SUSPECTED_DRUG.csv | 23 | 2 | 156,494 |
| TX-2023.zip | TX/NIBRS_SUSPECTED_DRUG.csv | 32 | 2 | 156,998 |
| TX-2024.zip | NIBRS_SUSPECTED_DRUG.csv | 32 | 2 | 160,320 |
| TX-2025.zip | NIBRS_SUSPECTED_DRUG.csv | 32 | 2 | 162,125 |

The five 32-column outputs retain explicit `source_record_number` values. For TX 2020–2022 the installer checks the existing file cache, then retrieves the exact GitHub release ZIP when needed. It processes one legacy archive at a time and discards only its own temporary downloads. Match the unmodified text of `data_year`, `suspected_drug_type_id`, `property_id`, `est_drug_qty`, `drug_measure_type_id` and `nibrs_suspected_drug_id`. Count CSV data records starting at one after the header. Missing matches and ambiguous keys block the affected ZIP. The layout archive `asr-help.zip` is retained as a reference after checking its two PDF and two DOC files.

The local companion `fbi-archive-associations-v1.json` lives in the existing master work directory. Each part has a first position and row count. A nonsequential match also stores the exact permutation. The next ordinary assembly attaches `fbi_source` to matched locators. The trace interface also supports earlier map generations with matching record namespaces and build fingerprints. This command leaves the current assembled generation intact. Run it again to resume after an interruption. A partial result prints the pending names and returns code 3.

Use `python3 runtime/tools/build_fbi.py` to reproduce the ZIP from the repository, then `python3 runtime/tools/test_fbi.py` to check the release contents, terminal conditions and part ranges.

## Remaining FCC observations

Use [SubstanceNet_FCC_Remaining.zip](SubstanceNet_FCC_Remaining.zip) with SHA-256 `30702a6c917df9586a9b5fe0e6746255c6a2da6cca3900346755122837accfab` after the successful pilot. Use the existing owner shell and verified ZIP.

```bash
~/SubstanceNet/substancenet stop
~/substancenet-parquet/bin/python -IB SubstanceNet_FCC_Remaining.zip --run
```

Omit `--run` to read the stopped journal without running conversion, integrating Git history or releasing cache files. The runner checks the installed FCC readers, retained workspace, 12 metadata jobs and smallest validated observation archive. It skips all accepted observations and uses only the remaining row 50 observation table IDs. It makes no model requests. It stops on an owner interruption, ambiguous state, incomplete group or capacity limit.

The 11 archives following the pilot list 565,681,656 observations. Together with the 17,945,833 pilot observations they account for 583,627,489 rows. The 12 metadata rows are separate. Each archive retains its own native schema. The reader uses the same Parquet destinations, member ranges and source positions described in the pilot section below. Conversion leaves final assembly for a separate request.

The runner attempts to integrate GitHub main under the stopped controller locks. It makes a private backup of overlapping review copies and keeps local edits outside the merge commit. The installed converter stays in place. If the checkout cannot be reconciled, the runner reports the issue and can still process local work. The controller handles ordinary GitHub publication.

Before staging data, the runner measures disk use. If projected capacity is insufficient, it checks only the two restored ACS 2017 and 2018 cache assemblies. Each release requires all accepted independent outputs, matching current cache and registry identities, a frozen split manifest, and four accessible GitHub release parts with matching identifiers, names, sizes and digests. It keeps recovery receipts in the existing task's `next-agent/storage` directory. A failed check retains that copy. GitHub originals, accepted Parquet, maps and spending records stay in place.

The controller receives at most four archives per group. Each reservation allows the full TAR, sidecar and twice the TAR size plus 64 MiB for output. The runner checks device space again before each group. It releases a temporary FCC TAR only when it was absent at group start, both outputs validate, the cache identity still matches, and exclusive access is available. It leaves pre-existing inputs untouched. A rerun reads the current journal and never requests a failed-job retry.

## FCC archive pilot

Use [SubstanceNet_FCC.zip](SubstanceNet_FCC.zip) with SHA-256 `a8feb3c37805a7b140772e73261ce28754415fdadc016fbee1aafeebb3903329` after the ACS reference update. Run the verified ZIP in the droplet shell with the Parquet interpreter.

```bash
~/SubstanceNet/substancenet stop
~/substancenet-parquet/bin/python -IB SubstanceNet_FCC.zip --pilot
```

The installer checks the 24 retained selectors for source 50 and the previous reader implementation. It backs up changed code and keeps local reader changes in the supported installation. The pilot runs the existing deterministic controller with up to three workers. It selects the 12 sidecar identities and only the smallest observation archive. It makes no model requests.

| Input | Records | Stored output and row association |
| --- | ---: | --- |
| 12 frozen `*.tar.sidecar.json` files | 12 metadata objects | Each selector reads the actual Git sidecar at `/metadata_identity`. Store the exact JSON tokens for `columns`, `dataset_id` and `rowsUpdatedAt` in a separate Parquet table. |
| `fcc-whue-6pnt-api-pages-0002.tar` | 17,945,833 observations across 459 pages | Store the Socrata `:id` and all 15 native fields in page order. Keep the TAR identity, member name and one-based native ordinal ranges. Page row equals ordinal minus range start plus one. |

The other 11 archives are outside this pilot. The two FCC readers use `row-50-native-fcc-identity-batch` and `row-50-native-fcc-pages-batch` under the selected master output root. Read the exact paths from the journal's `output_root`, the relative `manifest` path and the manifest's `data_files[].relative_path`. A source value of JSON null remains the token `null`. An omitted property becomes an Arrow null. The agent checks page digests and row counts before accepting the table. Each output keeps its own source association. The pilot leaves the assembled companion unchanged.

The command stops the controller after conversion and reports both pilot outcomes, total validated sidecars, output bytes and free space. Only a newly staged temporary copy of the 472,442,880-byte pilot TAR is eligible for removal after both associated outputs validate. Ambiguous, changed, linked, pre-existing or busy inputs stay in place. The original GitHub release and the accepted Parquet stay in place.

Use `--check` for a preview, `--apply` to install without conversion, or `--finish-pilot` to repeat the stopped pilot report and conditional cleanup. To restore the code use `--rollback "$BACKUP" --apply` with the printed backup directory. Rollback preserves the data and journal.

## ACS reference links and FCC inventory

Use [SubstanceNet_ACS_References.zip](SubstanceNet_ACS_References.zip) on the stopped master after the ACS conversion pass. Its SHA-256 is `bc2ce90537f2189549ca259d28349364d618a91d11c7e4d0b4323693581bb62b`. Verify the ZIP before installation. Run the following in its directory.

```bash
~/SubstanceNet/substancenet stop
~/substancenet-parquet/bin/python -IB SubstanceNet_ACS_References.zip --apply
```

The installer verifies the installed code against the [manifest](tools/ACS_REFERENCE_MANIFEST.json). It backs up changed modules and leaves the controller stopped. Omit `--apply` for a preview. To restore the code and refresh the previous coverage rules, run the same ZIP with `--rollback "$BACKUP" --apply` using the printed backup directory. The private row link remains on disk. The old code ignores it.

The installer also accepts the retained controller module with SHA-256 `88727fda5fe4a38f0188b77f15740c6660da15bf1b54968476f8dad7b72e7238`. It checks the method signature on the droplet and keeps the existing implementation. The agent uses the installed decisions first. It then looks up missing ACS references. The installer checks that removing its change restores the input bytes. After applying the change, it checks that the controller can read the projected ACS IDs.

The read-only FCC inventory runs before the source compatibility check in apply mode. An FCC report alone does not indicate that the ACS update installed. Look for the ACS reference counts and the stopped-controller message.

The agent keeps the original files, conversion journal, Parquet and spending ledger. The following dispositions affect the file coverage denominator only when the retained evidence matches.

| Source | Treatment | Recorded evidence |
| --- | --- | --- |
| 2016 through 2020 ACS summary file templates | Five layout archives with no observation tables | Frozen asset IDs, checksums, archive paths and census dispositions |
| `2020-2024/shared/table-catalog.json` | Variable dictionary for 1,199 tables, with 56,427 definitions | Frozen asset and catalog entry |
| `2012-2016/ak/geography` | Two table IDs for one derived CSV | The 29 county rows match all 53 fields in `geo/g20165ak.csv` in the accepted national geography output |

The receipt `acs-2016-alaska-county-reference.json` in the existing master work directory lists the one-based native record ordinal for each data row in CSV order. It excludes the header. A changed accepted job, manifest or Parquet file identity invalidates the link. The coverage cache records the dispositions under `metadata.acs_references` in `file-coverage.sqlite3`. No additional completed files, journal jobs or Parquet rows are credited. The assembled master source map is unchanged.

The FCC report compares the 3,356 catalog IDs with retained jobs. A match requires the December 2017 CSV and 3,331 one-row JSON results, with no accepted, linked or active TAR selectors. The inventory counts each archive once. Cache counts require a matching receipt and current file identity. The check downloads no archive and makes no model call.

## ACS storage and row 34 repairs

Use [SubstanceNet_Agent_ACS.zip](SubstanceNet_Agent_ACS.zip) on the stopped December 18 installation after the deterministic scheduler update. Its SHA-256 is `356a40135d4c001721b7e19062534d7f393db414a6f9b6e1cdb541657a013bef`. The package keeps the current run, policies and paid settings. It performs no model calls.

The code change initializes each SQLite registry before its first worker can open it. When an archived JSON array has multiple fully measured object layouts, the reader checks the exact field union and variant frequencies against the original member. A missing field becomes an Arrow null. An explicit JSON null retains its native text. Unknown properties and incompatible layouts stop that conversion.

Run `python3 -IB SubstanceNet_Agent_ACS.zip --apply --sync-reports` in the stopped droplet shell. The installer verifies the previous dispatcher and batch code, preserves seven private lines byte for byte on the merged installation, backs up changes and imports the staged modules. The installer leaves the controller stopped. Use `~/SubstanceNet/substancenet check` after installation. To restore installed source files only, use `--rollback "$BACKUP" --apply` with the printed backup directory. Rollback leaves the data and storage receipts intact.

### Release verified transport copies

If the agent update is already installed, use [SubstanceNet_ACS_Cache.zip](SubstanceNet_ACS_Cache.zip) for cleanup. Its SHA-256 is `894429b3641e182ca863191a2e3992aecfe6925b7bf77af9f2c41eec85d01bcf`. This replaces the cleanup command in the earlier ZIP. It leaves the installed code and run settings unchanged. Run the following from the folder containing the verified ZIP.

```bash
~/SubstanceNet/substancenet stop
python3 -IB SubstanceNet_ACS_Cache.zip --release-parts
```

Omit `--release-parts` for a preview. The utility checks only the eight split downloads for the **2017 and 2018 ACS archives**. Both complete archives stay in place. The 2016 input, source maps, conversion outputs, cache index and spending ledger are outside the removal list.

Run the utility as the account that owns the cache. It requires no sudo or access to other processes in `/proc`. Each eligible part must pass an exclusive [Linux file lease](https://man7.org/linux/man-pages/man2/F_SETLEASE.2const.html) check before and after verification. The utility takes a final lease on a read-only handle, confirms the file identity and checks for pending access requests just before removal. It keeps any part that is busy or whose exclusive access it cannot confirm. If file leases are unavailable, all parts remain in place.

A materialization records the input path and file identity for a table build. The utility protects each part separately. It reports matching input names, live paths, uncertain identities, registered artifact hashes and file access conflicts. It discounts a historical device and inode match only when the recorded absolute path has another name and no longer resolves to that part, the recorded size differs and both recorded times are older. Protected parts remain excluded on the final check. An unreadable registry, failed integrity check or controller lock conflict stops the operation.

The [manifest](tools/ACS_REPAIR_MANIFEST.json) pins the ranges from the frozen sidecars. The two sets total 13,860,957,658 logical bytes. The utility compares each eligible part with its range in the complete archive and verifies the SHA-256 of every range and the participating archive. It rechecks dependencies and identities before removal. It records recovery offsets, hashes, exclusions and removals in the private task directory under `next-agent/storage/`. It prints measured free space before and after. If interrupted, repeat the command to check surviving parts. Release mode returns code 3 if it removed nothing and code 4 if measured free space did not increase. In either case, inspect the log before resuming.

### Resume local work

Retry only the two failed archive members with the exact IDs below. Then use the existing 2016 ACS reader for eligible row 47 tables. Neither command uses paid inference.

```bash
~/SubstanceNet/substancenet convert --workers 2 --retry-failed \
  --table-id row-34-table-e4efc00c63a22ba46cc59e61 \
  --table-id row-34-table-2e9686d5802bd60a0dcba3ee
~/SubstanceNet/substancenet convert --workers 8 --source-row 47
```

## Local conversion and batch checks

Install [SubstanceNet_Agent_Drain.zip](SubstanceNet_Agent_Drain.zip) after the December 18 reader merge. Run the installer on the stopped machine. Use the pinned GitHub download and verify its SHA-256. This update keeps the existing run, local readers, outputs and spending limits. It does not start work.

```bash
echo "84d3611d06464caebb4de77fd5bda4f2ec548c8955f8b3b8320011455dcdc764  SubstanceNet_Agent_Drain.zip" | sha256sum -c -
python3 -IB SubstanceNet_Agent_Drain.zip --apply --sync-reports
~/SubstanceNet/substancenet check
```

After a successful check, run `~/SubstanceNet/substancenet convert --workers 8` in the droplet shell. This command runs in the foreground without paid model requests. It uses the existing readers. The agent needs a separate engineering session for any missing reader or unresolved interpretation. Use `substancenet status` in a second shell. The existing pause and stop commands still apply. Run the same convert command again to continue eligible work.

1. The scheduler selects unfinished census tables with one matching reader. It prioritizes families that cover more files. It runs one family at a time and respects memory limits, disk reservations and owner deferrals. Explicit table requests and repair retries keep their original scope.
2. For each matching layout the pool tries one small pilot table. ACS estimate and margin sequences use separate groups by edition. The reader still binds each sequence to its own schema. A failed pilot leaves its peers pending. Other eligible groups can run.
3. Check every new output against its task, source occurrence, source row, schema, Parquet footer, declared counts and native row locator metadata. Each accepted table keeps its own receipt. A table can represent one part of an archive or workbook.
4. Decode samples on the pilot and one table in each subsequent set of up to 20 for that layout. Use a reproducible hash of the task ID to choose the table. Spot checks run as workers finish. Normally the sample covers up to three records from each of the first, middle and last nonempty row groups and up to three native columns plus the row locator.
5. Compare original values only when a suitable unchanged input is still local. For plain CSV and TSV files, use up to three source records from a 64 KiB prefix. For standalone BIFF8 worksheets up to 2 MiB and 200,000 cells, use the first, middle and last data rows when known and up to three columns. Otherwise use the worksheet extent. Other formats receive structural and locator checks. Counts in the final report show actual comparisons. A sample can miss rare errors and a systematically wrong interpretation.
6. A mismatch holds the affected output. The scheduler stops feeding that layout to the pool. Already buffered or active work may finish. Review the affected layout, including accepted peers, before relying on the group. A restart preserves the hold. Disk and memory deferrals stay separate from reader failures. A drained queue alone does not establish full coverage.

The first launch indexes existing job receipts and initializes the source-map snapshot. Later runs refresh changed table entries. When needed the exporter streams unchanged entries into one atomic replacement of `conversion-source-map.json` at the end of the dispatch. The journal and per-table manifests support restart after interruption. Summed worker time can exceed elapsed time. Input time is part of worker time. Startup and commit timings include their local metadata work.

The installer checks the previous source hashes and stages an import test. It prints a private backup path. To undo this code change, stop the controller and run `python3 -IB SubstanceNet_Agent_Drain.zip --rollback "$BACKUP" --apply` with BACKUP set to that path. Rollback restores the installed code. It leaves published Git history, ledger entries, receipts and accepted outputs in place.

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
