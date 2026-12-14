# Droplet storage cleanup

Updated UTC: 2026-12-14T00:43:42.219640+00:00

State: **running**.

| Work | Files | Bytes |
|---|---:|---:|
| Inventoried | 179,248 | 241,634,957,763 |
| Verified off-host | 17,568 | 74,653,035,995 |
| Newly saved off-host | 0 | 0 |
| Local copies deleted | 17,416 | 74,646,968,025 |
| Remaining work | 161,680 | 166,981,921,768 |
| Held | 0 | 0 |

Allocated bytes unlinked (actual free-space change is in status.json): **71973511168**.

Protected operational directories, required code/control documents, and filesystem recovery entries are retained. Every deleted file has an off-host verification and a restoration receipt published before deletion. Logical file bytes and allocated filesystem bytes are separate; hard-linked copies do not each release disk blocks.

## Current blockers

None.
