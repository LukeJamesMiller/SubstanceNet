# Execution-12 verification

Verification was restricted to the concrete collection and reporting changes.

- Python source syntax compilation.
- One offline CMS QIES pagination/resume check using three records and two pages.
- One offline registration/closure fixture in `tests/test_collection_completion.py`. It uses actual `source_pipeline.integrate` and mocked Git. It checks that missing exclusion evidence is rejected, registered request evidence can support exclusion, independent local failures remain failed, and closure requires supported source decisions.
- Installer manifest checksums and embedded archive verification.

Source research used primary publisher metadata and small format checks: the CMS quarter UUID and count, HEAD responses for four CHAS ZIPs, 139 KB of byte ranges from the latest CHAS archive, and the SAIPE 2025 layout. These checks do not claim production acquisition.

No full test suite, production collection, original redownload for an audit, model API call, or throughput benchmark was run. The earlier execution-11 FCC checks were not repeated.
