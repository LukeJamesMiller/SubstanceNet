# CMS Medicare Part D prescriber originals

Download each CSV from `asset_url` in the [snapshot manifest](../../snapshots/first-2025-12/row_18/manifest.json). The public assets require no sign-in. Keep the filename and verify its byte count and SHA-256. The corresponding sidecar gives the CMS URL, retrieval time, applicable notices, and geography and suppression checks. For local verification place the unchanged file at its `staging_path` under `~/substancenet-release-staging/`.

Seven public originals cover 2017, 2018 and 2020–2024 (4,939,928,835 bytes). The 2019 request returned HTTP 429; no 2019 file is registered. The [original staging receipts](first-2025-12/) describe the CMS downloads, not current storage. All seven annual address tables reconstructed the original CSV bytes. No geography was reassigned.

The [signed-out Release check](../../snapshots/first-2025-12/row_18/public-release-verification.json) records GitHub's reported asset IDs, sizes, digests and public URLs. With a processing copy present, the snapshot validator checks its bytes. After reclamation, it checks the indexed verification receipt instead. That offline check is not a fresh remote request. Retrieve the original again only if it is needed for parsing or integrity investigation.
