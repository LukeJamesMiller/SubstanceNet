# Droplet storage cleanup

Updated UTC: 2026-12-14T20:29:35.670167+00:00

State: **blocked**.

| Work | Files | Bytes |
|---|---:|---:|
| Inventoried | 179,248 | 241,634,966,068 |
| Verified off-host | 114,731 | 196,013,467,202 |
| Newly saved off-host | 48 | 107,061,399,879 |
| Local copies deleted | 114,547 | 109,910,541,933 |
| Remaining work | 64,551 | 131,718,467,458 |
| Held | 58 | 15,164,580 |

Allocated bytes unlinked (actual free-space change is in status.json): **107001946112**.

Protected operational directories, required code/control documents, and filesystem recovery entries are retained. Every deleted file has an off-host verification and a restoration receipt published before deletion. Logical file bytes and allocated filesystem bytes are separate; hard-linked copies do not each release disk blocks.

## Audit format

[AUDIT.json](AUDIT.json) identifies the retained published base and ordered immutable delta shards. Restoration deltas add receipts. Disposition changes replace the previous record for each path. Unchanged historical shards are not rewritten for progress updates.

## Current blockers

- {'path': '/mnt/substancenet_data/hrsa-sites/gap-years/private_quarantine/sites-20220429160614.body', 'reason': 'Private quarantine originals: no verified approved private preservation destination; retain locally.'}
- {'path': '/mnt/substancenet_data/production-jobs/e9ec1268e482f85d/20261209T232920Z-5be5a609/20261209T232920Z-5be5a609-13e1a2679525/private_quarantine/cdx-legacy-path.body', 'reason': 'Private quarantine originals: no verified approved private preservation destination; retain locally.'}
- {'path': '/mnt/substancenet_data/production-jobs/e9ec1268e482f85d/20261209T232920Z-5be5a609/20261209T232920Z-5be5a609-13e1a2679525/private_quarantine/datalumos-collection.body', 'reason': 'Private quarantine originals: no verified approved private preservation destination; retain locally.'}
- {'path': '/mnt/substancenet_data/production-jobs/e9ec1268e482f85d/20261209T232920Z-5be5a609/20261209T232920Z-5be5a609-13e1a2679525/private_quarantine/datalumos-datacite.body', 'reason': 'Private quarantine originals: no verified approved private preservation destination; retain locally.'}
- {'path': '/mnt/substancenet_data/production-jobs/e9ec1268e482f85d/20261209T232920Z-5be5a609/20261209T232920Z-5be5a609-13e1a2679525/private_quarantine/datalumos-project.body', 'reason': 'Private quarantine originals: no verified approved private preservation destination; retain locally.'}
- {'path': '/mnt/substancenet_data/production-jobs/e9ec1268e482f85d/20261209T232920Z-5be5a609/20261209T232920Z-5be5a609-13e1a2679525/private_quarantine/datalumos-terms.body', 'reason': 'Private quarantine originals: no verified approved private preservation destination; retain locally.'}
- {'path': '/mnt/substancenet_data/production-jobs/e9ec1268e482f85d/20261209T232920Z-5be5a609/20261209T232920Z-5be5a609-13e1a2679525/private_quarantine/doi-datalumos.body', 'reason': 'Private quarantine originals: no verified approved private preservation destination; retain locally.'}
- {'path': '/mnt/substancenet_data/production-jobs/e9ec1268e482f85d/20261209T232920Z-5be5a609/20261209T232920Z-5be5a609-13e1a2679525/private_quarantine/doi-harvard.body', 'reason': 'Private quarantine originals: no verified approved private preservation destination; retain locally.'}
- {'path': '/mnt/substancenet_data/production-jobs/e9ec1268e482f85d/20261209T232920Z-5be5a609/20261209T232920Z-5be5a609-13e1a2679525/private_quarantine/harvard-api.body', 'reason': 'Private quarantine originals: no verified approved private preservation destination; retain locally.'}
- {'path': '/mnt/substancenet_data/production-jobs/e9ec1268e482f85d/20261209T232920Z-5be5a609/20261209T232920Z-5be5a609-13e1a2679525/private_quarantine/harvard-license.body', 'reason': 'Private quarantine originals: no verified approved private preservation destination; retain locally.'}
- {'path': '/mnt/substancenet_data/production-jobs/e9ec1268e482f85d/20261209T232920Z-5be5a609/20261209T232920Z-5be5a609-13e1a2679525/private_quarantine/harvard-original-head.original-receipt.json', 'reason': 'Private quarantine originals: no verified approved private preservation destination; retain locally.'}
- {'path': '/mnt/substancenet_data/production-jobs/e9ec1268e482f85d/20261209T232920Z-5be5a609/20261209T232920Z-5be5a609-13e1a2679525/private_quarantine/ia-help-rights.body', 'reason': 'Private quarantine originals: no verified approved private preservation destination; retain locally.'}
- {'path': '/mnt/substancenet_data/production-jobs/e9ec1268e482f85d/20261209T232920Z-5be5a609/20261209T232920Z-5be5a609-13e1a2679525/private_quarantine/ia-legacy-site.body', 'reason': 'Private quarantine originals: no verified approved private preservation destination; retain locally.'}
- {'path': '/mnt/substancenet_data/production-jobs/e9ec1268e482f85d/20261209T232920Z-5be5a609/20261209T232920Z-5be5a609-13e1a2679525/private_quarantine/ia-router.body', 'reason': 'Private quarantine originals: no verified approved private preservation destination; retain locally.'}
- {'path': '/mnt/substancenet_data/production-jobs/e9ec1268e482f85d/20261209T232920Z-5be5a609/20261209T232920Z-5be5a609-13e1a2679525/private_quarantine/ia-static-terms.body', 'reason': 'Private quarantine originals: no verified approved private preservation destination; retain locally.'}
- {'path': '/mnt/substancenet_data/production-jobs/e9ec1268e482f85d/20261209T232920Z-5be5a609/20261209T232920Z-5be5a609-13e1a2679525/private_quarantine/ia-terms.body', 'reason': 'Private quarantine originals: no verified approved private preservation destination; retain locally.'}
- {'path': '/mnt/substancenet_data/production-jobs/e9ec1268e482f85d/20261209T232920Z-5be5a609/20261209T232920Z-5be5a609-13e1a2679525/private_quarantine/icpsr-terms-current.body', 'reason': 'Private quarantine originals: no verified approved private preservation destination; retain locally.'}
- {'path': '/mnt/substancenet_data/production-jobs/e9ec1268e482f85d/20261209T232920Z-5be5a609/20261209T232920Z-5be5a609-13e1a2679525/private_quarantine/robots-doi-canonical.body', 'reason': 'Private quarantine originals: no verified approved private preservation destination; retain locally.'}
- {'path': '/mnt/substancenet_data/production-jobs/e9ec1268e482f85d/20261209T232920Z-5be5a609/20261209T232920Z-5be5a609-13e1a2679525/private_quarantine/wayback-help.body', 'reason': 'Private quarantine originals: no verified approved private preservation destination; retain locally.'}
- {'path': '/mnt/substancenet_data/production-jobs/e9ec1268e482f85d/20261209T232920Z-5be5a609/20261209T232920Z-5be5a609-13e1a2679525/private_quarantine/wayback-terms.body', 'reason': 'Private quarantine originals: no verified approved private preservation destination; retain locally.'}
- {'path': '/mnt/substancenet_data/production-jobs/e9ec1268e482f85d/20261209T232920Z-5be5a609/20261209T232920Z-5be5a609-a887f2e7fc56/private_quarantine/substancenet-row28-quarantine-1ey21vz0/official-site-map.original', 'reason': 'Private quarantine originals: no verified approved private preservation destination; retain locally.'}
- {'path': '/mnt/substancenet_data/production-jobs/e9ec1268e482f85d/20261209T232920Z-5be5a609/20261209T232920Z-5be5a609-a887f2e7fc56/private_quarantine/substancenet-row28-quarantine-80zvnhve/product-search.original', 'reason': 'Private quarantine originals: no verified approved private preservation destination; retain locally.'}
- {'path': '/mnt/substancenet_data/production-jobs/e9ec1268e482f85d/20261209T232920Z-5be5a609/20261209T232920Z-5be5a609-a887f2e7fc56/private_quarantine/substancenet-row28-quarantine-8o_oywh4/archive-search.original', 'reason': 'Private quarantine originals: no verified approved private preservation destination; retain locally.'}
- {'path': '/mnt/substancenet_data/production-jobs/e9ec1268e482f85d/20261209T232920Z-5be5a609/20261209T232920Z-5be5a609-a887f2e7fc56/private_quarantine/substancenet-row28-quarantine-bon9nkyb/official-search.original', 'reason': 'Private quarantine originals: no verified approved private preservation destination; retain locally.'}
- {'path': '/mnt/substancenet_data/production-jobs/e9ec1268e482f85d/20261209T232920Z-5be5a609/20261209T232920Z-5be5a609-a887f2e7fc56/private_quarantine/substancenet-row28-quarantine-e52pdw07/portal-related-resources.original', 'reason': 'Private quarantine originals: no verified approved private preservation destination; retain locally.'}
- {'path': '/mnt/substancenet_data/production-jobs/e9ec1268e482f85d/20261209T232920Z-5be5a609/20261209T232920Z-5be5a609-a887f2e7fc56/private_quarantine/substancenet-row28-quarantine-htuxbmsl/portal-faq.original', 'reason': 'Private quarantine originals: no verified approved private preservation destination; retain locally.'}
- {'path': '/mnt/substancenet_data/production-jobs/e9ec1268e482f85d/20261209T232920Z-5be5a609/20261209T232920Z-5be5a609-a887f2e7fc56/private_quarantine/substancenet-row28-quarantine-jzr4vcfs/health-sites-dashboard.original', 'reason': 'Private quarantine originals: no verified approved private preservation destination; retain locally.'}
- {'path': '/mnt/substancenet_data/production-jobs/e9ec1268e482f85d/20261209T232920Z-5be5a609/20261209T232920Z-5be5a609-a887f2e7fc56/private_quarantine/substancenet-row28-quarantine-mb3t5xok/health-sites-explorer.original', 'reason': 'Private quarantine originals: no verified approved private preservation destination; retain locally.'}
- {'path': '/mnt/substancenet_data/production-jobs/e9ec1268e482f85d/20261209T232920Z-5be5a609/20261209T232920Z-5be5a609-a887f2e7fc56/private_quarantine/substancenet-row28-quarantine-oevelhkd/product-filter.original', 'reason': 'Private quarantine originals: no verified approved private preservation destination; retain locally.'}
- {'path': '/mnt/substancenet_data/production-jobs/e9ec1268e482f85d/20261209T232920Z-5be5a609/20261209T232920Z-5be5a609-a887f2e7fc56/private_quarantine/substancenet-row28-quarantine-pnz07epc/sites-by-state-report.original', 'reason': 'Private quarantine originals: no verified approved private preservation destination; retain locally.'}
