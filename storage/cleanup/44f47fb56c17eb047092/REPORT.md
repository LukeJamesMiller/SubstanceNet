# Droplet storage cleanup

Updated UTC: 2026-12-14T20:36:44.790021+00:00

State: **blocked**.

| Work | Files | Bytes |
|---|---:|---:|
| Inventoried | 179,248 | 241,634,966,068 |
| Verified off-host | 160,488 | 241,165,266,533 |
| Newly saved off-host | 45,804 | 152,213,191,577 |
| Local copies deleted | 114,547 | 109,910,541,933 |
| Remaining work | 64,551 | 131,718,467,458 |
| Held | 128 | 464,924,601 |

Allocated bytes unlinked (actual free-space change is in status.json): **107001946112**.

Protected operational directories, required code/control documents, and filesystem recovery entries are retained. Every deleted file has an off-host verification and a restoration receipt published before deletion. Logical file bytes and allocated filesystem bytes are separate; hard-linked copies do not each release disk blocks.

## Audit format

[AUDIT.json](AUDIT.json) identifies the retained published base and ordered immutable delta shards. Restoration deltas add receipts. Disposition changes replace the previous record for each path. Unchanged historical shards are not rewritten for progress updates.

## Current blockers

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
