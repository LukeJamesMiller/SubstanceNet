# Droplet storage cleanup

Updated UTC: 2026-12-14T20:42:24.699521+00:00

State: **blocked**.

| Work | Files | Bytes |
|---|---:|---:|
| Inventoried | 179,254 | 241,635,263,052 |
| Verified off-host | 179,131 | 241,169,989,390 |
| Newly saved off-host | 64,449 | 152,217,968,599 |
| Local copies deleted | 178,980 | 241,163,910,869 |
| Remaining work | 123 | 465,273,662 |
| Held | 115 | 464,922,513 |

Allocated bytes unlinked (actual free-space change is in status.json): **238416920576**.

Protected operational directories, required code/control documents, and filesystem recovery entries are retained. Every deleted file has an off-host verification and a restoration receipt published before deletion. Logical file bytes and allocated filesystem bytes are separate; hard-linked copies do not each release disk blocks.

## Audit format

[AUDIT.json](AUDIT.json) identifies the retained published base and ordered immutable delta shards. Restoration deltas add receipts. Disposition changes replace the previous record for each path. Unchanged historical shards are not rewritten for progress updates.

## Current blockers

- {'path': '/home/substancenet/substancenet-release-staging', 'reason': 'Configured root is a symbolic link'}
- {'path': '/home/substancenet/SubstanceNet/census/first-2025-12/catalog/assets-00010.jsonl', 'reason': 'PreservationError: Tracked path has uncommitted changes; do not retire it'}
- {'path': '/home/substancenet/SubstanceNet/census/first-2025-12/catalog/assets-00011.jsonl', 'reason': 'PreservationError: Tracked path has uncommitted changes; do not retire it'}
- {'path': '/home/substancenet/SubstanceNet/census/first-2025-12/catalog/assets-00012.jsonl', 'reason': 'PreservationError: Tracked path has uncommitted changes; do not retire it'}
- {'path': '/home/substancenet/SubstanceNet/census/first-2025-12/catalog/assets-00013.jsonl', 'reason': 'PreservationError: Tracked path has uncommitted changes; do not retire it'}
- {'path': '/home/substancenet/SubstanceNet/census/first-2025-12/catalog/assets-00014.jsonl', 'reason': 'PreservationError: Tracked path has uncommitted changes; do not retire it'}
- {'path': '/home/substancenet/SubstanceNet/census/first-2025-12/catalog/assets-00015.jsonl', 'reason': 'PreservationError: Tracked path has uncommitted changes; do not retire it'}
- {'path': '/home/substancenet/SubstanceNet/census/first-2025-12/catalog/assets-00016.jsonl', 'reason': 'PreservationError: Tracked path has uncommitted changes; do not retire it'}
- {'path': '/home/substancenet/SubstanceNet/census/first-2025-12/catalog/assets-00017.jsonl', 'reason': 'PreservationError: Tracked path has uncommitted changes; do not retire it'}
- {'path': '/home/substancenet/SubstanceNet/census/first-2025-12/catalog/assets-00018.jsonl', 'reason': 'PreservationError: Tracked path has uncommitted changes; do not retire it'}
- {'path': '/home/substancenet/SubstanceNet/census/first-2025-12/catalog/assets-00019.jsonl', 'reason': 'PreservationError: Tracked path has uncommitted changes; do not retire it'}
- {'path': '/home/substancenet/SubstanceNet/census/first-2025-12/catalog/assets-00020.jsonl', 'reason': 'PreservationError: Tracked path has uncommitted changes; do not retire it'}
- {'path': '/home/substancenet/SubstanceNet/census/first-2025-12/catalog/assets-00021.jsonl', 'reason': 'PreservationError: Tracked path has uncommitted changes; do not retire it'}
- {'path': '/home/substancenet/SubstanceNet/census/first-2025-12/catalog/assets-00022.jsonl', 'reason': 'PreservationError: Tracked path has uncommitted changes; do not retire it'}
- {'path': '/home/substancenet/SubstanceNet/census/first-2025-12/catalog/assets-00023.jsonl', 'reason': 'PreservationError: Tracked path has uncommitted changes; do not retire it'}
- {'path': '/home/substancenet/SubstanceNet/census/first-2025-12/catalog/assets-00024.jsonl', 'reason': 'PreservationError: Tracked path has uncommitted changes; do not retire it'}
- {'path': '/home/substancenet/SubstanceNet/census/first-2025-12/catalog/assets-00025.jsonl', 'reason': 'PreservationError: Tracked path has uncommitted changes; do not retire it'}
- {'path': '/home/substancenet/SubstanceNet/census/first-2025-12/catalog/assets-00026.jsonl', 'reason': 'PreservationError: Tracked path has uncommitted changes; do not retire it'}
- {'path': '/home/substancenet/SubstanceNet/census/first-2025-12/catalog/assets-00027.jsonl', 'reason': 'PreservationError: Tracked path has uncommitted changes; do not retire it'}
- {'path': '/home/substancenet/SubstanceNet/census/first-2025-12/catalog/assets-00028.jsonl', 'reason': 'PreservationError: Tracked path has uncommitted changes; do not retire it'}
- {'path': '/home/substancenet/SubstanceNet/census/first-2025-12/catalog/assets-00029.jsonl', 'reason': 'PreservationError: Tracked path has uncommitted changes; do not retire it'}
- {'path': '/home/substancenet/SubstanceNet/census/first-2025-12/catalog/assets-00030.jsonl', 'reason': 'PreservationError: Tracked path has uncommitted changes; do not retire it'}
- {'path': '/home/substancenet/SubstanceNet/census/first-2025-12/catalog/contributions-00001.jsonl', 'reason': 'PreservationError: Tracked path has uncommitted changes; do not retire it'}
- {'path': '/home/substancenet/SubstanceNet/census/first-2025-12/catalog/dispositions-00001.jsonl', 'reason': 'PreservationError: Tracked path has uncommitted changes; do not retire it'}
- {'path': '/home/substancenet/SubstanceNet/census/first-2025-12/catalog/dispositions-00002.jsonl', 'reason': 'PreservationError: Tracked path has uncommitted changes; do not retire it'}
- {'path': '/home/substancenet/SubstanceNet/census/first-2025-12/catalog/dispositions-00003.jsonl', 'reason': 'PreservationError: Tracked path has uncommitted changes; do not retire it'}
- {'path': '/home/substancenet/SubstanceNet/census/first-2025-12/catalog/issues-00001.jsonl', 'reason': 'PreservationError: Tracked path has uncommitted changes; do not retire it'}
- {'path': '/home/substancenet/SubstanceNet/census/first-2025-12/catalog/locations-00001.jsonl', 'reason': 'PreservationError: Tracked path has uncommitted changes; do not retire it'}
- {'path': '/home/substancenet/SubstanceNet/census/first-2025-12/catalog/locations-00002.jsonl', 'reason': 'PreservationError: Tracked path has uncommitted changes; do not retire it'}
- {'path': '/home/substancenet/SubstanceNet/census/first-2025-12/catalog/measurements-00001.jsonl', 'reason': 'PreservationError: Tracked path has uncommitted changes; do not retire it'}
- {'path': '/home/substancenet/SubstanceNet/census/first-2025-12/catalog/objects-00001.jsonl', 'reason': 'PreservationError: Tracked path has uncommitted changes; do not retire it'}
