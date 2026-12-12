# SubstanceNet census progress

Updated (UTC): 2026-12-12T22:55:12.367210+00:00
State: **failed**. Stage: **preparation — preparation**.
Snapshot: first-2025-12. Run: 20261212T225511Z-census-13bd1ca4.

Sources fully assessed: **0/0**. Inventoried: 0/0. Data-bearing sources profiled: 0/0.
Artifacts inventoried: 0; total not yet fixed.
Tables described: 0; schemas: 0; field definitions: 0; finished stages: 0/6.
Native evidence: 0/0 applicable artifacts; products 0/0; unfinished artifacts 0; unfinished products 0.
Failed: 0; blocked: 0; pending: 0; limited: 0.

Current activity: Census execution failed; saved findings and checkpoints are retained.
Stop reason: none
Repair supervisor: **preparing**; packets 0/0; model calls 0/40. Repair supervision initializes after repository and collection checks.
Retained previous checkpoint (awaiting input validation): {'sources_total': 55, 'data_sources_total': 54, 'sources_assessed': 0, 'sources_inventoried': 53, 'sources_profiled': 0, 'excluded_dispositions_assessed': 0, 'artifacts_inventoried': 26490, 'artifacts_total': None, 'inventory_fixed': False, 'assets_profiled': 0, 'assets_required': 26490, 'assets_pending': 26490, 'products_assessed': 0, 'products_total': 6262, 'products_pending': 6262, 'tables_described': 0, 'schemas_described': 0, 'fields_described': 0, 'pending': 53, 'running': 2, 'failed': 0, 'blocked': 0, 'limited': 0}
Last useful progress (UTC): 2026-12-12T22:55:11.909153+00:00
Workers: 0/1. Capacity is being measured.

Worker queue: {'mode': 'event-driven', 'queued_sources': 0, 'repair_targets': [], 'repair_running': False}
Measured process resources: {'process_cpu_seconds': 0.16, 'parent_cpu_seconds': 0.16, 'process_cpu_equivalents': None, 'process_resident_bytes': 30236672, 'parent_resident_bytes': 30236672, 'workers_resident_bytes': 0, 'effective_cpu_count': None, 'scope': 'supervisor and observed owned process trees; repair tools share reserved memory admission'}

Memory management: source and analysis processes exit after durable writes; catalogs remain on disk. {'mode': 'isolated processes with disk-backed evidence', 'headroom_bytes': 805306368, 'repair_reserve_bytes': 536870912, 'available_bytes': 7727886336, 'unreserved_bytes': 6385709056, 'reserved_bytes': 0, 'active_reservations': 0, 'workers_resident_bytes': 0, 'workers_cpu_seconds': 0.0, 'memory_yields': 0}

## Active workers

| Worker | Source | Artifact | Operation | Progress | Last progress | RAM used / reserved |
|---|---|---|---|---|---|---|
| — | — | — | Census execution failed; saved findings and checkpoints are retained. | — | — | — |

## Issues and next actions

- **census-0001**: RuntimeError: Git publication check failed before census work. Use the existing authenticated Git setup or export the existing repository token as SUBSTANCENET_RELEASE_TOKEN, GITHUB_TOKEN, GH_TOKEN or GITHUB_API_TOKEN. No credential values need to be printed or pasted. Git push failed: fatal: could not read Username for 'https://github.com': terminal prompts disabled  at substancenet_execution_census.py:1523 (execute) Next: Resume after correcting the recorded failure.

## Whole-source progress

| Row | Source | Collection state | Census state | Inventory | Profile | Artifacts | Fields | Current work / limitation |
|---:|---|---|---|---|---|---:|---:|---|

## Publication and resources

Current publication state: pending.
Last confirmed remote checkpoint before this report: c6184e4712e42b15f274007fa875f157a7ab8816 at 2026-12-12T21:16:50.711871+00:00.
Any local checkpoint newer than that confirmation is pending until a successful push.
Publication issue: none.
Git authentication route: existing_git_authentication; environment source: none; push preflight: not verified.
Profile allowance: no total cutoff. Reported profile reads: 0 bytes.
Representation measurement allowance: {'mode': 'finite allowance will be derived from all source/schema/format/grain groups at the metadata checkpoint', 'requested_bytes': 0, 'requested_seconds': 0, 'requested_samples': 0, 'zero_means': 'automatic workload-derived allowance'}
Routine census model calls: 0; repair model calls: 0. Run estimate: USD 0.0000. Cumulative project estimate: USD 604.2589.
