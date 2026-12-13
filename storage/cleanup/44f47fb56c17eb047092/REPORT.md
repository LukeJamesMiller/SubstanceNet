# Droplet storage cleanup

Updated UTC: 2026-12-13T23:22:24.902118+00:00

State: **blocked**.

| Work | Files | Bytes |
|---|---:|---:|
| Inventoried | 179,237 | 241,634,688,640 |
| Verified off-host | 6,998 | 43,982,863,141 |
| Newly saved off-host | 0 | 0 |
| Local copies deleted | 0 | 0 |
| Remaining work | 179,237 | 241,634,688,640 |
| Held | 0 | 0 |

Allocated bytes unlinked (actual free-space change is in status.json): **0**.

Protected operational directories, required code/control documents, and filesystem recovery entries are retained. Every deleted file has an off-host verification and a restoration receipt published before deletion. Logical file bytes and allocated filesystem bytes are separate; hard-linked copies do not each release disk blocks.

## Current blockers

- {'path': '/home/substancenet/substancenet-release-staging', 'reason': 'Configured root is a symbolic link'}
