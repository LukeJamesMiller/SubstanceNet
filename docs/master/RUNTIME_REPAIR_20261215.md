# Master runtime repair — December 15, 2026

## Observed problems

The conversion pool supported concurrent processes, but the supervisor had no repair-agent dispatcher. When the current batch drained, source/reader/lineage repairs ran through one model/tool loop.

The supervisor compacted oversized context by retaining only the last tool exchange and generic status. The owner supplied droplet measurements: 145 compactions; a 49,029-byte base context under a 120,000-byte input limit; and recent compactions only 20–50 seconds apart. Thirty recent commands repeatedly inspected ACS integration interfaces over approximately 134 seconds, with approximately eight seconds of actual shell time. These measurements identify repeated agent inspection, not an expensive verification command.

Status also preferred the last conversion batch's activity while the coordinator was doing other work. It exposed conversion counts without a denominator and carried the obsolete statement that production had not started.

## Changes

- The supervisor dispatches up to three independent repair agents. Idle conversion discovers failed/held families from the existing job journal. The agent can assign additional concrete work explicitly.
- Children use the installed model and current run's reservation-backed ledger. They inspect bounded evidence and return proposed patches or exact next operations. One coordinator applies changes and owns shared metadata.
- Each child returns findings after a bounded investigation. The twelfth request requires a result; there is no automatic thirteenth request for that assignment.
- Durable work memory records established findings, evidence and next actions. Compaction retains multiple complete recent tool exchanges. No model call is needed to compact context.
- Shared shell and GitHub reports show completed/total tracked jobs, separate frozen inventory coverage, conversion workers, repair agents, queued/ready work, concrete idle reasons and remaining allowance.
- Stale conversion activity no longer replaces current metadata work. Stale process IDs are cleared when no pool is running.

## Verification scope

Reuse the frozen census, original-preservation receipts, conversion receipts and established lineage. Reconciliation joins those records and resolves actual gaps. Refresh changed output roots only. New reader checks apply to the affected family; counts and hashes belong in necessary conversion or serialization passes. Final validation checks manifest/reference consistency and representative access/lineage. An observed defect must define the scope of any broader check.

Twenty-six focused local tests passed. They cover context retention, real concurrent test futures, shared accounting, stop/uncertain-request handling, bounded investigations, automatic dispatch and reporting. Tests used fake API responses and small fixtures; they did not make paid requests, inspect production payloads or reconstruct the collection.

## Activation

The process was stopped by the owner for this update. Code publication does not replace an already imported Python runtime. Use the existing restart helper in the droplet's persistent terminal:

```bash
git -C ~/SubstanceNet fetch origin main
git -C ~/SubstanceNet show origin/main:substancenet_master_resume_parallel.py | \
  ~/substancenet-runtime/.venv/bin/python - --repo ~/SubstanceNet
```

The helper preserves local edits, uses a fast-forward update and resumes the same task/run. It does not pass `--new-run`, reset spending or rebuild completed outputs. Expected runtime version: `2026-12-15-parquet-master-3`. Verify activation from the next actual checkpoint, including separate repair-agent assignments.
