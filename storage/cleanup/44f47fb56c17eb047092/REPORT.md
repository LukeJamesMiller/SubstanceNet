# Droplet storage cleanup

Updated UTC: 2026-12-14T20:33:11.998949+00:00

State: **blocked**.

| Work | Files | Bytes |
|---|---:|---:|
| Inventoried | 179,248 | 241,634,966,068 |
| Verified off-host | 118,984 | 237,660,137,914 |
| Newly saved off-host | 4,300 | 148,708,062,958 |
| Local copies deleted | 114,547 | 109,910,541,933 |
| Remaining work | 64,551 | 131,718,467,458 |
| Held | 42 | 351,825,208 |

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
- {'path': '/home/substancenet/SubstanceNet/collection_records/fcc-form477/archive-route-check/HANDOFF.md', 'reason': 'PreservationError: Tracked path has uncommitted changes; do not retire it'}
- {'path': '/mnt/substancenet_data/production-jobs/e9ec1268e482f85d/20261209T232920Z-5be5a609/20261209T232920Z-5be5a609-13e1a2679525/private_quarantine/doi-datalumos.body', 'reason': 'Private quarantine originals: no verified approved private preservation destination; retain locally.'}
- {'path': '/mnt/substancenet_data/production-jobs/e9ec1268e482f85d/20261209T232920Z-5be5a609/20261209T232920Z-5be5a609-13e1a2679525/private_quarantine/doi-harvard.body', 'reason': 'Private quarantine originals: no verified approved private preservation destination; retain locally.'}
- {'path': '/mnt/substancenet_data/production-jobs/e9ec1268e482f85d/20261209T232920Z-5be5a609/20261209T232920Z-5be5a609-13e1a2679525/private_quarantine/harvard-original-head.original-receipt.json', 'reason': 'Private quarantine originals: no verified approved private preservation destination; retain locally.'}
- {'path': '/mnt/substancenet_data/production-jobs/e9ec1268e482f85d/20261209T232920Z-5be5a609/20261209T232920Z-5be5a609-13e1a2679525/private_quarantine/ia-legacy-site.body', 'reason': 'Private quarantine originals: no verified approved private preservation destination; retain locally.'}
- {'path': '/mnt/substancenet_data/production-jobs/e9ec1268e482f85d/20261209T232920Z-5be5a609/20261209T232920Z-5be5a609-13e1a2679525/private_quarantine/ia-static-terms.body', 'reason': 'Private quarantine originals: no verified approved private preservation destination; retain locally.'}
- {'path': '/mnt/substancenet_data/production-jobs/e9ec1268e482f85d/20261209T232920Z-5be5a609/20261209T232920Z-5be5a609-13e1a2679525/private_quarantine/ia-terms.body', 'reason': 'Private quarantine originals: no verified approved private preservation destination; retain locally.'}
- {'path': '/mnt/substancenet_data/production-jobs/e9ec1268e482f85d/20261209T232920Z-5be5a609/20261209T232920Z-5be5a609-13e1a2679525/private_quarantine/wayback-terms.body', 'reason': 'Private quarantine originals: no verified approved private preservation destination; retain locally.'}
- {'path': '/mnt/substancenet_data/production-jobs/e9ec1268e482f85d/20261210T013227Z-766e1203/20261210T013227Z-766e1203-3aa1dfa64fff/private_quarantine/archive-catalog.body', 'reason': 'Private quarantine originals: no verified approved private preservation destination; retain locally.'}
