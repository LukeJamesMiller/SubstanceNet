# Collection runtime

- Run standard-library collectors with `/usr/bin/python3` (3.12.3). There is no system `python` alias. Run shell jobs in the foreground or wait for their children.
- `/usr/bin/python3 collectors/profile_health_insurance.py first-2025-12` reads the saved Census Small Area Health Insurance Estimates archives. It needs no third-party library or network access.
- For the Social Vulnerability Index PDF dictionary reader, use `/tmp/svi-dict/bin/python` on this droplet. If the temporary environment is absent, recreate it with `collectors/requirements-svi-dictionary.txt`. The system interpreter lacks the PDF reader.
- Use the same source-to-derived reconstruction checks for newly parsed tables. Reuse unchanged validation results. Do not compare versions, equivalent formats or sort orders routinely.
- `/tmp/row02/pdfenv/bin/python` supplies pypdf 5.9.0 for the DEA and CMS readers. Recreate it with `collectors/requirements-nflis-pdf.txt` if needed.

- repository-organization-001: complete (2026-12-04). See [repository guide](README.md) and [moved paths](docs/history/paths.json).
- Row 9 CDC WONDER: `~/wonder-browser/bin/python` runs `collectors/wonder_browser.py`. Pinned dependencies are in `collectors/requirements-wonder.txt`. Chromium headless shell 141.0.7390.37 required the Playwright Linux runtime libraries. Use the public agreement entry, not a fresh direct request to the controller. Legacy browser artifacts remain in `~/.substancenet-wonder/`. New [private production commands](collection_records/wonder/private-production.md) use one initialized control ledger at `/mnt/substancenet_data/wonder-control`. Do not reinitialize it or run a legacy launcher. Use the review command and `collectors/import_wonder_candidates.py` before registration.
- Release staging: `~/substancenet-release-staging` resolves to `/mnt/substancenet_data/substancenet-release-staging`. Check capacity there. Compare resolved paths for containment. Do not copy migrated payloads back to the root filesystem.
