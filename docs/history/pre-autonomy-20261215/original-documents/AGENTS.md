# SubstanceNet agent directions

The current task is the Parquet master interface for the closed `first-2025-12` collection. Collection, census, and storage cleanup are complete.

1. Read [MASTER.md](MASTER.md), [current owner instructions](OVERRIDES.md), [the complete master contract](protocols/parquet_master_handoff.md), [standing rules](protocols/standing_rules.md), and [status](STATUS.md).
2. Run `substancenet_master.py` for this stage. Use its independent task journal and new master spending epoch. The owner authorized starting spending at zero, with a $200 master-project cap and $30 per run. Preserve earlier spending records. A new run never resets the master project's total.
3. Freeze inputs at evidence revision `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`. Read only catalog shards named in the active census manifest. Reconstruct fragmented records. Use the final cleanup audit to resolve exact preserved bytes; old local paths may have been intentionally removed.
4. Build native Parquet table families, indexed provenance, a read-only interface, and an upload-ready collection linking original snapshots, data, metadata, and code. Implement missing readers for all usable structured inputs. An unfinished reader remains work pending.
5. Preserve source values, lexical identifiers, duplicate occurrences, statuses, uncertainty, units, time and geography distinctions. Keep direct record/field locators. Existing aggregates require exact input files/tables and their recorded operation, not enormous raw-row contribution lists.
6. Leave scientific choices explicit for later builders. Do not silently create a common county/month panel, impute, normalize, allocate, select sources, collapse editions, substitute observations, or reinterpret native geography.
7. Use deterministic coherent batches with measured memory, CPU and disk admission. Reuse restored archives, valid hashes, compatible outputs and existing Parquet. Use model reasoning for reader implementation and concrete repairs. Do not require model calls between successful batches.
   The owner explicitly reaffirmed parallel execution and agent management of workers. Use the implemented process pool for substantial conversions. Select desired concurrency within the existing configured ceiling; workers may outnumber CPU cores. A serial loop with a reported `max_workers` setting does not satisfy this instruction. Preserve one coordinator for journals, provenance and manifest publication, and report the measured reason for reduced admission.
   The owner further requires independent repair agents when conversion workers cannot run. Use the master's repair-agent pool for source selectors, readers, lineage and other concrete blockers. Up to three repair agents share the same run ledger while the coordinator integrates results. Report conversion processes and repair agents separately. Keep a durable concrete plan with `record_plan`; batch related reads and proceed to implementation instead of repeatedly locating the same interfaces.
8. Keep terminal and GitHub reports synchronized from the stage journal. Show completed/total tracked conversion jobs, failed and held jobs, the frozen inventory total, and whether whole-master coverage is reconciled. Show active conversion workers and repair agents, their assignments, admission or idle reasons, spending and publication status. Distinguish batch totals, catalog identities, Parquet partitions and files. Unknown totals stay unknown.
9. Verify representative reader and provenance cases, count records during conversion, and check metadata references. Do not repeat whole-source scans, original reconstruction, whole-build comparisons, or historical comparisons without a concrete defect requiring them.
   Reuse the completed census, restoration records, verified conversion receipts and already established lineage. Reconciliation joins these records and resolves actual gaps; it does not recreate their evidence. Refresh only changed output roots. Record the defect and affected scope before broadening a check.
10. Commit completed code, instructions and reports to `main`; preserve local edits and history. Bulk work stays on the production volume. Preserve private evidence and source conditions. Never include credentials or unrelated cleanup bundles in the public package.
11. Finish only when actual data, provenance, coverage, validation and package evidence agree. Preparing this launcher is not completion of the master. Public deposit follows separate review of the concrete release; do not invent an approval gate for authorized development.

Earlier controls are retained in [the pre-master archive](docs/history/pre-master-20261214/README.md). Do not restart completed collection, census, or cleanup tasks.




