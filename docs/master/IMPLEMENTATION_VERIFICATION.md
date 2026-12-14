# Master implementation verification

Date: December 14, 2026.

## Scope and result

The dedicated master launcher, frozen-catalog/restoration module, initial CSV/TSV/Parquet conversion core and read-only provenance interface are implemented. **21 focused checks passed.** One real frozen-source table was converted and traced using PyArrow 20.0.0.

This verifies the initial implementation. Production conversion, remaining reader families, collection-wide coverage reconciliation and release packaging have not run on the droplet in this session. No public data deposit or paid model request was made by these checks.

## Checks performed

| Area | Checks | Result |
|---|---:|---|
| Frozen catalogs and restoration | 6 | Passed |
| Native Parquet conversion and access | 6 | Passed on PyArrow 20.0.0 |
| Master phase, accounting and completion gate | 9 | Passed using the repository-published BudgetLedger |

Catalog cases cover exact active membership, excluded stale shards, complete ordered fragment reconstruction, malformed fragment rejection, exact Git restoration despite edited worktree content, final disposition selection, no fallback to different older content, and reuse of an archive index across members.

Data cases cover lexical values and leading zeros, duplicate names by field position, empty strings versus null/literal markers, quoted multiline records, projected/filtered identity, direct and aggregate traces, malformed records and input hash mismatches, restart/configuration fingerprints, missing-package reporting, explicit lineage gaps, native Parquet types and nulls, digest reuse and hardlink adoption.

Runner cases use temporary ledgers. They confirm a real master lock/phase, $30 per-run persistence, $200 cumulative spending across new runs, unchanged historical ledger bytes, retained pending reservations, current stage controls overriding historical cleanup settings, refusal to raise fetched caps locally, and rejection of incomplete/non-Parquet release placeholders or escaping references.

All three modules compile. Their CLI help is available without starting a model request. `git diff --check` passed.

## Real frozen-source conversion

Input: `snapshots/first-2025-12/row_01/national_county2020.txt` at revision `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`.

- Existing asset: `row-01-asset-48c27b621293c0a094c46d8d`.
- Existing table: `row-01-table-06a190431f4878d40e76ef4d`.
- Existing schema: `row-01-schema-365383d7f9b994ab92bd2d3e`.
- Seven existing field identities were recovered from the active field catalog.
- The exact downloaded Git blob identity matched `bc721174f3c07282d690e3cd4a9ddfc073c2c161`.
- Input SHA-256: `9f6e5f6eb6ac2f5e9a36d5fd01dec77991bddc75118f748a069441a4782970d6`.
- Converted result: **3,235 native records, seven fields, 45,944 Parquet bytes**.
- Projected reads retained `STATEFP="01"` and `COUNTYFP="001"`.
- A record/field trace resolves to its logical source record, one-based native field position, exact artifact and pinned Git location.

[Machine-readable result and trace](direct_source_slice.json) · [Evidence-derived descriptor](direct_source_descriptor.json).

The example intentionally leaves package ID/member mapping unresolved because release packages have not been assembled. The source slice is implementation evidence and is not counted as a production master build. Unknown semantic metadata remains unknown. No county aggregation, missingness policy or scientific parameter was selected.

The focused case can be repeated with the existing PyArrow environment after materializing the pinned Git input:

```bash
~/substancenet-parquet/bin/python \
  ~/SubstanceNet/checks/run_master_source_slice.py \
  --repo ~/SubstanceNet \
  --workspace /mnt/substancenet_data/master-source-slice
```

This command is diagnostic, not a required repeated launch step.

## Operational boundaries

The runtime module reuses the installed request, authentication, publication and accounting interfaces. The actual droplet process and live Drive/Release transfers were not launched here. Existing authentication is required at execution time. The runner's `--check` reports availability separately from verified network access.

The current data module is a reader core and a workspace companion. Its private materialization cache is removed during public export. External reference adoption requires portable package mapping before release. Other format/layout readers are explicit stage work and cannot be turned into completed coverage by marking them unsupported.

The new `parquet-master-v1` accounting database is created on the first real launch. It starts at zero under the owner's $200 project / $30 run limits. Old spending databases remain unchanged. Normal relaunch resumes the existing allowance; an explicit `--new-run` starts another run within the same cumulative project cap.

## Technical references

- [Apache Arrow 20 Parquet API](https://arrow.apache.org/docs/20.0/python/parquet.html)
- [Google Drive files.get](https://developers.google.com/workspace/drive/api/reference/rest/v3/files/get)
- [GitHub release asset download API](https://docs.github.com/en/rest/releases/assets)
- [Original spending/runtime bundle](https://github.com/LukeJamesMiller/SubstanceNet/blob/6dd302787fbf6995ac15d32c2b5fc8e37192d8e3/SubstanceNet_Reporting_Update_Fix.zip)
