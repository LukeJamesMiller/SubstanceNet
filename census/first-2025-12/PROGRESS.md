# SubstanceNet census progress

Updated (UTC): 2026-12-12T18:11:15.841085+00:00
State: **failed**. Stage: **preparation — preparation**.
Snapshot: first-2025-12. Run: 20261212T181114Z-census-5fec7782.

Sources fully assessed: **0/0**. Inventoried: 0/0. Data-bearing sources profiled: 0/0.
Artifacts inventoried: 0; total not yet fixed.
Tables described: 0; schemas: 0; field definitions: 0; finished stages: 0/6.
Failed: 0; blocked: 0; pending: 0; limited: 0.

Current activity: Census execution failed; saved findings and checkpoints are retained.
Stop reason: none
Repair supervisor: **preparing**; packets 0/3; model calls 0/40. Repair supervision initializes after repository and collection checks.
Retained previous checkpoint (awaiting input validation): {'sources_total': 55, 'data_sources_total': 54, 'sources_assessed': 0, 'sources_inventoried': 54, 'sources_profiled': 8, 'excluded_dispositions_assessed': 0, 'artifacts_inventoried': 66539, 'artifacts_total': None, 'inventory_fixed': False, 'assets_profiled': 1552, 'products_assessed': 133, 'tables_described': 361, 'schemas_described': 37, 'fields_described': 516, 'pending': 53, 'running': 0, 'failed': 2, 'blocked': 0, 'limited': 0}
Last useful progress (UTC): 2026-12-12T18:11:14.530655+00:00
Workers: 0/1. Capacity is being measured.

## Active workers

| Worker | Source | Artifact | Operation | Progress |
|---|---|---|---|---|
| — | — | — | Census execution failed; saved findings and checkpoints are retained. | — |

## Issues and next actions

- **census-0001**: RuntimeError: Git publication check failed before census work. Use the existing authenticated Git setup or export the existing repository token as SUBSTANCENET_RELEASE_TOKEN, GITHUB_TOKEN, GH_TOKEN or GITHUB_API_TOKEN. No credential values need to be printed or pasted. Git push failed: fatal: could not read Username for 'https://github.com': terminal prompts disabled  at substancenet_execution_census.py:975 (execute) Next: Resume after correcting the recorded failure.

## Whole-source progress

| Row | Source | Collection state | Census state | Inventory | Profile | Artifacts | Fields | Current work / limitation |
|---:|---|---|---|---|---|---:|---:|---|

## Publication and resources

Current publication state: pending.
Last confirmed remote checkpoint before this report: none at none.
Any local checkpoint newer than that confirmation is pending until a successful push.
Publication issue: none.
Profile allowance reserved: 1992903168/4294967296 bytes. Reported profile reads: 1764333125 bytes.
Routine census model calls: 0; repair model calls: 0. Run estimate: USD 0.0000. Cumulative project estimate: USD 603.7719.
