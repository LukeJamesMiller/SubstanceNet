# Row 9 private production handoff

## Observed state and offline checks

- Reviewed repository commit `03d51968c05df2851056a03ab290b6665648af7a`. The plan has 371 jobs. All 294 registered originals matched their recorded sizes and SHA-256 hashes. There are 77 pending jobs. The 295th legacy private TSV is the 2019 District of Columbia pilot; it is not a national export and is not imported. There is no legacy unregistered original or current receipt for a pending job.
- Pending: 18 D176 heroin monthly jobs (January 2023 through December 2025), 40 D176 jobs for the remaining five monthly drug-specific outcomes (2018–2025), and 19 D77 jobs for 2017. D77 does not have a committed exact agreement. Do not use the D176 agreement in its place. Capture and verify the D77 public entry agreement without accepting it, record actual access evidence, and then validate the D77 form separately under the existing authorization. D77 form selectors and exports remain untested.
- The last legacy deadline found in `collection_records/wonder/next-browser-start.txt` is `2026-12-09T23:40:40.558365+00:00`. Initialization reads the actual file, not this recorded example. There was no Chromium or Playwright process visible during the worker's initial inspection. Recheck before cutover.
- `checks/offline_wonder.py` validated scope, original hashes, lock contention, persistent cooldown and minimum interval, a real saved TSV using a simulated download, receipt review, cross-workspace duplicate prevention, and recovery after interruption. Missing control state, tampered originals, and missing D77 terms were rejected. Chromium `141.0.7390.37` launched with an offline page and read its DOM. No live CDC request, collection, production control initialization, repository change, or publication ran in this worker job.
- The replacement `collectors/wonder_batch.py` performs live work only with an exact committed code and plan revision. `collectors/wonder_browser.py plan` still prints the baseline plan without collecting. The approved split plan has precedence; do not generate a replacement plan. Future evidence-based splits must preserve coverage and avoid splitting completed or staged successes. `collectors/wonder_split_months.py` retains its imports for coordinator-only plan maintenance.

## Cutover

1. Poll supervisor production receipts. Inspect live WONDER processes and previous outputs. Do not proceed while a legacy browser, command, or unreviewed private batch is active. Compare the latest plan, available external handoffs, registered manifest and legacy staging. Do not launch a previous version after cutover.
2. Review and integrate `collectors/wonder_browser.py`, `collectors/wonder_batch.py`, and the optional `collectors/register_wonder.py` change. The registration change only adds `--original-dir` so the coordinator can use volume staging instead of the legacy home directory. Commit the code; replace `REV` below with the full commit hash. Use `-B` to prevent checkout bytecode writes. Keep the existing `~/wonder-browser/bin/python`, Playwright version, and Chromium build.
3. Confirm `/mnt/substancenet_data` is mounted and the production root is `/mnt/substancenet_data/production-jobs` or its descendant. Confirm the configured reserve. Initialize **once** as the coordinator, after stopping the legacy launchers:

   ```bash
   SUBSTANCENET_REPO="$HOME/SubstanceNet" "$HOME/wonder-browser/bin/python" -B \
     "$HOME/SubstanceNet/collectors/wonder_batch.py" initialize --revision REV
   ```

   This is local and makes no CDC request. It reconciles all legacy registered original hashes, refuses pending job collisions, and copies the current legacy deadline into `/mnt/substancenet_data/wonder-control/state.json`. The persistent `lock` file in that directory must not be removed, replaced, or held by a legacy process. Keep the legacy cooldown file unchanged as migration evidence. Never reinitialize following an interrupted command. The control directory and staging data are private and must not be published.

## Start a private production command

Submit via `start_production_jobs`, not coordinator `run_shell`. Set an explicit committed revision, and reserve the row and host regardless of frequency or series. Example for the next observed open window:

```json
{
  "jobs": [{
    "row": 9,
    "kind": "command",
    "workspace_mode": "private",
    "task": "Collect one pending D176 monthly heroin county export in private storage",
    "command": "exec \"$HOME/wonder-browser/bin/python\" -B \"$SUBSTANCENET_REPO/collectors/wonder_batch.py\" batch --revision REV --database D176 --outcome heroin --frequency monthly --limit 1 --start-window 120 --job-id D176-2023-heroin-monthly-01",
    "resources": ["row:09", "host:wonder.cdc.gov", "parser:wonder-private"],
    "reserve_bytes": 500000000
  }]
}
```

Omit `--job-id` to take the next missing jobs for the selector in plan order. Keep limits small enough that the final request can finish within the supervisor's command and run deadlines. `--start-window` limits when another request may start; it is not a process deadline. The command holds the durable lock for the batch and records the 65-second minimum immediately before browser entry. A WONDER HTTP 429 persists at least 30 minutes of cooldown, honoring a longer valid `Retry-After`, and stops the batch. Other outcomes can continue under the same singleton after the applicable hold and review; do not parallelize WONDER. Keep independent non-WONDER production slots occupied.

Each command writes `private-plan.json` and `attempts/<attempt-id>/receipt.json`, the native TSV, and private browser diagnostics under its supervisor workspace. It does not write to the checkout or legacy home staging. Keep the attempt directory until the candidate is integrated and tracked bytes and receipt are verified. Browser HTML, dialog/page text, error text, profiles, and temporary downloads must not be copied into Git. A command exit code alone is not collection completion.

## Review, integrate and publish

1. Poll `production_status` for the job ID. Once the row's command ends, submit a **private** command with the same resource keys and `... wonder_batch.py review --revision REV`. This operation makes no CDC request. It reconciles the durable ledger and writes that job workspace's `import-candidates.json`, including already finished attempts from earlier workspaces. Use the current committed plan revision. It checks original SHA-256/size, query scope and controls, recorded agreement hash, parser metrics, suppression/zero/ID checks, and credential patterns/environment values visible to the reviewing process. Inspect unresolved attempts separately. Verify that output paths, engine receipt revision and counts match the selected scope. Copy only listed validated originals and receipts. Check the destination before replacing anything; require byte-identical content if already present.
2. Coordinator stages TSV originals under a private staging directory on `/mnt/substancenet_data`, outside Git. Copy each `receipt.json` unchanged to its listed `collection_records/wonder/<job-id>.json` path, update only the corresponding approved job's state to `validated-private-original` and its `receipt` field to that path, and commit the receipt and plan. The receipt's `collector_commit` is the execution revision, not the review or import commit.
3. Run `~/wonder-browser/bin/python -B collectors/register_wonder.py first-2025-12 2025-12 --original-dir /mnt/substancenet_data/PATH` after the receipt commit exists. Put all then-unregistered originals for completed plan jobs in that coordinator staging directory. Registration uses the established checks and writes original, sidecar, manifest and changed snapshot index. Confirm new sizes/hashes, coverage and suppression, scan changed files, then publish validated progress through the normal coordinator workflow. Use an updated committed revision for the next private job. Do not mark row 9 Complete until all required exports and derived outputs are finished. Do not claim a new publisher verification when only local checks ran.

## Fail-closed recovery

An interrupted claim blocks future browser starts across supervisor runs and workspaces. Use supervisor recovery/status, then inspect the private attempt and actual command termination. Do not remove browser artifacts or clear a lock to bypass state. When the browser and descendants are confirmed gone:

- If a complete, validated receipt and native original survived, use `wonder_batch.py recover --revision REV --attempt EXACT_BASENAME --reason 'observed recovery evidence'`. It verifies the artifact and reconstructs the completed ledger entry without CDC access. Run `review` before import. A native or partial file without sufficient provenance blocks automatic retry; inspect and reconcile it without inventing metadata.
- With no saved export or partial download, use `wonder_batch.py acknowledge --revision REV --attempt EXACT_BASENAME --reason 'specific observed failure and changed route/input or elapsed publisher hold'` only after technical review justifies replay or moving on. These coordinator operations take the same durable lock, preserve the failed evidence, and retain cooldown. An interruption with no receipt imposes a conservative 30-minute hold from acknowledgment. Do not repeat unchanged denials. Do not shorten a hold. If the control file is unexpectedly missing, stop and recover verified state from evidence; do not initialize a blank replacement.

For an offline code and legacy-state check before integration:

```bash
~/wonder-browser/bin/python -B checks/offline_wonder.py /home/substancenet/SubstanceNet 03d51968c05df2851056a03ab290b6665648af7a
```
