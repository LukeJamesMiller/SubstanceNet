# Census v9 verification

Runtime: **2026-12-census-9**.

These checks use isolated local repositories and fixtures. No production Droplet access, external repository writes, or paid model requests were used. Scripted API responses exercise the actual worker and accounting paths; they do not establish that a live model will repair every production format correctly.

## Full census lifecycle — passed

The actual census entry point completed all six stages for three fixture sources, including two data-bearing sources. It performed real native parsing and PyArrow representation measurements, committed and pushed to a local bare Git remote, and confirmed the resulting commit.

A second launch reused all three profile receipts and completed. A changed source invalidated its receipt. An intentionally malformed source then failed explicitly while both independent source assessments remained complete. That failure fixture used explicit `--no-development --exit-when-blocked`; normal live mode does not automatically exit on such a dependency.

Terminal, private checkpoint, and public whole-source counts agreed. Collection closeout bytes were unchanged. Completed launches reclaimed only superseded runtime catalogs; current evidence remained reusable.

Evidence: `census_agent_lifecycle_result.json`, `census_agent_lifecycle_check.log`.

## Repair lifecycle — passed

The suite exercises real worker state, spending-ledger operations, local Git, and child processes with scripted model outcomes.

- Completed 47 request/accounting iterations without a default lifetime call cutoff.
- Removed an explicit 40-call ceiling on the same worker and continued; live instructions were applied during an active repair.
- Increased an authorized dollar allowance without resetting the ledger.
- Held the model lane on its first authentication failure; a private credential update recreated the client and resumed retained work.
- Retained the full reservation for interrupted model requests. Unproven pending requests remained blocked.
- Resumed a RAM-held tool step without another model request.
- Installed an ordinary Python dependency privately, recorded its actual version, and reused the bundle.
- Recovered from repeated invalid/incomplete responses and repeated tool results without an implicit count-based stop.
- Preserved exact-target checked corrections across restart; local-only activation made no Git changes and rejected altered code/check bytes.
- Imported a private reader dependency in a disposable process while keeping it out of the supervisor's imports.

Evidence: `census_agent_repair_verification.json` and `census_agent_repair_check.log`.

## Live controls and scheduling — passed

Real local remote edits and actual control/scheduling loops verified:

- Pause stays live, and a worker-ceiling increase admits more work in the same process.
- Independent sources finish during a repair-budget hold.
- An explicit budget assignment in a remote question answer wakes the existing run; only the affected source retries.
- Requested owner revisions are acknowledged after application.
- Temporary zero capacity recovers without a stop request.
- Retry timers wake repairs while independent long-running work remains active.
- A live read-allowance change requeues a source that is already pending, or one that finishes under the old allowance after the edit. Both cases retry the affected source exactly once and leave the independent source's attempt unchanged.
- Historical answers do not override newer directions. Malformed/conflicting controls retain valid settings. Explicit local settings stay pinned until cleared.
- Credential values remain private; only names and availability are reported.

Evidence: `census_agent_controls_result.json` and `census_agent_liveness_result.json`.

## Concurrent question publication — passed

A real Git conflict between a new agent question and a remote owner answer was resolved by the actual publisher. The confirmed commit preserved the owner answer, new question, historical ruling, and outside-block owner note. `OVERRIDES.md` bytes remained unchanged, and the answer entered live instructions.

Evidence: `census_agent_question_publication_result.json`.

## Inventory, retained code, and cleanup — passed

Actual inventory/profile fixtures verified documentary licenses, registered originals within staging directories, unregistered working material, source metadata pairing, real missing-object failures, changed/new local inputs, and three processes sharing one production scan.

A separate disposable-process fixture selected the exact frozen v8 inventory/readers. It proved that current inventory policy still applied to an unchanged old receipt while the checked v8 profiling operation and its hashes remained selected. The native table completed; the license notice was documentary.

Cleanup tests retained current/legacy references, caller-protected catalogs, originals, artifact checkpoints, nested repair material, and symlink targets. Unknown/malformed references held cleanup. Failure to save the private audit prevented deletion. Repeated cleanup did not broaden scope.

Evidence: `census_agent_inventory_audit_verification.json`, `census_agent_binding_audit_verification.json`, and `census_agent_cleanup_audit_verification.json`.

## Installer validation

The installer checker uses the frozen actual v8 installer as its starting point. It checks upgrade and reinstall behavior, embedded bytes and hashes, the shared supervisor lock, version rollback protection, preserved controls/answers/private credentials/spending/checkpoints, and deterministic rebuilding with versioned installers present. The release's machine-readable outcome is `installer_verification.json`.

## Practical limits

These checks establish the specified lifecycle and failure-recovery behavior on local fixtures. They do not certify all 55 production sources, remove the need for correct native readers, or prove that current production credentials and services are available. The deployed agent must continue reporting its actual progress and unresolved evidence. The explicit controls, per-operation bounds, measurement sample sizes, and remaining runtime-update boundary are documented in `CENSUS.md` and `RUNTIME_TRAP_AUDIT.md`.
