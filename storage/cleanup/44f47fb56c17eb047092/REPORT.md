# Droplet storage cleanup

Updated UTC: 2026-12-13T23:55:37.876619+00:00

State: **running**.

| Work | Files | Bytes |
|---|---:|---:|
| Inventoried | 179,248 | 241,634,957,763 |
| Verified off-host | 8,910 | 56,276,008,375 |
| Newly saved off-host | 0 | 0 |
| Local copies deleted | 8,910 | 56,276,008,375 |
| Remaining work | 170,338 | 185,358,949,388 |
| Held | 0 | 0 |

Allocated bytes unlinked (actual free-space change is in status.json): **56275824640**.

Protected operational directories, required code/control documents, and filesystem recovery entries are retained. Every deleted file has an off-host verification and a restoration receipt published before deletion. Logical file bytes and allocated filesystem bytes are separate; hard-linked copies do not each release disk blocks.

## Current blockers

None.
