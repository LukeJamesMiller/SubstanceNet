# Droplet storage cleanup

Updated UTC: 2026-12-14T00:33:39.008155+00:00

State: **running**.

| Work | Files | Bytes |
|---|---:|---:|
| Inventoried | 179,248 | 241,634,957,763 |
| Verified off-host | 17,568 | 74,653,035,995 |
| Newly saved off-host | 0 | 0 |
| Local copies deleted | 9,743 | 74,321,192,062 |
| Remaining work | 169,353 | 167,307,697,731 |
| Held | 0 | 0 |

Allocated bytes unlinked (actual free-space change is in status.json): **71630823424**.

Protected operational directories, required code/control documents, and filesystem recovery entries are retained. Every deleted file has an off-host verification and a restoration receipt published before deletion. Logical file bytes and allocated filesystem bytes are separate; hard-linked copies do not each release disk blocks.

## Current blockers

None.
