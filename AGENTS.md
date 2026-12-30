# SubstanceNet project contract

## Current objective

Develop and test a production-quality, read-only interface to the private portable master. The reader lives in `reader/src/substancenet_reader/`. The acceptance workflow lives in `notebooks/`. Scientific county/time dataset construction is a separate task that requires explicit parameter choices from the project specification.

## Authority and constraints

- Follow the active owner request, [scientific dataset specification](protocols/dataset_specification.md), [standing rules](protocols/standing_rules.md), and [recorded source rulings](QUESTIONS.md). Earlier Q-001 through Q-053 rulings and source conditions continue to apply within their recorded scope.
- Treat the private master as immutable. Preserve native types, values, units, grains, order, identities, leading zeros, duplicates, qualifiers, suppression, missingness, uncertainty, dates, geography, edition and provenance. Do not infer a missing source association.
- Do not silently harmonize, allocate, impute, aggregate, choose scientific defaults, download original data, or write to a source snapshot or the private master. Explicitly separate native access from scientific construction.
- Keep private source materials, credentials, signed URLs, and personal or sensitive records out of public code, test fixtures and reports. Public data access and redistribution remain governed by existing source-specific permissions.
- Do not restart or resume the historical collection/conversion controller, spend against its old ledger, change its controls or reconstruct completed census and collection work as part of reader engineering. Any later operational reactivation requires explicit owner authorization and a separately scoped migration.
- Use synthetic offline regression fixtures and narrowly bounded actual-master checks. Whole-master verification or release publication is not implicit in reader work.
- Protect existing Git history, archive references, owner changes and published release bytes. No force pushes, history rewrites or deletion of retained source evidence. Version new releases rather than silently changing existing wheels.

## Repository organization

- `reader/`: canonical package, tests and documentation. Make future reader changes here.
- `notebooks/`: Colab workflows. Do not persist private cell outputs.
- `releases/`: immutable versioned reader distribution artifacts.
- `protocols/`: active scientific/source-use reference documents.
- `history/master-conversion/`: exact pre-reader collection/conversion tree. Historical scripts, controls, manifests, original evidence and checksums are retained together. Do not edit this frozen tree to implement reader changes.
- `runtime/`: frozen v0.1.0 compatibility paths only. Do not develop a second reader there.

Use the [historical archive index](history/README.md) to locate the previous operational contract and the exact pre-organization branch. The archived agent instructions govern past recovery evidence, not the current reader stage.

## Completion

Run relevant regression tests, package/install checks and bounded integration tests. Report actual observed results, missing access, skipped cases and remaining limitations. Keep the reader status separate from collection/conversion checkpoint counts.
