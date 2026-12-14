# Droplet storage cleanup

Updated UTC: 2026-12-14T21:35:12.017589+00:00

State: **running**.

| Work | Files | Bytes |
|---|---:|---:|
| Inventoried | 179,255 | 241,635,411,563 |
| Verified off-host | 179,254 | 241,635,263,052 |
| Newly saved off-host | 64,564 | 152,682,891,112 |
| Local copies deleted | 178,980 | 241,163,910,869 |
| Remaining work | 116 | 465,071,024 |
| Held | 0 | 0 |

Allocated bytes unlinked (actual free-space change is in status.json): **238416920576**.

Protected operational directories, required code/control documents, and filesystem recovery entries are retained. Every deleted file has an off-host verification and a restoration receipt published before deletion. Logical file bytes and allocated filesystem bytes are separate; hard-linked copies do not each release disk blocks.

## Audit format

[AUDIT.json](AUDIT.json) identifies the retained published base and ordered immutable delta shards. Restoration deltas add receipts. Disposition changes replace the previous record for each path. Unchanged historical shards are not rewritten for progress updates.

## Held-file reasons

None.

## Current blockers

None.
