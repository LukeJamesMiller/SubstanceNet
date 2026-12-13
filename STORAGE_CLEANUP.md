# Preserve and clean up SubstanceNet data on the Droplet

## Current owner task

The census is complete. The owner now directs the agent to sort out the data on the Droplet: save data that is not durably preserved elsewhere, and delete redundant local copies after verifying their preservation. Execute this task. Do not stop at a proposal or restart the census.

This instruction authorizes the described local deletions. The earlier census disposition records marked `deletion_authorized: false` because that census only proposed cleanup. Those historical flags do not require another permission request for this task. Scientific source choices, source values, and existing substantive rulings remain unchanged.

## Required outcome

Account for the actual project data occupying the Droplet. Every local data object must have a recorded outcome: its verified off-Droplet location followed by removal of the redundant local copy; a small operational copy that remains necessary and has a verified recovery source; or a concrete unresolved preservation problem. An unresolved problem is not successful completion.

Publish a restoration map and an honest before/after storage report. Preserve the finished census, collection records, cumulative spending ledger, runtime controls, and credentials. Code and small metadata needed to operate the installed agent may remain locally. Bulk source data and completed processing copies are not operational exemptions merely because an old job once referenced them.

## 1. Establish the actual local inventory

Use the final census at `census/first-2025-12/MANIFEST.json`, its object/location/disposition catalogs, and the installed source manifests as starting evidence. Walk the current project storage once to find additional material. The 193.38 GB census total includes remote storage and is not the Droplet's disk usage.

Cover `/mnt/substancenet_data`, repository data under `~/SubstanceNet`, `~/substancenet-release-staging` when present, and project-owned staging locations identified by retained job receipts. In particular, include the previously unassigned production jobs, failed/retried job outputs, temporary download and extraction copies, old measurement files, and completed worker workspaces. Do not classify all private production files as disposable scratch.

Exclude operating-system directories, filesystem recovery directories such as `lost+found`, other users' files, Git internals, active task files, credentials, and live runtime/ledger state from deletion. Record the excluded scope. Do not follow symlinks outside the declared roots. Report inaccessible project paths explicitly. Record device/inode, size, timestamps, and allocated blocks. Count hard-linked storage once when estimating space recovery.

Use a disk-backed inventory and deterministic batch workers. Do not send file listings or payload data through the model. Reuse hashes only when the recorded file identity still matches. Hash an unchanged file once when a deletion proof needs its content identity; do not rerun source profiling, conversions, scientific validation, or publisher access investigations.

## 2. Match existing durable copies

Use the established GitHub repository, its Releases, and the owner's registered Drive objects. Prefer an already verified copy to uploading the same bytes again. A publisher's source URL, a matching filename, a byte count alone, or an old successful upload receipt is not sufficient evidence for deleting the last local copy.

For GitHub Releases, confirm the current asset ID, published release, uploaded state, size, and content digest. Batch and cache current release metadata within the operation. If the service cannot supply a trustworthy content digest, verify the remote bytes by streaming them. For split originals, verify all ordered parts and the restoration/reassembly record against the assembled local file. Never treat one part as preservation of the whole archive.

For repository-backed files, establish that the current content blob is present in a commit confirmed on remote `main`. Preserve local changes. Do not turn local data removal into Git deletion commits. Use the cleanup helper's explicit checkout mechanism for verified bulk tracked files and record how to restore them.

For Drive copies, retain the stable file identity and verify content using supported metadata or a streamed comparison. Use existing credentials where available. If one location cannot be verified, try another already-authorized preservation route for the same public data; keep unrelated cleanup moving.

## 3. Preserve local-only material

Use the existing Release publication machinery for public source data and non-sensitive project outputs. Inspect the actual installed helper signatures before calling them. Existing helpers include `adapters/source_pipeline.py` and `collectors.lehd_origin_destination.transfer.ReleaseService`; collection-resume receipts still require a fresh remote verification before local deletion.

Save original bytes, usable derived outputs, necessary schemas/dictionaries, provenance, and restoration metadata. Preserve unique failed-job evidence needed to explain an output or recover unpublished work. Small related files may be placed into lossless archives with an exact member-path, size, and digest manifest. Keep native source files distinguishable from generated work. Partition uploads according to the destination's actual limits and available working space; stream or batch rather than assembling another full collection copy.

Do not publish credentials, private configuration, sensitive logs, or incidental secrets in captured website content. Use an existing authorized private destination for material that must remain private. If no usable private destination exists, retain only the affected files, record their paths and bytes, and ask one specific question naming the missing destination or credential setup. Do not ask the owner to paste credential values, republish private originals as public sanitized substitutes, or block unrelated public-data preservation.

Do not delete a unique object merely because it could theoretically be regenerated. A saved derivative does not replace its original, and a sanitized file does not replace a private original.

## 4. Verify, register, then remove local copies

Use the supplied `substancenet_storage_cleanup` helper and its durable deletion gate. Read its public API before writing a batch worker. Use the configuration path supplied as `SUBSTANCENET_STORAGE_CLEANUP_CONFIG`.

Publish the verified preservation/restoration mapping before removing the corresponding files. The mapping must identify each original local path, content identity and size, durable destination, any archive member or ordered-part reconstruction, and verification evidence. Recheck the local file's identity immediately before removal. Delete exact verified files; do not substitute `rm -rf`, a filename pattern, a directory age, or a successful parent upload for per-file evidence.

Retain the helper's resumable journal so an interrupted batch reconciles the actual file and remote states instead of repeating uploads or deletions. Handle failures per object. The agent may write or repair a deterministic worker when needed, then continue the affected work. Repeating an unchanged failed command is not progress.

Keep the immutable census as the historical assessment. Publish current local-to-durable location changes separately so future work does not mistake a removed local path for the only surviving copy. Restore referenced files through their recorded destination when a later task needs them.

## 5. Report and finish

Use `STORAGE_CLEANUP_PROGRESS.md` and `storage/cleanup/<task>/` for this task. Preserve the census completion reports. The shell and GitHub must show the same facts:

| Report item | Required meaning |
|---|---|
| Current operation | Inventory, verify existing copy, upload, publish receipt, remove local copy, or final reconciliation; include current path or batch. |
| Whole-task progress | Files and bytes inventoried, classified, verified offsite, newly saved, deleted, remaining, and blocked. Unknown totals remain unknown until the inventory completes. |
| Space | Logical bytes removed, hard-link-aware allocated bytes, and observed filesystem free-space change. Do not equate them. |
| Issues | Exact affected paths or groups, the reason, the attempted correction, and any one required owner action. |
| Publication | Last confirmed GitHub checkpoint and any unpublished receipts. |
| Execution | Active workers, actual work in flight, spending, effective owner limits, and reasons for idle capacity. |

Finish only after the inventory has been reconciled, every deletion has a published verified restoration record, and no eligible local-only data or unexplained bulk copies remain. If a concrete preservation problem remains, report the task as blocked or incomplete with counts and paths; do not label it complete with a generic limitation.

Use the existing owner controls, budget ledger, credentials, and worker capacity. No new total model-call, elapsed-time, byte-scan, or file-count cutoff is imposed by this task. Per-operation buffering, bounded concurrency, destination upload limits, and disk/memory headroom are implementation controls; report any constraint that prevents completion.

The earlier four-source baseline and dataset construction are outside this storage task.

## Launch and status

These commands are for the owner launching the task. A running worker must not launch another supervisor.

Download the current runner and this task, then execute the task directly:

```bash
curl -fL \
  https://raw.githubusercontent.com/LukeJamesMiller/SubstanceNet/main/substancenet_census_closeout.py \
  -o ~/substancenet_census_closeout.py &&
curl -fL \
  https://raw.githubusercontent.com/LukeJamesMiller/SubstanceNet/main/STORAGE_CLEANUP.md \
  -o ~/SubstanceNet_Storage_Cleanup.md &&
~/substancenet-runtime/.venv/bin/python -u \
  ~/substancenet_census_closeout.py \
  --repo ~/SubstanceNet \
  --task-mode storage-cleanup \
  --instructions ~/SubstanceNet_Storage_Cleanup.md
```

This starts the agent. A separate `instruct` command is not needed. Existing saved credentials, budgets, and live controls are reused. Optional `--budget-usd` and `--project-budget-usd` arguments remain available; there is no new default total time or model-call cutoff.

Status from another shell:

```bash
~/substancenet-runtime/.venv/bin/python \
  ~/substancenet_census_closeout.py \
  --repo ~/SubstanceNet --task-mode storage-cleanup --status
```

The same launch command resumes this task from its journal. Do not add `--stop` to the launch command. Use the existing `substancenet_census_control.py` interface to adjust settings or supply further instructions while it runs.
