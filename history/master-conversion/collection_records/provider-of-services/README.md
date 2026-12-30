# CMS Provider of Services originals

The [source manifest](../../snapshots/first-2025-12/row_29/manifest.json) lists each published file under `external_originals`. Download `asset_url` without signing in. Keep the filename unchanged. Check its byte count and SHA-256 against the manifest. The original publisher URL, collection time, CMS notices and CSV profile are in the corresponding `.sidecar.json`. For local verification place the file under `~/substancenet-release-staging/` at the sidecar's `staging_path`.

The staging receipts describe the earlier download, not its current publication state. To publish staged files for the first snapshot, run `python3 collectors/publish_provider_of_services.py first-2025-12 2025-12`. The uploader uses `SUBSTANCENET_RELEASE_TOKEN` from the environment under Q-038. It verifies the public asset digest without fetching the CMS data again. No manual upload or token entry is due from Luke.

### Remaining iQIES quarters

`python3 -B collectors/cms_iqies_batch.py first-2025-12 2025-12 --plan` verifies the saved CMS catalog, notices and dated resource metadata without contacting CMS. The December 10 plan identified seven missing iQIES extracts totaling 223,624,584 advertised bytes: Q4 2023, all four 2024 quarters, and Q1 and Q3 2025. The quarter comes from the catalog interval, not the month in a filename. The staged Q2 2025 original and published Q4 2025 original are not requested. Hospital and non-hospital QIES files and CLIA laboratories remain separate.

Run without `--plan` in a private production command with the job directory as the working directory. Reserve row 29, `host:data.cms.gov` and 1 GB on the processing volume. Run the script from `$SUBSTANCENET_REPO/collectors/`. It uses the approved direct CSV route, ten-second CMS pacing and no GitHub credential. Review all surviving private receipts before launching. Stop on an error or a throttle. Respect a returned cooldown across CMS work, not just this batch. Keep failed and interrupted transfers for review. Do not retry the separate throttled Q3 2025 QIES address through this command.

A finished quarter has a transfer receipt, an original CSV and sidecar, a staged asset receipt, reconstructed CSV partitions and `checked.json` under `cms-iqies/<quarter>/` in the job workspace. Review them before integrating. Publish the original under Q-032, verify the public asset, and commit derived tables and provenance before removing processing copies. An offline plan is not a transfer or a successful parser run.
