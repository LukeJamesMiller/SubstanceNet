# Recover root-disk space before FCC preparation

This procedure addresses the reported December 10, 2026 failure on `substancenet-agent`:

```text
Git add failed: .../.git/index.lock write error. Out of diskspace
```

The root filesystem had 2.6 MB available. The separate data volume had 40 GB available. Four retained December 4 research worktrees occupied about 60 GB. Git also identified `objects/pack/tmp_pack_zmmuHr` as a 1.98 GiB garbage file. The user's process check showed no active Git process.

## 1. Download the maintenance script

Run as `substancenet`, with the agent stopped:

```bash
curl --fail --location --retry 3 \
  https://raw.githubusercontent.com/LukeJamesMiller/SubstanceNet/execution-update-20261210/runtime_updates/execution_20261210/maintenance/cleanup_old_research_worktrees.py \
  --output ~/cleanup_old_research_worktrees.py
```

## 2. Recover space

```bash
python3 -B ~/cleanup_old_research_worktrees.py \
  --repo ~/SubstanceNet \
  --production-root /mnt/substancenet_data
```

The helper targets only the four reported December 4 worktrees and the named temporary pack. It preserves unique working files, including ignored files, and staged/unstaged change records before removing a worktree. Local recovery references preserve the corresponding base commits. It uses the existing run lock and checks for active Git processes.

The script prints its recovery location and the resulting free space. Continue only after it finishes successfully. It does not replace the runtime, reset spending, publish anything, or remove the current checkout or its collected snapshots.

## 3. Finish the existing FCC preparation

```bash
~/substancenet-runtime/.venv/bin/python -B \
  ~/substancenet-runtime/adapters/fcc_paged_pipeline.py prepare \
  --repo ~/SubstanceNet \
  --runtime ~/substancenet-runtime \
  --production-root /mnt/substancenet_data
```

The earlier failed preparation saved both its recovery record and the updated override file before `git add` failed. This rerun can finish that scoped commit. Successful recovery may print `changed: false` and an empty `removed` list because it has already completed the previously prepared change.

If Git reports an existing `index.lock` or staged changes, retain that diagnostic. The maintenance helper does not delete the Git index or discard staged work.

## 4. Resume the agent

Use the same environment as the prior run:

```bash
cd ~/substancenet-runtime

.venv/bin/python -u substancenet_run.py \
  --repo ~/SubstanceNet \
  --production-root /mnt/substancenet_data \
  --minutes 360 \
  --workers 3 \
  --budget-usd 10 \
  --project-budget-usd 650 \
  --resume-incomplete
```

Keep any subsequently authorized budget changes if they differ from these existing settings. The FCC ZIP is already installed; it does not need to be installed again.

## Scope

The four worktrees are under `~/.substancenet-runtime/e9ec1268e482f85d/research_worktrees/20261204T135333Z-0ab42e79/`:

- `row_19_a76374f8f7ee`
- `row_25_c8c849aaa6d5`
- `row_34_08a83762ceb4`
- `row_35_c3589372b803`

Other old worktrees remain in place. The helper does not run `git gc` or rewrite history. [Git's garbage-file definition](https://git-scm.com/docs/git-count-objects) and [worktree removal behavior](https://git-scm.com/docs/git-worktree) describe the relevant Git operations.

## Validation

Nine focused tests passed against real temporary Git repositories. They cover restoration of distinct staged and working binary edits, untracked and ignored files, symlinks, retention of detached commits, unchanged main checkout/index and unrelated worktree, exact garbage removal, a held run lock, active Git processes, unexpected commits, hidden index flags, insufficient backup space, and repeat execution. The detailed output is in [TEST_RESULTS.txt](TEST_RESULTS.txt).

The tests use small fixtures. The helper has not been run on the Droplet from this chat. Its production execution and actual recovered capacity are reported when the user runs step 2.
