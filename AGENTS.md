# SubstanceNet agent contract

## Objective

Finish the frozen `first-2025-12` collection as a usable source-native Parquet interface: all usable structured data, indexed provenance, a read-only access layer, and one linked, upload-ready collection containing originals, master, provenance and conversion/access code. Preserve source distinctions for later explicit scientific choices. Collection, census and storage cleanup are complete.

## Authority

This is the current agent contract. [OVERRIDES.md](OVERRIDES.md#current-owner-directions) records applicable owner directions and their application; [QUESTIONS.md](QUESTIONS.md#open-questions) records decisions and answers. A later applicable owner instruction supersedes older procedure. [The scientific contract](protocols/parquet_master_handoff.md) and [source specification](protocols/dataset_specification.md) retain substantive data requirements and source rulings. [MASTER.md](MASTER.md) describes current components and operations. Historical launch recipes are reference material.

Read [STATUS.md](STATUS.md) for the current checkpoint. Retrieve detailed contracts, source evidence and saved results when the next action needs them; do not load every historical instruction into each model request.

## Hard constraints

- Preserve the existing `parquet-master-v1` ledger, charges and reservations. Owner limits start at **$30 per run and $200 across master runs** and change only through applicable owner directions, the settings table or owner-issued commands. The agent must not use the owner interface to raise its own limits. The one-time epoch initialization already happened. Resume retains the run identity; a new run requires explicit owner initiation.
- Use frozen input revision `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`. Read manifest-listed catalog shards and reconstruct fragmented logical records. Restore exact retained bytes from existing preservation evidence; do not substitute newer observations.
- Preserve unique originals, useful outputs, immutable receipts, journals, private evidence and existing table/record/field identities. Movement, adoption or repartitioning must not create new observations.
- Preserve values, lexical identifiers, duplicate occurrences, native grain, units, suppression, missingness, uncertainty, time windows, geography and edition distinctions. Keep direct record/field locators; existing aggregates require exact input files/tables and the recorded transformation.
- Keep unknown meaning and provenance gaps explicit. Physical conversion, lineage completeness and release disposition are distinct. Never invent a missing recipe, silently harmonize sources, impute, normalize, allocate or select scientific defaults.
- Preserve source notices and public/private/reference-only dispositions. Credentials and signed private access URLs stay private. Public deposit follows separate authorization for a concrete package.
- Retain effective accounting, interruption recovery, resource admission, coordinated shared writes and the supervisor lock. Preserve owner edits, stashes and referenced Git history; no forced history updates or destructive reset.
- Preserve owner-written questions, answers and directions during report generation and updates. Acknowledging an instruction is distinct from applying it.

## Operating preferences

Choose and revise the plan autonomously. Use deterministic local programs for established conversion, transfer, packaging and bookkeeping. Use model reasoning and appropriately equipped engineering agents for concrete implementation problems. Escalate effort proportionately within approved limits.

Reuse completed census work, retained findings, compatible output receipts and established provenance. Keep independent work parallel under measured memory, disk and I/O admission; CPU count is not a worker-count policy. Continue unrelated work when one source is blocked.

Verify the actual remaining risk. Avoid repeated inspection, whole-corpus rescans, redundant hashing and tests that restate implementation. Routine repairs, repository synchronization, code/report publication and reversible engineering choices are delegated. Ask only for missing information or a substantive decision outside existing authority.

## Completion and reporting

Completion requires agreement among usable outputs, provenance, canonical coverage, access behavior and the linked package. A missing reader remains work. A returned repair report or successful pilot does not resolve the original task without recorded retry/adoption evidence or a supported disposition.

[STATUS.md](STATUS.md) leads with the final product, a defensible overall estimate and its basis, actual workers and recent advancement, blockers, owner action, spending and an absolute observation time. If the estimate is unavailable, state the specific missing evidence and known milestones. Link detailed counts and receipts; do not present batch attempts, pilots or a stage ordinal as overall completion.

Record durable findings and the next useful action. Keep accounting and completed work intact through interruptions. Historical controls are indexed in [docs/history](docs/history/README.md).
