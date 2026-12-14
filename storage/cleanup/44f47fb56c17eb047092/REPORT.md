# Droplet storage cleanup

Updated UTC: 2026-12-14T02:35:56.464310+00:00

State: **running**.

| Work | Files | Bytes |
|---|---:|---:|
| Inventoried | 179,248 | 241,634,966,068 |
| Verified off-host | 113,448 | 102,967,766,920 |
| Newly saved off-host | 14 | 20,964,431,287 |
| Local copies deleted | 98,654 | 102,459,136,802 |
| Remaining work | 80,444 | 139,169,872,589 |
| Held | 0 | 0 |

Allocated bytes unlinked (actual free-space change is in status.json): **99520147456**.

Protected operational directories, required code/control documents, and filesystem recovery entries are retained. Every deleted file has an off-host verification and a restoration receipt published before deletion. Logical file bytes and allocated filesystem bytes are separate; hard-linked copies do not each release disk blocks.

## Current blockers

None.
