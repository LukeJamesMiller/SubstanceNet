# CMS Provider of Services originals

The [source manifest](../../snapshots/first-2025-12/row_29/manifest.json) lists each published file under `external_originals`. Download `asset_url` without signing in. Keep the filename unchanged. Check its byte count and SHA-256 against the manifest. The original publisher URL, collection time, CMS notices and CSV profile are in the corresponding `.sidecar.json`. For local verification place the file under `~/substancenet-release-staging/` at the sidecar's `staging_path`.

The staging receipts describe the earlier download, not its current publication state. To publish staged files for the first snapshot, run `python3 collectors/publish_provider_of_services.py first-2025-12 2025-12`. The uploader uses `SUBSTANCENET_RELEASE_TOKEN` from the environment under Q-038. It verifies the public asset digest without fetching the CMS data again. No manual upload or token entry is due from Luke.
