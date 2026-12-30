# SubstanceNet — retained Parquet master handoff

> This is the historical conversion contract. Native-data preservation and provenance requirements remain applicable to reader work. Earlier execution and completion directions are retained for reference and do not authorize restarting the controller.

## Current deliverable

Convert the usable already collected structured data from the frozen `first-2025-12` collection to source-native Parquet. Provide one private entry point and a sibling indexed map from output rows to the source document actually read and native row position.

Reuse existing conversion receipts, census identities, accepted outputs and retained repair work. Collection, census and archival cleanup are complete. Preserve them. Release packaging and deposit are outside the active task.

[AGENTS.md](../history/master-conversion/AGENTS.md) and the [current owner directions](../history/master-conversion/OVERRIDES.md#current-owner-directions) govern execution. The [historical December 14–16 handoff](https://github.com/LukeJamesMiller/SubstanceNet/blob/55129affa145cdc91203a585c44829791248553c/protocols/parquet_master_handoff.md) remains in history for context. Its additional verification, provenance registries, release plans and implementation sequences are superseded for this run.

## 6. Parquet representation contract

Preserve native tables, record order/identity, data grain, types, values, lexical identifiers, duplicates, units, suppression and missingness. Use the existing source schema and reader metadata. Keep source-specific terms and existing rulings in [QUESTIONS.md](../history/master-conversion/QUESTIONS.md). Retain source conditions and metadata already available. Do not impose scientific defaults or harmonize, impute, merge, or otherwise reconstruct the data. Record concrete conversion exceptions, without inventing additional requirements for optional metadata.

## 7. Provenance companion and stable identities

**Output row → source document actually read + native row position.**

Record the association directly during conversion. Use the source ID or retained artifact/member identifier and native row ordinal recorded in the conversion receipt. A compact source ID per table or namespace with native ordinal mapping suffices for one-to-one conversion. Preserve existing record identities. If output rows were selected or reordered during conversion, retain the actual input row positions. Preserve already available field metadata and other source details.

A correctly mapped output does not require separate investigation or validation of its source, field traces, archive link or container classification, publisher, source role, historical transformation, or upstream lineage. Do not reopen accepted data for these purposes. If a source association is actually missing, populate it from the reader/receipt. Record genuine absence as a limitation if the existing evidence is insufficient. Never invent an association.

## 13. Validation and completion criteria

The active private product is complete when all usable inputs have their Parquet output and the row-to-source map is assembled. Use conversion receipts and existing census coverage to report actual completed, partial, pending and blocked inputs. Repair actual missing conversions or missing source associations; leave already accepted output alone. Report concrete exceptions and limitations honestly. A separate provenance or validation stage is not required. Do not run packaging, release or publication workflows without a later owner direction.
