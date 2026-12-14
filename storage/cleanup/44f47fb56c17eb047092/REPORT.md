# Droplet storage cleanup

Updated UTC: 2026-12-14T21:35:30.505391+00:00

State: **running**.

| Work | Files | Bytes |
|---|---:|---:|
| Inventoried | 179,255 | 241,635,411,563 |
| Verified off-host | 179,255 | 241,635,411,563 |
| Newly saved off-host | 64,565 | 152,683,039,623 |
| Local copies deleted | 179,095 | 241,628,833,382 |
| Remaining work | 1 | 148,511 |
| Held | 0 | 0 |

Allocated bytes unlinked (actual free-space change is in status.json): **238882037760**.

Protected operational directories, required code/control documents, and filesystem recovery entries are retained. Every deleted file has an off-host verification and a restoration receipt published before deletion. Logical file bytes and allocated filesystem bytes are separate; hard-linked copies do not each release disk blocks.

## Audit format

[AUDIT.json](AUDIT.json) identifies the retained published base and ordered immutable delta shards. Restoration deltas add receipts. Disposition changes replace the previous record for each path. Unchanged historical shards are not rewritten for progress updates.

## Held-file reasons

None.

## Current blockers

None.
