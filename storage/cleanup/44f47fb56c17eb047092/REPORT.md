# Droplet storage cleanup

Updated UTC: 2026-12-14T21:36:25.106978+00:00

State: **complete**.

| Work | Files | Bytes |
|---|---:|---:|
| Inventoried | 179,256 | 241,635,449,632 |
| Verified off-host | 179,256 | 241,635,449,632 |
| Newly saved off-host | 64,565 | 152,683,039,623 |
| Local copies deleted | 179,096 | 241,628,981,893 |
| Remaining work | 0 | 0 |
| Held | 0 | 0 |

Allocated bytes unlinked (actual free-space change is in status.json): **238882189312**.

Protected operational directories, required code/control documents, and filesystem recovery entries are retained. Every deleted file has an off-host verification and a restoration receipt published before deletion. Logical file bytes and allocated filesystem bytes are separate; hard-linked copies do not each release disk blocks.

## Audit format

[AUDIT.json](AUDIT.json) identifies the retained published base and ordered immutable delta shards. Restoration deltas add receipts. Disposition changes replace the previous record for each path. Unchanged historical shards are not rewritten for progress updates.

## Held-file reasons

None.

## Current blockers

None.
