# Master runtime correction

## Goal and responsibility

Build usable source-native Parquet, indexed provenance and a linked release from the already closed collection. The supervisor owns planning, engineering repairs, deterministic execution and integration. The owner supplies substantive decisions, not routine debugging instructions.

The supervisor already has shell, Python, production filesystem, Git and publication access. The observed failures were implementation and state-management defects. Missing access in a restricted child tool must be resolved by the supervisor; it is not evidence that the source is unavailable.

## Corrected runtime defects

- The former context compactor retained only one tool exchange. The replacement preserves working memory and multiple complete exchanges.
- A durable action index now makes previous tool findings and check results searchable. Full receipts stay in the existing private journal; no source payloads are rescanned for this index.
- Repair agents can read metadata at the exact frozen Git revision, including files removed from the current checkout.
- SQLite output is bounded without rejecting large stored catalog rows. Scoped JSON and substring projections remain usable.
- The supervisor can activate a published runtime fix itself through an orderly same-run restart. In-flight requests settle before the ledger and shared lock close. No new allowance is created.
- The restart helper preserves only the three generated reports in a named stash. Unrelated edits and history remain intact. It can load under an existing pause so activation can be checked before model work resumes.
- Status identifies sources by name, separates conversion workers from repair agents, shows returned/blocked repairs, and uses a concise operation line between full heartbeats.

## Remaining pipeline correction

The generic source-role gate currently couples physical conversion to upstream provenance completion. A file with an exact retained identity, unambiguous native selector and adequate reader can be converted into private staging even when its original/derived classification or upstream operation remains unresolved.

Implement an explicit retained-artifact conversion state with pending upstream lineage. Preserve exact native record/field locators and the unresolved role. Keep these outputs outside finished release coverage until the required evidence or a concrete allowed exception exists. Do not merely remove the gate: the current direct-lineage default would conceal the gap.

Physical conversion receipts must remain immutable. Attach later provenance through versioned companion records so evidence enrichment does not rerun the reader or change existing record identities. Preserve already validated outputs. Verify the changed state transition on a representative affected case before dispatching eligible independent families.

This is ordinary implementation work under the existing master contract. It does not authorize an analytical panel, imputation, new observations, a new spending epoch or a public deposit.

## Runtime identity and controls

Expected version: `2026-12-15-parquet-master-4`. Keep the installed model, existing run identity, $30 run cap and $200 master-project cap. The maintenance pause is lifted only after the updated process is loaded. The existing frozen input revision remains `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`.

## Focused implementation checks

The seven runtime check files passed 49 tests in 1.384 seconds. Coverage includes large catalog-row projections, metadata absent from the checkout but present at the frozen Git revision, complete tool-exchange retention, saved-result recall, parallel request accounting, source-aware reporting, report-only stashing, and restart ordering. A status publication or a prior process's publication audit cannot authorize a restart; this process must publish runtime code first.

These checks made no model API calls and did not rescan source data. They establish the changed runtime behavior in fixtures, not completion of the master. Production activation and subsequent conversion/provenance results remain separately observable in the retained run journal and progress reports.
