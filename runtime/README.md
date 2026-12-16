# Master controller source and provenance

This directory records the reviewed source for the existing master run. Paths below it mirror the owner's home directory. Fetching this tree leaves the installed launcher, saved session, controls, ledger and master data in place. **Do not copy this tree over the installation.** Reconcile later changes against the installed files before applying a patch.

## Scope correction after the 22:45 UTC shutdown

The active private product is source-native Parquet and the direct row-to-source-document map from conversion receipts. The controller contract and completion routine below have been corrected to eliminate independent provenance, field-trace, representative payload-read, archive/documentary classification and upstream-transformation validation work. Actual missing data or missing row/source associations still remain conversion work. Release packaging remains outside the current task. The existing five-attempt and 15/5 policies apply only to useful engineering work.

The repository copy is a reviewed candidate, not evidence of installation on the droplet. The run is stopped. The installed package in `~/SubstanceNet_Next_Review_04` is separate from the checkout. The existing repo update alone does not replace it. Use the narrow [scope correction helper](tools/apply_scope_correction.sh) to check/apply only the four deployed source differences while both controller locks are free. The helper leaves the process stopped, does not touch data, controls, sessions or the ledger, and preserves overlapping local work by refusing a conflicting patch. Apply only on explicit owner direction. The source and tests at the repository root are also corrected; the private LEHD mapping is unchanged.

## Baseline of 16 December 2026

The source snapshot was taken at 07:03:18 UTC, when the repository was at [ff900e34](https://github.com/LukeJamesMiller/SubstanceNet/tree/ff900e3445bd981a13067060b41cc77f40d58591). The baseline overlays the two recovery packages below. Each recorded preimage and replacement was checked against its manifest. [recovery.tsv](recovery.tsv) records their file hashes. Git history preserves this baseline separately from later changes.

| Recovery package | SHA-256 |
|---|---|
| SubstanceNet_Targeted_Recovery.zip | `a29770fcfc7f5445807539d22dafe0234448bed8c62649016ee362a2a143a605` |
| SubstanceNet_Accounting_Recovery.zip | `e3dad261686e184c23bc969712ea0f895350618fef6af3d4e6758b74f1353a86` |

The later installed source was reconciled at 16:47 UTC. See the comparison below. The [09:01 UTC checkpoint](https://github.com/LukeJamesMiller/SubstanceNet/blob/5128a621a57a8dca121d446ef523c9ad1242208e/master/first-2025-12/progress.json) recorded a stopped run with Astra at low effort and Sol engineering. The 99.03% figure measures source-file coverage. Master verification is outstanding.

| Path | Contents |
|---|---|
| [SubstanceNet_Next_Review_04](SubstanceNet_Next_Review_04/) | Controller, owner interface, engineering tools, operating contract and tests, including the accounting regression suite |
| [substancenet-runtime](substancenet-runtime/) | Runtime dependencies used by the controller and its offline checks |
| [SubstanceNet](SubstanceNet/) | Launcher, native code and local tests relative to [5128a621](https://github.com/LukeJamesMiller/SubstanceNet/tree/5128a621a57a8dca121d446ef523c9ad1242208e). Unchanged modules remain at the repository root. |
| [tools/SubstanceNet_Audit.py](tools/SubstanceNet_Audit.py) | Read-only diagnostic source. Keep any diagnostic output private. |

The site-specific LEHD mapping remains private (SHA-256 `f6ca7472ec6512320a3c261cebca2eb0ab7f09591ecec67adc2b26bdd1c95083`). Preserve the installed mapping for native imports. Diagnostic archives, private repair records, billing evidence, credentials, data and deployment state stay outside this source tree. The recovery packages' state migrations are excluded. Do not rerun them.

## Fetch and verify without switching the checkout

Run in Bash with `revision` set to the full reviewed commit ID. Keep the generated directory for comparison. Check the exact parent and desired diff before applying any change to an installed file.

```bash
(
  set -euo pipefail
  repo="$HOME/SubstanceNet"
  git -C "$repo" fetch --no-tags --no-recurse-submodules origin main
  git -C "$repo" merge-base --is-ancestor "${revision:?set revision}" FETCH_HEAD
  stage=$(mktemp -d)
  git -C "$repo" archive "$revision" runtime | tar -x -C "$stage"
  cd "$stage/runtime"
  sha256sum --quiet --check SHA256SUMS
  printf 'Verified %s in %s\n' "$revision" "$PWD"
)
```

## Offline regression tests

From the runtime directory in a checkout, use Python 3.12. The parent directory supplies the existing repository modules. The tests use temporary state and simulated provider responses.

```bash
agent="$PWD/SubstanceNet_Next_Review_04"
PYTHONPATH="$agent:$agent/tests:$PWD/substancenet-runtime:$PWD/.." \
  python3 -B -m unittest test_recovery test_accounting_recovery test_harness test_review04
```

## Answer bookkeeping

The running master reconciles [QUESTIONS.md](../QUESTIONS.md) during report publication. A newly observed answer requests an earlier publication through the existing question queue. A routine report also checks for missed updates. GitHub answers stay verbatim. Shell answers stay private. Answered means a decision is present. Acknowledged means the controller recorded the matching answer. Only an explicit application record marks the question resolved. A changed answer reopens a decision that the registry tied to a previous answer.

The [owner shell helper](tools/apply_answer_bookkeeping.sh) applies **only the two Python differences** from [8902fe6d](https://github.com/LukeJamesMiller/SubstanceNet/commit/8902fe6d4432cea4fa5902ed382ff4ddc32dcf36). It expects the direct child that introduced this helper. Use the full pinned child commit as `revision`. The existing owner stop must be in place and the controller locks free. The helper checks the patch against the installed files and runs the bookkeeping tests on temporary copies. An overlapping edit stops installation. Keep the local version for reconciliation.

```bash
repo="$HOME/SubstanceNet"
git -C "$repo" fetch --no-tags --no-recurse-submodules origin main &&
git -C "$repo" merge-base --is-ancestor "${revision:?set revision}" FETCH_HEAD &&
git -C "$repo" show "$revision:runtime/tools/apply_answer_bookkeeping.sh" |
  bash -s -- "$revision" check
```

The default mode is `check`. Change the last argument to `apply` for an owner-initiated installation. It repeats the checks, backs up both files privately, applies the tested diff and verifies the installed bytes. It leaves the controller stopped. No allowance or run state is changed. The ordinary report publisher will synchronize the public question file.

From the runtime directory of a checkout, the additional offline tests run with the existing reporting module and local temporary Git repositories.

```bash
agent="$PWD/SubstanceNet_Next_Review_04"
PYTHONPATH="$agent:$agent/tests:$PWD/substancenet-runtime:$PWD/..:$PWD/../checks" \
  python3 -B -m unittest test_answer_bookkeeping test_master_reporting
```


## Installed source comparison, 16 December 2026 at 16:47 UTC

The retained run was stopped at both observations. All 83 selected installed files matched the recovered source bytes by SHA-256. Of these, 35 matched the [831b59c0 runtime](https://github.com/LukeJamesMiller/SubstanceNet/tree/831b59c0aee04a4bd000cc4c1a3b58362dd1cbdc/runtime), 39 matched repository-root modules, one was the private LEHD mapping and eight differed. The installed supervisor retained the answer bookkeeping change together with later local engineering. This comparison establishes the observed files on disk. It cannot reconstruct the precise order of intermediate reloads.

Seven differing files are preserved verbatim here. They include the controller's scoped conversion and original-outcome logic, repair admission, special historical checks, problem records and exclusive file creation in the source-map writer. The eighth file, `next_agent/historical_fixes.py`, is published with only the private `REVIEWED` mapping omitted. The public copy cannot authorize those historical decisions. The installed file has SHA-256 `521b0bde2764edc12fb1fbc8b2b45c98a4c40bac14936355801df391757342bf`. **Preserve the private version on the host.** Keep both private mappings, logs, request history, diagnostic evidence and data outside GitHub.

The installed answer patch was verified by reversing and reapplying its exact diff in a disposable copy. The historical helper above is for the earlier baseline only. Do not reapply it to this installation.

## Owner check for the recovery candidate

The [reconciled parent](https://github.com/LukeJamesMiller/SubstanceNet/commit/4f4d9ff193a1d544efef26f915e908c2f48aa77d) preserves the reviewed host baseline. The candidate corrects controller behavior on top of that baseline. It leaves the saved route and allowance alone.

- Astra sees family counts, one example per family when space permits, and previously unrepresented census work. It still selects every conversion request. Repeating a family selector skips already bound and deferred problems. Explicit table IDs keep their original scope. A shared repair still needs individual outcomes and provenance.
- A named supervisor wait also returns when the conversion queue becomes idle or the owner changes directions. A returned wait includes the actual state of the named task. The repair agent's own wait is unchanged.
- The shell distinguishes submission, controller receipt and actual supervisor review. A negative or ambiguous reply leaves deferred work deferred. An affirmative retry answer to the current question or a fresh standalone instruction such as `continue Q-123` can reopen that problem. This changes no dollar limit.
- A successful inspection and a bare blocked report cannot support a failed attempt. The supervisor still decides whether a retained, executed failure is relevant. The five-failure limit and the 15/5 policy remain in effect.
- The send path rechecks owner controls after setup and reservation. Uncertain submissions retain their exposure. Final verification reads representative native rows, tests record and field lookup, and checks declared transformations. It does not certify every Parquet byte.

After fetching the reviewed child commit, set `revision` to its full SHA and run in Bash.

```bash
(
  set -euo pipefail
  cd "$HOME/SubstanceNet"
  git merge-base --is-ancestor "${revision:?set revision}" FETCH_HEAD
  git show "$revision:runtime/tools/apply_master_recovery.sh" |
    bash -s -- "$revision" check
)
```

[The helper](tools/apply_master_recovery.sh) requires the owner stop, both locks free and the audited bytes of all nine target modules. The default check uses temporary copies, installed private imports, simulated inference and a real temporary Parquet fixture. An error stops installation. Keep local changes if the source has diverged.

Mode `apply` repeats the check, saves a private backup and applies only the nine tested differences. Mode `rollback` reverses those exact differences only if all nine files still match the candidate. Both verify the resulting bytes. Neither mode starts production, alters the ledger, removes cached data, replaces private mappings or switches the checkout. Earlier helpers above are historical.
