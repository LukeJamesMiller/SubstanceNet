# CMS Medicare Part D prescriber originals

Download each CSV from `asset_url` in the [snapshot manifest](../../snapshots/first-2025-12/row_18/manifest.json). The public assets require no sign-in. Keep the filename and verify its byte count and SHA-256. The corresponding sidecar gives the CMS URL, retrieval time, applicable notices, and geography and suppression checks. For local verification place the unchanged file at its `staging_path` under `~/substancenet-release-staging/`.

The 2017 and 2018 files are published. The [staging receipts](first-2025-12/) describe the earlier downloads. Run `python3 collectors/publish_part_d_prescribers.py first-2025-12 2025-12` to register verified staged originals under Q-030. The authenticated uploader takes `SUBSTANCENET_RELEASE_TOKEN` from the environment under Q-038; no new token or manual upload is needed.
