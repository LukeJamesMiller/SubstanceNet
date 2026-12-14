# Droplet storage cleanup

Updated UTC: 2026-12-14T20:34:16.185718+00:00

State: **blocked**.

| Work | Files | Bytes |
|---|---:|---:|
| Inventoried | 179,248 | 241,634,966,068 |
| Verified off-host | 131,839 | 241,114,210,431 |
| Newly saved off-host | 17,155 | 152,162,135,475 |
| Local copies deleted | 114,547 | 109,910,541,933 |
| Remaining work | 64,551 | 131,718,467,458 |
| Held | 46 | 353,686,044 |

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
- {'path': '/home/substancenet/SubstanceNet/census/first-2025-12/catalog/issues-00001.jsonl', 'reason': 'PreservationError: Tracked path has uncommitted changes; do not retire it'}
- {'path': '/home/substancenet/SubstanceNet/census/first-2025-12/catalog/measurements-00001.jsonl', 'reason': 'PreservationError: Tracked path has uncommitted changes; do not retire it'}
- {'path': '/home/substancenet/SubstanceNet/collection_records/fcc-form477/archive-route-check/HANDOFF.md', 'reason': 'PreservationError: Tracked path has uncommitted changes; do not retire it'}
- {'path': '/mnt/substancenet_data/census/e9ec1268e482f85d/first-2025-12/repair-workspaces/20261212T211151Z-census-bb2b3fa8/repair-0211531aea888fa9b9cf/code/substancenet_census_readers.py', 'reason': 'PreservationError: Tracked path has uncommitted changes; do not retire it'}
- {'path': '/mnt/substancenet_data/census/e9ec1268e482f85d/first-2025-12/repair-workspaces/20261213T154522Z-census-93f7966d/repair-6e1dea2942200f389943-attempt-49515fb5c0/code/substancenet_census_measurements.py', 'reason': 'PreservationError: Tracked path has uncommitted changes; do not retire it'}
- {'path': '/mnt/substancenet_data/census/e9ec1268e482f85d/first-2025-12/repair-workspaces/20261213T174700Z-census-936e0976/repair-6e3fe9e5b8e3e907892e-attempt-a774e822af/code/substancenet_census_worker_catalog.py', 'reason': 'PreservationError: Tracked path has uncommitted changes; do not retire it'}
- {'path': '/mnt/substancenet_data/census/e9ec1268e482f85d/first-2025-12/repair-workspaces/20261213T174700Z-census-936e0976/repair-e3c9bc5d0a4ae7b061b7-attempt-b828eb6f6a/code/substancenet_census_worker_catalog.py', 'reason': 'PreservationError: Tracked path has uncommitted changes; do not retire it'}
- {'path': '/mnt/substancenet_data/production-jobs/e9ec1268e482f85d/20261209T232920Z-5be5a609/20261209T232920Z-5be5a609-13e1a2679525/private_quarantine/doi-datalumos.body', 'reason': 'Private quarantine originals: no verified approved private preservation destination; retain locally.'}
- {'path': '/mnt/substancenet_data/production-jobs/e9ec1268e482f85d/20261209T232920Z-5be5a609/20261209T232920Z-5be5a609-13e1a2679525/private_quarantine/doi-harvard.body', 'reason': 'Private quarantine originals: no verified approved private preservation destination; retain locally.'}
