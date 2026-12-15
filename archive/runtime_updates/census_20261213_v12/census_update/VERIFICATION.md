# v12 release verification

Date: 2026-12-13. Runtime: `2026-12-census-12`.

## Regression and integration results

The combined suite passed **119 tests in 14.488 seconds** with the optional PyArrow dependency available. The suite includes a complete six-stage run through actual child processes, followed by a second launch that reuses retained source evidence and measurements. The fixture uses a local Git repository, closed source inventory, retained metadata, remote-object declarations and a real CSV-to-Parquet measurement. It uses no model spending.

Focused checks cover:

- Repair review while independent real workers continue, and correction of the failed job before the independent job finishes.
- The parent race where a checked correction arrives before the failed invocation returns.
- Shared-cause deduplication, exact invocation/revision attribution and rejection of superseded outcomes.
- Successful group/sample reuse, v11 measurement import, corrupt-output invalidation and selective catalog rebuilding.
- Atomic measurement admission, explicit owner limits, preserved charges, and transient lease waits that retry without model calls or spurious issues.
- A larger learned grant after worker memory pressure, live finite-guard growth, independent repair-shell memory admission, and host pressure enforcement.
- Owner numeric control changes, separate prose review/application states and reopened review after an actual owner revision.
- Checked scheduling policy fallback that preserves owner limits and does not discard ready work.
- Technical publication failure routing, actual credential dependencies, and publisher replacement that preserves controls and authentication state.
- All six stages in terminal/GitHub reports, simultaneous work, current agent action and actual measurement outcomes.

The checked publication class is exercised with controlled publisher fixtures. These checks do not exercise the Droplet's GitHub credentials or make a live OpenAI request. Shared execution modules were loaded from the retained compatible local runtime fixture; the exact installed Droplet environment was not available here.

## Catalog export benchmark

One synthetic immutable SQLite fixture contains 120,000 tables, 245,000 fields and 5,000 schemas with shared field references. Actual catalog workers produced the following output:

| Catalog | Time | Total output bytes |
|---|---:|---:|
| Tables | 6.706 s | 42,328,920 |
| Fields | 23.218 s | 212,040,720 |
| Schemas | 16.269 s | 210,428,500 |
| Sequential total | 46.193 s | 464,798,140 |

Peak resident memory was 51,568 KiB. Reopening all three completed jobs took 0.002982 seconds with input iteration prohibited. Fixture construction was measured separately at 36.805 seconds.

A controlled profile of 2,000 field exports took 2.443 seconds under v11 and 0.497 seconds under v12. The v11 path performed 804,000 JSON-fragment calls, 362,000 spool writes and 58,000 JSON decodes. The v12 serializer removes those repeated small operations.

These are synthetic export measurements, not a production completion-time estimate. The benchmark does not read the full production payloads or assert that every production reader succeeds.

## Installer verification

The release verifier extracts the embedded package and checks every file against its manifest. It verifies that installation refuses an active supervisor lock, backs up prior runtime bytes, preserves owner instructions/questions/private credentials/checkpoints/spending files, and produces an unchanged result on repeat installation. Machine-readable installer results are recorded beside this document in `RELEASE_VERIFICATION.json` in the release folder.

## Scope retained

The census describes the closed collection, sizes, native types and temporal coverage, plus the previously authorized relationships/contributions/storage and preservation analysis. Existing valid metadata and measurements remain reusable. It does not reopen acquisition, build the final master, delete source data, or reset spending history.
