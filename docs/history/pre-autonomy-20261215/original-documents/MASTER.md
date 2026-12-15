# Parquet master implementation

## Current authority and result

The owner started this stage on December 14, 2026 and authorized GitHub access. The owner then directed a new spending period: **$0 starting spend, $200 project limit, $30 per run**. Those controls are recorded in [master_controls.json](master_controls.json).

Build the complete primary data interface for the closed `first-2025-12` collection. Deliver source-native Parquet, indexed provenance, an original-snapshot package, conversion/access code and focused validation through one release entry point. Follow the full [master handoff](protocols/parquet_master_handoff.md); its source rulings and representation requirements remain binding. The new spending instruction supersedes the handoff's instruction to carry historical accumulated spending into this stage. Historical records remain unchanged.

Collection, census and cleanup are complete. Frozen input revision: `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`. Do not restart those stages. This launcher and its initial helpers are implementation code, not a completed master or a coverage claim.

## Launch on the droplet

Use the existing authenticated shell. The runtime reads credentials through its established environment/private configuration. Do not put credential values in these commands or GitHub.

```bash
git -C ~/SubstanceNet pull --ff-only
~/substancenet-runtime/.venv/bin/python \
  ~/SubstanceNet/substancenet_master.py --repo ~/SubstanceNet
```

The same command resumes the current master run and its remaining $30 allowance. It does not reset project spending. After that run stops, explicitly start another run within the same $200 project cap with:

```bash
~/substancenet-runtime/.venv/bin/python \
  ~/SubstanceNet/substancenet_master.py --repo ~/SubstanceNet --new-run
```

The launcher is a foreground supervisor. Run it in the existing persistent terminal/tmux arrangement when the SSH session may close. One supervisor owns the shared repository lock. Successful conversion receipts survive an orderly stop or another run.

### Activate the parallel conversion update

For a master run already using the original serial batch, execute the following in another droplet terminal:

```bash
git -C ~/SubstanceNet fetch origin main
git -C ~/SubstanceNet show origin/main:substancenet_master_resume_parallel.py | \
  ~/substancenet-runtime/.venv/bin/python - --repo ~/SubstanceNet
```

The helper requests the existing master's orderly stop, waits for the actual supervisor lock, updates the checkout with a fast-forward, and resumes the same run. It preserves completed table receipts and the current remaining allowance. It never passes `--new-run`, resets spending, or discards local edits. A checkout conflict remains intact and prevents restart.

The agent controls the desired conversion-worker count. The existing configured ceiling is eight; CPU count is a measurement, not a one-worker-per-core limit. The pool admits work using measured memory and free disk space, and reports the reason whenever fewer workers are admitted. The agent may adjust the desired count with its `set_workers` tool; `--workers N` is an explicit launch override within the same ceiling.

The same resume helper activates the December 15 repair-agent and reporting update. This requires a process restart because an already running Python supervisor retains its imported code. Resume the same run; do not use `--new-run` or reset its ledger.

The supervisor also manages up to three concurrent repair agents. They diagnose independent source-family failures and return scoped patches or exact next operations while the coordinator continues useful work. All requests use the current model and the same reservation-backed run/project ledger. Idle conversion automatically exposes failed/held job families to available repair agents. The coordinator may assign other independent work with `delegate_repairs`, read `repair_results`, and record each result with `resolve_repair`. Children have bounded read-only evidence tools; the coordinator applies changes and owns shared manifests.

Use `record_plan` to retain concrete findings, interface names, evidence paths and next executable actions. Context compaction retains this plan and multiple complete recent tool exchanges. Batch related inspections; do not repeatedly locate the same adoption or provenance interfaces.

Tool receipts are also indexed for recall. `search_work_history` locates prior findings and execution results; `read_work_result` reads the retained receipt without repeating its command. This index is operational memory, not a new source-data census or scientific validation claim. The supervisor can activate a published, verified runtime repair with `restart_runtime`; it settles active requests and uses the same-run update helper after releasing the shared lock.

The supervisor has full authorized shell and repository access. Resolve child-tool limitations through scoped evidence extraction or a helper repair. Generic implementation guards are not additional owner policy. In particular, exact artifact identity and native layout are required before decoding; unresolved upstream classification or lineage may be preserved explicitly in private staging. Final release must still satisfy the promised provenance. Do not silently label such staging output as fully validated publisher-original data.

The current stage-specific `action` in `master_controls.json` governs this run. It supersedes a stop/pause left by completed census or cleanup work. Preserve an active master maintenance pause while loading an update; the resume helper's `--allow-paused` option permits loading without authorizing model work.

### Status, stop and local check

```bash
~/substancenet-runtime/.venv/bin/python \
  ~/SubstanceNet/substancenet_master.py --repo ~/SubstanceNet --status

~/substancenet-runtime/.venv/bin/python \
  ~/SubstanceNet/substancenet_master.py --repo ~/SubstanceNet --stop
```

`--status --json` returns the saved machine-readable state. `--check` validates local runtime imports, controls and required configuration without spending on model calls. Neither command claims that a live production build has passed validation.

## Initial implementation

| Component | Responsibility |
|---|---|
| `substancenet_master.py` | Dedicated master phase, durable journal, shared supervisor lock, new budget epoch, model-assisted implementation/repair, terminal and GitHub progress, evidence-based completion |
| `substancenet_master_catalog.py` | Manifest-listed catalogs, exact fragmented records, restoration audit base/deltas, private indexed inventory and exact cached restoration |
| `substancenet_master_data.py` | Initial streaming text conversion and existing Parquet adoption, compact provenance, stable native identities and read-only queries |
| `protocols/parquet_master_handoff.md` | Complete source, scientific, representation, lineage and release requirements |

The initial converters are the first implemented families. Implement the remaining workbook, fixed-width, JSON, database, geospatial and structured-document readers needed by the actual inventory. Reuse existing native readers and saved source-specific parsers when correct. Do not classify a table as non-tabular merely because this initial module does not read it.

## First operations

1. Open the new stage journal and read the frozen collection closeout, census manifest, source summary, specification, rulings, and final cleanup audit. Preserve source conditions and prior exclusions.
2. Index only catalog shards named in the census manifest. The active asset catalog has nine shards; historical additional shards are not members. Reconstruct each fragmented logical record from ordered JSON segments.
3. Resolve removed inputs through exact preservation receipts. Do not substitute a current worktree or Git HEAD for different bytes preserved during cleanup.
4. Finalize release/companion/identity schemas. Build one actual direct table and one existing aggregate with working scans and provenance traces. Synthetic implementation checks do not satisfy production coverage.
5. Group remaining work by coherent source/layout family or substantial partition. Build deterministic jobs and implement missing readers. Continue independent batches when another family fails.
6. Reconcile every source, artifact, table and relevant field. Package originals, companion and output during necessary processing. Produce measured release evidence and reviewable deposit metadata.

The catalog helper provides this deterministic indexing command; substitute the launcher-reported working directory:

```bash
~/substancenet-runtime/.venv/bin/python \
  ~/SubstanceNet/substancenet_master_catalog.py \
  --repo ~/SubstanceNet --workspace /mnt/substancenet_data/parquet-master/TASK_KEY/inputs \
  --allow-network-restoration index
```

The helper reads the exact saved objects, not live publisher observations. `catalog NAME --limit N` inspects a bounded set. `restore --source-path PATH --sha256 SHA256 --size-bytes BYTES` materializes a specific original from its receipt. Restoration is separate from public read-only dataset queries.

An asset already stored remotely before cleanup may have no cleanup receipt. Resolve its retained source/Release/Drive receipt and pass that exact destination to `ExactArtifactResolver.restore()`. Absence from the cleanup inventory is not evidence of missing collected data. Translate the census's zero-based field positions explicitly to the initial data core's one-based native positions, retaining both conventions in metadata.

Pass `cache.verification(restored_path)` as the input artifact's private `verification` receipt when adopting existing Parquet. The data core checks the current file identity before reusing its digest. This avoids hashing an unchanged restored original twice. The public exporter removes private cache/materialization records and resolves external paths before declaring portability.

## Representation and provenance

Keep compatible native table families. Avoid one universal sparse table, one file per county, or physical expansion of every cell solely for lineage. Keep wide tables where appropriate. Preserve all native rows and duplicate occurrences unless a declared transformation explains a structural change.

Text inputs retain their original lexical field values, including leading zeros, empty strings, suppression tokens and ambiguous numeric spellings. Native binary numeric sources retain native values/types. Unknown units, geographic vintages, time boundaries and missing-code meanings remain explicitly unknown. Preserve field positions, duplicate source names, units, formulas and relevant interpretation material.

Direct provenance resolves a master record and field to the exact original artifact/member and native record/field selector. CSV selectors use logical records, including quoted multiline records. Existing aggregates instead resolve to exact input files/tables and the recorded transformation. A missing old recipe is a provenance gap to repair or explicitly qualify; it must not be invented.

Stable record identity is independent of output file order, partition names, row groups and compaction. Keep established `asset_id`, `object_id`, `table_id`, `schema_id`, `field_id`, source and edition identities. Carry `identity_basis`; not every old object ID is a content hash.

Retain source grain, pooled/rolling intervals, geographic systems/vintages, origin and destination, source attribution, value statuses and uncertainty. Later builders choose scientific transformations. This stage performs no implicit imputation, temporal allocation, geographic allocation, normalization, source precedence or analytical panel construction.

## Scheduling and restart

Use a small coordinator, bounded transfer workers and independent conversion workers. The droplet's baseline is four effective CPU cores and approximately 8 GB RAM; admit work using current memory/cgroup limits, process-tree RSS, disk headroom and staging backlog. Limit worker-level Arrow/BLAS threads. Large workbook/archive inputs need measured admission or streaming.

Use the implemented persistent process pool in `substancenet_master_batch.py` for substantial conversion work. A worker limit in a status document is not an implementation of concurrency. Independent eligible table groups must be submitted concurrently up to the agent-requested count and measured admission limit; workers may outnumber CPU cores. The supervisor supplies live worker controls and checks for unexplained serial execution when runnable work and admitted capacity remain.

Workers retain process-local readers and write independent immutable table outputs with durable ready receipts. One coordinator records validated results, updates the provenance registry, and checkpoints the global manifest in bounded groups. It also publishes all active worker PIDs, requested/configured/admitted counts, queue state, and throttling reasons. Content locks prevent simultaneous workers from downloading or hashing the same preserved archive independently. Existing validated table receipts and matching output-ready receipts are resumed without another payload scan.

Paid model reasoning implements readers, resolves concrete engineering gaps and repairs failures. Successful routine batches run deterministically without intervening model calls. Group related jobs; do not schedule a model task per file or cell. Reuse restored archives for multiple members and retain suitable existing Parquet without gratuitous rewriting.

Workers write independent staging output and completion receipts. One coordinator updates the journal and committed manifest lists. Use input/reader/configuration fingerprints to resume matching completed work. Keep explicit `planned`, `running`, `output_written`, `validated`, `packaged`, and `complete` states, with concrete failed/held reasons.

Do not expose incomplete files in release manifests. Do not delete unique originals, unintegrated outputs, private evidence or the old accounting state. Reclaim only redundant processing copies after durable preservation/integration is established.

## Progress contract

The launcher reports its working directory. The deterministic engine atomically replaces `<work_directory>/progress.json`. Use this structure; unknown totals may be null:

```json
{
  "stage": 3,
  "activity": "Converting the current source family",
  "counts": {
    "selected_sources": 55,
    "usable_structured_tables": null,
    "converted_tables": 0,
    "reused_parquet_tables": 0,
    "reader_work_remaining": null,
    "concrete_conversion_exceptions": 0,
    "raw_objects_packaged": 0,
    "raw_objects_total": null,
    "records_written": 0,
    "bytes_read": 0,
    "bytes_written": 0
  },
  "workers": [],
  "resources": {
    "available_bytes": null,
    "process_tree_rss_bytes": null,
    "disk_free_bytes": null,
    "throttling_reason": null
  },
  "issues": [],
  "publication_preparation": "Not assembled"
}
```

Worker entries identify `task_id`, `source_row`, `activity`, `state` and measured `rss_bytes`. Issues identify their affected task, message and disposition. Six stages are: freeze/index contracts; reader map and vertical slices; native conversion; coverage and metadata reconciliation; linked packaging; release preparation.

Terminal and GitHub reporting must derive from the same records. Distinguish local success, GitHub publication, upload readiness and actual public deposit. Do not report a generic source counter as full master coverage.

Human-readable reports distinguish tracked conversion jobs from the 120,794 frozen catalog entries. Report converted and reused jobs against the tracked batch denominator, plus failed, held and pending counts. Show a whole-master completion percentage only when distinct catalog dispositions establish it. Separately staged Parquet reuse and schema-only references cannot be inferred from a batch counter. Display active conversion workers and repair agents separately, with concrete assignments and idle reasons. While conversion is idle, report the coordinator's current action rather than the last drained batch.

Reconciliation means joining the frozen inventory to saved output, reuse, schema-reference and exception dispositions. Reuse completed receipts and lineage mappings. Refresh only changed roots with the reconciliation helper's `--root` option. Revisit a completed payload only for a concrete defect affecting it; record counts during necessary conversion and avoid another full verification campaign.

## Completion evidence

The output root is `<work_directory>/release/`. Create these actual outputs before requesting completion:

- `release_manifest.json`, with `state`, `release_collection_id`, `snapshot_id`, `master_build_id`, `provenance_schema_version`, and frozen `input_revision`.
- `components` in that manifest: `snapshot`, `master`, `provenance`, and `code`, each with a relative manifest `path` and its `sha256`.
- Each component manifest has a nonempty explicit `files` list. File entries have release-root-relative `path`, `size_bytes`, and `sha256`. Link the same snapshot/master identities where applicable. Keep manifest hash relationships acyclic.
- `reports/coverage.parquet` gives dispositions by source/artifact/table/field. `reports/coverage.json` summarizes exact reconciliation counts.
- `reports/VALIDATION.md` states actual checks, results, limitations and evidence. `reports/validation.json` provides machine-readable evidence references.
- Source notices, exact package-member mappings, versioned code/configuration/dependencies, measured package inventory, and reviewable publication metadata.

The coverage summary includes `selected_sources`, `catalog_assets_expected`, `catalog_assets_accounted`, `catalog_tables_expected`, `catalog_tables_accounted`, `catalog_fields_expected`, `catalog_fields_accounted`, `usable_structured_tables`, `converted_tables`, `reused_parquet_tables`, `concrete_conversion_exceptions`, `reader_work_remaining`, `unaccounted_artifacts`, `unaccounted_tables`, `unaccounted_fields`, and `unresolved_references`. Counts must reconcile with the frozen catalogs. `reader_work_remaining`, unaccounted counts and unresolved references must be zero at completion. Converted, adopted and concretely excepted usable tables must sum to usable structured tables. A missing reader is not a concrete permanent exception.

The validation document identifies `master_build_id`, a `state` of `passed` or `passed_with_limitations`, and a `checks` mapping. Required check names: `inventory`, `parsing`, `values`, `counts`, `identity`, `references`, `direct_lineage`, `aggregate_lineage`, `time_geography`, `reuse`, `restart`, `package`, and `access`. Every check has a state and nonempty relative `evidence` file list. Concrete exceptions include their reasons and scope. Use `complete_with_limitations` when concrete exceptions remain.

The completion gate inspects the small manifests, metadata, counts and evidence references. It does not rehash the payload corpus. Compute payload digests, record counts and parsing summaries during the necessary conversion/packaging pass. Use focused representative reader, lineage and restart checks. Do not reconstruct the whole corpus, build it twice, reprofile every source after one repair, or compare historical versions.

Every original artifact and required dictionary/notice must resolve to an exact package/member or established private/reference-only disposition. Public package assembly must not expose private cleanup archives or credentials. Preserve release locations separately from artifact identity.

Public deposit is a separate action after the measured package and metadata are ready for review. No publication account or license decision blocks the authorized reader development and master build.

