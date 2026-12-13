# SubstanceNet storage cleanup mode

The existing `substancenet_census_closeout.py` task runner now also executes `--task-mode storage-cleanup`. The default census-closeout mode remains compatible. The storage task uses the installed runtime, virtual environment, owner controls, credentials, cumulative spending ledger, shared lock, durable journal, and guarded Git publisher. It does not restart the census or collection queue.

The owner task is [STORAGE_CLEANUP.md](../../STORAGE_CLEANUP.md). The root launcher embeds all three helper modules; no separate helper installation or new environment is required.

```bash
~/substancenet-runtime/.venv/bin/python -u \
  ~/substancenet_census_closeout.py \
  --repo ~/SubstanceNet \
  --task-mode storage-cleanup \
  --instructions ~/SubstanceNet_Storage_Cleanup.md
```

Add `--status` to read this task's status. Relaunch the same task command to resume its journal. Optional dollar budgets remain command-line parameters. An explicit instruction file avoids reusing the old saved census brief.

## Execution and completion

Storage work has separate state, run IDs, receipts, and reports. It does not replace the finished census status. Normal file processing uses deterministic batch helpers; the agent directs work, resolves exceptions, and can write workers through its existing tools.

The preservation gate inventories actual project paths, verifies off-host content, exports restoration records, confirms their GitHub publication, then retires exact verified local files. The helper does not upload files itself. The agent uses the established Release upload helpers for eligible public data and verifies the result before deletion. Existing Drive copies and remote Git objects are also supported.

Split originals require all ordered parts. Archive members require verified member content. Private-looking files are not accepted into new public preservation archives. Unchanged tracked files use skip-worktree with a recorded restore command; dirty files are retained for integration. Git history and internal object storage are not deleted.

The final check reconciles the filesystem and rejects pending or held files. An owner-access question can stop the task in `waiting_for_owner` only after all independent work is finished and all remaining files are blocked. This exits with code 3 and never claims completion. An answer followed by the same launch command resumes the same task and ledger.

## Reporting

`STORAGE_CLEANUP_PROGRESS.md` and the storage block in `STATUS.md` show current operations and files/bytes inventoried, verified, newly saved, deleted, remaining, and blocked. Detailed restoration and disposition records are published under `storage/cleanup/<task-key>/`. Long shell operations publish small progress updates using the existing `github_seconds` setting, normally 300 seconds, without another model call.

Logical file bytes, allocated storage after accounting for hard links, and observed filesystem free-space changes are separate measures. Required operational files have recovery sources. Inaccessible paths and unique private data without an available private destination remain explicit blockers.

## Limits and buffers

No new overall file-count, data-read, model-call, or elapsed-time cutoff is added. Existing owner budgets and explicit limits remain in effect. An unchanged repeated failure stops additional model spending until its cause changes. The existing per-request timeout, model-context/output limits, output tails, and Git publication checks remain enabled.

The storage helper uses 1 MiB streaming buffers, 8 MiB audit shards, and a 120-second network socket timeout. These are bounded-memory/operation controls, not lifetime data limits. Existing provider upload limits and available disk/RAM determine batch sizes. Current remote metadata is reused within a verification batch. Known hard-link removals do not force a new full-data hash for every alias.

## Validation

36 focused offline checks passed: 18 preservation/deletion tests and 18 runner, accounting, mode, reporting, and owner-wait tests. Tests use temporary files/Git repositories, simulated remote responses, and fake model responses. They do not execute the user's production cleanup. The self-contained distribution is also compiled and checked for standalone helper loading.
