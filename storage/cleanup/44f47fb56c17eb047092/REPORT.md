# Droplet storage cleanup

Updated UTC: 2026-12-14T01:57:26.837759+00:00

State: **running**.

| Work | Files | Bytes |
|---|---:|---:|
| Inventoried | 179,248 | 241,634,957,763 |
| Verified off-host | 71,644 | 77,901,596,837 |
| Newly saved off-host | 0 | 0 |
| Local copies deleted | 71,491 | 77,895,527,658 |
| Remaining work | 107,605 | 163,733,362,135 |
| Held | 0 | 0 |

Allocated bytes unlinked (actual free-space change is in status.json): **74887213056**.

Protected operational directories, required code/control documents, and filesystem recovery entries are retained. Every deleted file has an off-host verification and a restoration receipt published before deletion. Logical file bytes and allocated filesystem bytes are separate; hard-linked copies do not each release disk blocks.

## Current blockers

None.
