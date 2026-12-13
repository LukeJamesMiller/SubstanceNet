# Census v10 verification

Release: `2026-12-census-10`. Verified on 2026-12-13 in an isolated local workspace.

## Scope

Focused regression tests exercise metadata reuse, source receipt migration, supervision, reports, representation estimates and the actual launch/resume path. No paid model requests, live collection changes or Droplet operations are part of this verification.

The integration fixture uses the real shared SubstanceNet execution modules recovered from the owner's earlier runtime packages, plus the v10 modules. Those shared fixtures are execution-10-compatible; the exact installed Droplet execution-13 environment is not reproduced here. The installer checks its existing shared-module requirements and leaves those modules in place.

## Actual retained source metadata

These checks used metadata fetched from the repository. Payload inspection was replaced with a failure assertion, so any attempted payload read would fail the check.

| Fixture | Result | Observed local time |
|---|---|---|
| CMS 2022 manifest, partition receipt and verification | 84 fields; all 13 declared objects accounted for, including 11 parts and the original; zero payload probes | About 0.006 seconds |
| FHWA 2024 dictionary and archived-object sidecar | 41 fields and a recorded 500-feature count; zero payload probes | About 0.004 seconds |
| ACS 2017 reading receipt and sequence dictionary with three original archives | 267 tables, 134 schemas and 25,129 field definitions; zero payload probes | About 1.174 seconds |

These timings measure the stated fixtures. They are not a promised production runtime or a claim that all source questions have already been answered.

## Regression coverage

Final combined result: **30 tests passed in 4.458 seconds**, including the actual supervisor/subprocess launch and resume. No tests were skipped in that run.

- Repeated partitions share a schema; record counts from retained receipts remain recorded evidence.
- Missing remote structure remains unresolved rather than inferred from a filename.
- FHWA dictionaries bind to their matching editions; documentary response files do not become tables.
- Transport/storage type declarations remain distinct from logical type evidence; targeted inferences retain their provenance.
- SQLite uses schema metadata without a full row-count query.
- Complete v9 receipts adapt without changing their immutable catalog; incomplete or failed evidence remains unfinished.
- Old activated code cannot restore the previous census contract.
- Retry reconciliation, unresolved-source reporting, obsolete question cleanup and expensive-work diagnosis remain active.
- Provisional overview generation requires no fresh payload reads or representation measurements.
- Representation groups share compatible layouts; successful measurements are reused. Actual PyArrow encoding is exercised.
- Compressed TAR members do not launch an unbounded archive access path; CMS ordered-array JSONL is handled according to its declaration.
- Original-baseline identities can be read from an explicit retained owner answer. An unspecified baseline is not guessed.
- The real supervisor completes all six stages on an isolated four-source fixture, makes zero model calls, writes the report and summary, and reuses identical completed profile receipts on a second launch.

The full two-launch integration check initially completed in about 3.9 seconds. A separate synthetic report/catalog stress check processed 20,003 table/artifact records in about 12.24 seconds with roughly 100 MiB peak resident memory and zero payload probes. Neither substitutes for a production benchmark.

## Reproduction

Use the existing shared execution runtime on `PYTHONPATH`, with PyArrow available for the encoding regression:

```bash
PYTHONPATH=/path/to/v10/source:/path/to/substancenet-runtime \
python -m unittest discover -s /path/to/v10/source/tests \
  -p 'test_*_v10.py' -v
```

`test_runtime_integration_v10.py` explicitly skips when the shared runtime is absent. The encoding test requires PyArrow; the local verification used version 26.0.1. Tests and source are published beside the release, while the installer embeds only runtime modules and user instructions.

## Packaging

The single-file installer contains a manifest and SHA-256 hashes for the embedded runtime. It supports offline extraction for inspection, shared-supervisor-lock admission, backup, rollback after an ordinary write failure, idempotent installation and downgrade rejection. The release preparation checks extraction and an isolated installation before publication.

GitHub publication adds the release files without replacing live status, questions, overrides or source data. The new runtime publishes its current guide when launched. Installation does not change the running Droplet until the documented stop/install/resume command is executed.
