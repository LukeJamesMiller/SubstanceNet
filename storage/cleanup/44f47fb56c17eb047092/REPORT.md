# Droplet storage cleanup

Updated UTC: 2026-12-14T02:37:17.241912+00:00

State: **running**.

| Work | Files | Bytes |
|---|---:|---:|
| Inventoried | 179,248 | 241,634,966,068 |
| Verified off-host | 113,448 | 102,967,766,920 |
| Newly saved off-host | 14 | 20,964,431,287 |
| Local copies deleted | 113,298 | 102,961,810,243 |
| Remaining work | 65,800 | 138,667,199,148 |
| Held | 0 | 0 |

Allocated bytes unlinked (actual free-space change is in status.json): **100048850944**.

Protected operational directories, required code/control documents, and filesystem recovery entries are retained. Every deleted file has an off-host verification and a restoration receipt published before deletion. Logical file bytes and allocated filesystem bytes are separate; hard-linked copies do not each release disk blocks.

## Current blockers

None.
