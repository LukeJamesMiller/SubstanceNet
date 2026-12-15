# SubstanceNet census agent v12

This release supervises the remaining census as independent, resumable jobs. It retains the completed source metadata and existing measurements. It does not reopen collection or rebuild the master dataset.

## Install

Use the self-contained `substancenet_census_update_v12.py` from the repository root or the supplied download. Upload it to `~/` on the Droplet and run the stop/install/resume sequence in `CENSUS.md`. The installer waits for the supervisor lock, checks its embedded hashes, and backs up replaced runtime files. It does not modify owner controls, source data, private credentials or the spending ledger.

## Operating behavior

- Preparation, source work, measurements, catalog exports and publication report technical failures to the agent during execution.
- Independent jobs continue during diagnosis. A checked correction retries affected unfinished work.
- Measurement groups and catalogs have separate durable receipts. Completed groups, successful samples and valid exports survive restart.
- Catalog serialization reads shared metadata once per record and retains hashes at write time. Final assembly validates receipts instead of re-exporting every catalog.
- The editable scheduling policy chooses ready-job order, concurrency within the owner's ceiling, initial memory requests and diagnosis intervals.
- Numeric owner changes apply directly. Prose and question answers trigger agent review without waiting for a failure. Status distinguishes requested, reviewed and in-effect instructions.
- Terminal and GitHub status use the same six-stage layout, current work, agent action, real measurement states, issues, questions, idle reasons and publication evidence.

## Controls

Edit `OVERRIDES.md` or answer `QUESTIONS.md`; the current process polls both. The direct shell interface is `substancenet_census_control.py` with `set`, `instruct`, `answer`, `credentials`, `clear`, and `status`. See `LIVE_CONTROLS.md` for exact precedence and settings.

The command-line launch price remains `--budget-usd`; the cumulative ceiling remains `--project-budget-usd`. No default lifetime model-call, repair-packet, repair-duration or total profile-byte cutoff is added. Samples, memory guards, disk reserve and individual tool-request bounds are enumerated in `CENSUS.md`.

## Verification

`VERIFICATION.md` records the isolated workflow tests and synthetic export benchmark. These checks do not claim execution against the Droplet's complete production collection. Production progress becomes visible after this installer is applied and the census resumes.
