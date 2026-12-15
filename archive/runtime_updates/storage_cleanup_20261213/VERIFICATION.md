# Storage cleanup verification

## Scope

The release extends the existing task runner with an explicit storage mode and a deterministic preservation gate. The finished census remains a separate result. The production cleanup starts only when the owner launches the command on the Droplet.

## Executed checks

| Suite | Result |
|---|---|
| Preservation/deletion gate | 18 tests passed |
| Existing closeout, accounting, storage mode and owner waiting | 18 tests passed |
| Source Python compilation | Passed |

The preservation suite covers publication-bound deletion, current remote content, unchanged local content, split order/completeness, archive membership, symlink and parent traversal, dirty Git rejection, skip-worktree recovery, interrupted unlink recovery, hard links, private archive exclusion, operational recovery sources, and final filesystem reconciliation.

The runner suite covers existing closeout behavior, budget accounting, saved instructions, durable restart, unchanged-failure handling, separate storage identity/status, restricted credential forwarding, actual Git audit publication, refusal to complete unpreserved data, periodic progress without model polling, and a resumable owner wait only when no independent work remains.

## Limits of verification

These were offline checks using temporary files and repositories, simulated storage metadata/content, and fake model responses. No files on the Droplet were uploaded or deleted during development. Current production file identity, remote access, available storage, and publication will be checked during execution.
