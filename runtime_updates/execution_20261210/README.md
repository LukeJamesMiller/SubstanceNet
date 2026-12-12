# SubstanceNet collection completion

Version: `2026-12-execution-13`.

This update supplies a finite completion pass for the remaining source gaps. It retains the successful FCC collection and all existing source registrations. The census starts after collection has an explicit disposition for every selected source.

## Execution-13 repair

The production execution-12 run finished with four resolved sources and two remaining rows. HRSA recovery evidence, SAIPE 2025 and LEHD reconciliation succeeded. NPPES completed its finite access pass and registered an evidence-backed exclusion for this first version. Those decisions are reused on restart.

- **QIES (row 29):** the Release publication record omitted `file_name`. The repaired adapter reuses the complete saved API pages, ZIP and any already-uploaded asset. It does not reset collection.
- **CHAS (row 43):** the Droplet received HTTP 202, zero bytes and HTML instead of ZIPs. All four official originals were subsequently collected through normal public HUD GETs from the repair workspace and published in [the pinned recovery commit](https://github.com/LukeJamesMiller/SubstanceNet/commit/38da26d8295543ace745308c549858cc6be1a5f7). A saved or new empty-202 response selects this verified GitHub delivery immediately. Ordered byte parts reconstruct the exact 70,275,358 original bytes; every part and assembled ZIP must match its recorded size and SHA-256.
- **Native CHAS format:** the 2015–2019 file uses `05000US` county identifiers; later files use `0500000US`. Both source forms are retained. The 2018–2022 ZIP contains all 24 tables but omits the dictionary; that source packaging limitation remains explicit.
- **Failure reporting:** unexpected exceptions include the failing file, line and function in status. The private execution log retains the traceback. CHAS failure records retain the exact HTTP response and error message.

Install after the current run exits, then use the same collection command. Completed source resolutions are skipped. QIES resumes its publication stage and CHAS registers the recovered originals. No deletion, manual receipt reset or new model call is needed.

## Original completion queue

| Row | Action |
|---:|---|
| 26 | Discover actual 2017–2025 monthly NPPES original links through CMS, NBER's raw archive and dated CMS index captures. Collect available originals one month at a time. Record inaccessible or unsuitable months with actual request evidence. Local, parser and publication errors remain failures. |
| 27 | Register all 11 recovered HRSA originals as undated evidence. Preserve the verified October 15, 2024 observations. Capture dates are not observation dates. |
| 29 | Recover Q1 2025 QIES through CMS API edition `315bbdac-3888-43d9-9012-a9a2e29ca179`. Its metadata reports 116,047 records. The conflicting CLIA filename is not used. |
| 37 | Add the 2025 SAIPE national income and poverty file, released December 10, 2026, with its current layout and native reader description. |
| 43 | Add the accessible 2015–2019, 2017–2021, 2018–2022 and 2019–2023 CHAS county ZIPs. Retain native estimates, margins, identifiers and available bundled dictionaries. The 2018–2022 dictionary omission is recorded. |
| 56 | Correct the stale progress description. The snapshot already registers 4,764 originals and all 48 annual county-flow tables for 2017–2024. Reuse them. |

Later FCC Form 477 observations remain a documented coverage limitation: the tested public catalog ends June 2021, and this review did not establish an accessible later original. This does not assert that later observations never existed. The 2025 ACS five-year edition is scheduled for January 2027. Existing accepted source limitations remain explicit.

Evidence and exact publisher URLs are in [COLLECTION_GAP_FINDINGS.json](execution_update/COLLECTION_GAP_FINDINGS.json).

## Download and install

Run as the existing `substancenet` user after the active collection run has stopped. Installation preserves successful source dispositions and the existing recovery workspace.

```bash
curl --fail --location --retry 3 \
  https://raw.githubusercontent.com/LukeJamesMiller/SubstanceNet/execution-update-20261210/runtime_updates/execution_20261210/substancenet_collection_finish_update.py \
  --output ~/substancenet_collection_finish_update.py

python3 ~/substancenet_collection_finish_update.py \
  --runtime ~/substancenet-runtime \
  --repo ~/SubstanceNet
```

The installer reports `2026-12-execution-13`, uses the existing run lock, and backs up replaced runtime files. It retains credentials, spending history, successful task receipts and collection workspaces. Installation makes no publisher requests and does not start collection. The old `substancenet_middle_ground.py` download is also updated to the same package for compatibility.

## Complete the collection

Use the shell environment containing the existing GitHub/Release credential:

```bash
~/substancenet-runtime/.venv/bin/python -u \
  ~/substancenet-runtime/substancenet_execution_finish.py \
  --repo ~/SubstanceNet \
  --production-root /mnt/substancenet_data
```

The command runs two independent source workers. It selects the existing `~/substancenet-parquet/bin/python` environment when needed for the registered Parquet metadata. It synchronizes the existing `main` checkout before starting. No manual branch merge is needed.

The pass uses zero model calls. It runs until the finite queue resolves. An optional positive `--minutes` limit or a stop request preserves unfinished work. Resume with the same command; receipts and successful registrations are reused.

Original acquisition, native schema/identifier/count checks, registration, publication and storage reclamation happen incrementally. Redundant private copies are removed only after their original assets and registration metadata are published. Existing data are not reconstructed or downloaded for an audit.

## Progress

- The shell prints source activity and a heartbeat every 30 seconds.
- GitHub `STATUS.md`, `collection_records/PROGRESS.md`, and `collection_records/execution/completion-20261212/live-progress.json` update every five minutes and after source completions. Each completed data batch is published immediately.
- Exact source decisions appear in `collection_records/execution/completion-20261212/dispositions.json`.
- `collection_records/execution/collection-closeout.json` reports whether collection is closed and lists every remaining row.
- Publication failure is reported explicitly. Local errors cannot be converted into source exclusions. Exclusion requires a reason and registered request/suitability evidence.

The existing status command also reads this run:

```bash
~/substancenet-runtime/.venv/bin/python \
  ~/substancenet-runtime/substancenet_run.py \
  --repo ~/SubstanceNet --status
```

Graceful stop, if needed:

```bash
~/substancenet-runtime/.venv/bin/python \
  ~/substancenet-runtime/substancenet_execution_finish.py \
  --repo ~/SubstanceNet --stop
```

Exit 0 means the selected collection rows have supported terminal dispositions and the final checkpoint is published. Exit 1 means a source, local execution or publication issue remains; exit 130 means the pass was stopped. The census is not launched automatically.

## Focused verification

Execution-13 uses Python syntax and package checks, one offline CMS publication/resume integration check, and one offline CHAS delivery/resume check. Actual CHAS collection applied ordinary native schema, county identifier, uniqueness and record-count checks to the four publisher ZIPs; every edition contains 24 tables. These acquisitions are completed collection work, not a throughput benchmark.

No full test suite, model call, completed-source reconstruction or redownload audit ran. The earlier execution-12 offline checks were not repeated. The previous FCC batching and timeout-recovery behavior remains available through `substancenet_run.py`.
