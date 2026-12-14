# Droplet storage cleanup

Updated UTC: 2026-12-14T02:12:19.839906+00:00

State: **blocked**.

| Work | Files | Bytes |
|---|---:|---:|
| Inventoried | 179,248 | 241,634,963,126 |
| Verified off-host | 71,643 | 77,901,590,076 |
| Newly saved off-host | 0 | 0 |
| Local copies deleted | 71,492 | 77,895,528,867 |
| Remaining work | 107,605 | 163,733,373,050 |
| Held | 0 | 0 |

Allocated bytes unlinked (actual free-space change is in status.json): **74887213056**.

Protected operational directories, required code/control documents, and filesystem recovery entries are retained. Every deleted file has an off-host verification and a restoration receipt published before deletion. Logical file bytes and allocated filesystem bytes are separate; hard-linked copies do not each release disk blocks.

## Current blockers

- {'path': '/home/substancenet/substancenet-release-staging', 'reason': 'Configured root is a symbolic link'}
