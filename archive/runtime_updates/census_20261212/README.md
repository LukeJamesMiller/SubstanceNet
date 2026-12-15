# SubstanceNet census runtime 5

This update installs the census beside the existing execution-13 runtime. It preserves collection data, owner controls, authentication, compatible evidence receipts, and the cumulative spending ledger. The shared lock prevents installation during a run. Replaced runtime files are backed up before replacement.

## Run

```bash
~/substancenet-runtime/.venv/bin/python -u \
  ~/substancenet-runtime/substancenet_execution_census.py \
  --repo ~/SubstanceNet \
  --production-root /mnt/substancenet_data \
  --minutes 0
```

The same command resumes. Read status with `--repo ~/SubstanceNet --status`; request an orderly stop with `--repo ~/SubstanceNet --stop`.

Current instructions, the complete limit table, and result links are in [CENSUS.md](https://github.com/LukeJamesMiller/SubstanceNet/blob/main/CENSUS.md). Requirements are in [the census specification](https://github.com/LukeJamesMiller/SubstanceNet/blob/main/protocols/census_specification.md).

## Completion correction

The former cumulative 4 GiB profile ceiling is removed. Old budget-limited, skipped, or technically incomplete profiles are not accepted as completed census evidence. Native schemas and members must be enumerated completely. Value statistics and representation measurements retain explicit sample scope. Required work that cannot proceed remains pending, failed, blocked, or paused.

The measurement plan covers structural strata and material contributors, with one documented refinement pass. It does not stop after eight convenience samples. Routine work remains deterministic; bounded repair assistance handles technical defects within the authorized census scope.

## Dependencies

The native reader module uses the Python standard library, with `xlrd` for legacy binary XLS workbooks. Existing PyArrow support is used for Parquet metadata and representation measurements. The documented alternate interpreter is `~/substancenet-parquet/bin/python` with PyArrow 20.0.0. The documented `--install-readers` option installs pinned `xlrd==2.0.2` only when missing and verifies the existing PyArrow interpreter. That setup step may use the configured Python package index. Package extraction is offline; neither virtual environment is replaced. If a source needs another reader, its unfinished technical task identifies that dependency instead of claiming source completion.

## Scope

The census ends with the report and owner review of master, storage, and cleanup decisions. This package does not authorize master construction, dataset classes, benchmarking, training, or deletion of existing data. Installation is not evidence that the production census completed.
