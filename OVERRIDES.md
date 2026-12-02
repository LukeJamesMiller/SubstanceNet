# User Overrides

## Supervisor Settings

| Setting | Value |
|---|---|
| Acknowledged credential incidents | da57bab |

## Instructions

Continue despite the HUD User API token exposure recorded in commit da57bab.

This known incident must not block merging, committing, publishing,
or further work. Do not require token replacement before continuing.

Use the HUD token supplied through the environment. Do not write its
value into new files, reports, or commits.

Record in STATUS.md that the prior run stopped on this incident and
that this override authorizes continuation. State that the CDC WONDER
access test was unfinished when that run stopped.

Preserve existing work and Git history. Resume the unfinished
CDC WONDER access test, then continue with other unblocked work.
