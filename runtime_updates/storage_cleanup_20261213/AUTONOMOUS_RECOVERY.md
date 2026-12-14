# Historical Sol exception-recovery launch

This launch was superseded on December 14, 2026 by the corrected existing-task continuation in [DRIVE_FINISH.md](DRIVE_FINISH.md). Use the repaired `substancenet_storage_finish.py` worker for the current held-file backup checks and deletions.

The earlier model supervisor was observed making frequent calls and context compactions without a new published cleanup result. The owner permits useful paid diagnosis but directs ordinary backup verification, missing uploads, and deletion to proceed efficiently. No new model-budget increase is part of the corrected continuation.

## Earlier runbook (historical)

December 14, 2026. This is a runbook, **not a claim that the droplet was remotely started**.

The existing cleanup task is `44f47fb56c17eb047092`. The parallel deterministic phase deleted 178,980 files, retained 159 required operational files, and left 115 files (464,922,513 bytes) held because tracked worktree contents differ from Git HEAD. The held groups are 32 census catalog files, 82 old repair workspace files, and one handoff document. The release-staging root symlink also requires inventory reconciliation. The established private Drive remote is `substancenet_drive`.

## Historical launch — do not repeat for this continuation

Use the **unchanged original** `~/SubstanceNet_Storage_Cleanup.md` instruction file. It is part of the existing task ID; editing it or downloading a revised instruction file would fork the ledger.

```bash
curl -fsSL https://raw.githubusercontent.com/LukeJamesMiller/SubstanceNet/main/substancenet_census_closeout.py -o ~/substancenet_census_closeout.py &&
~/substancenet-runtime/.venv/bin/python -u ~/substancenet_census_closeout.py \
  --repo ~/SubstanceNet \
  --task-mode storage-cleanup \
  --instructions ~/SubstanceNet_Storage_Cleanup.md \
  --expected-task-id 44f47fb56c17eb047092 \
  --additional-model-budget-usd 10
```

The `--additional-model-budget-usd 10` flag is a **one-time increase** to the task model allowance, not the overall project cap. The existing model spending ledger is retained. For a later resume, omit this flag unless the owner authorizes a further increase; repeating it adds another $10.

To check status:

```bash
~/substancenet-runtime/.venv/bin/python ~/substancenet_census_closeout.py \
  --repo ~/SubstanceNet --task-mode storage-cleanup --status
```

## Autonomous supervisor scope

Sol must inspect the actual held SQLite rows and dirty tracked Git paths, preserve any unique local edited contents in durable storage, implement focused repairs to the preservation gate, publish exact restoration receipts, and complete the existing task. It should inspect the staging symlink target and whether it is already represented in the inventory. Git reset, overwritten edits, unverified deletion, and new collection/census runs are prohibited.

The optimized helper embedded in `substancenet_storage_finish.py` is available within the existing supervisor, and its Drive settings, inventory, jobs, receipts, audit shards, and spending records are reused. A second top-level deterministic worker must not run while Sol holds the shared supervisor lock; coordinate any lock handoff safely. Keep deterministic hashing, copying, and publishing out of the model loop. The agent may change engineering methods without owner approval, but should escalate new scientific policies, access decisions, or project spending caps.

Finish only with zero unresolved in-scope files, an explained staging root, and a published verified recovery audit.
