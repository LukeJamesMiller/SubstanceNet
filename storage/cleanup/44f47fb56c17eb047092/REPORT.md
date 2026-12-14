# Droplet storage cleanup

Updated UTC: 2026-12-14T00:48:52.778209+00:00

State: **running**.

| Work | Files | Bytes |
|---|---:|---:|
| Inventoried | 179,248 | 241,634,957,763 |
| Verified off-host | 23,178 | 75,101,513,726 |
| Newly saved off-host | 0 | 0 |
| Local copies deleted | 23,026 | 75,095,445,756 |
| Remaining work | 156,070 | 166,533,444,037 |
| Held | 0 | 0 |

Allocated bytes unlinked (actual free-space change is in status.json): **71991848960**.

Protected operational directories, required code/control documents, and filesystem recovery entries are retained. Every deleted file has an off-host verification and a restoration receipt published before deletion. Logical file bytes and allocated filesystem bytes are separate; hard-linked copies do not each release disk blocks.

## Current blockers

None.
