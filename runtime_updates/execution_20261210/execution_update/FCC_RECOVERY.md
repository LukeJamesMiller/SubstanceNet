# FCC timeout recovery

Version: `2026-12-execution-11`.

## Recovery behavior

The collector uses a 600-second socket timeout for FCC API requests. Saved attempts left as `started` by a previous process become interrupted entries; their original attempt records remain available.

When the saved attempt window is exhausted by socket timeouts, the collector opens one additional window of at most four attempts for that unfinished request. It records the window boundary in the existing request receipt. A five-minute cooldown is measured from the last recorded attempt, so an interval that has already elapsed does not restart on installation or launch. Any longer existing publisher cooldown still applies.

Completed pages and partial partition checkpoints are reused. The immutable partition plan, batch membership and full attempt history remain intact. Restarting does not create unlimited recovery windows.

If the additional window also exhausts its timeout attempts, the task reports `FCCPageTimeoutError`. The repair policy treats that result as an actionable failure and groups matching failures for bounded model repair, subject to the existing spending limit, call allowance and API availability. Access denials and other publisher holds retain their existing handling.

## Apply

Download the current single-file installer:

```bash
curl --fail --location --retry 3 \
  https://raw.githubusercontent.com/LukeJamesMiller/SubstanceNet/execution-update-20261210/runtime_updates/execution_20261210/substancenet_middle_ground.py \
  --output ~/substancenet_middle_ground.py
```

Stop the current run and wait for its terminal to return to the shell prompt before installing. Follow the commands in `README.md`; the installer must report `2026-12-execution-11`.

Resume with the same six-hour, automatic-worker, 16-worker-ceiling and spending limits, adding `--retry-failed` and retaining `--resume-incomplete`. Leave model development and repairs enabled. No manual receipt deletion, page reset or separate FCC preparation command is required.

## Failure reporting

`substancenet_run.py --repo ~/SubstanceNet --status` lists failures first and includes the exception, exit code and log file. Independent batches can continue while another batch fails or enters repair.

## Verification

All 23 Python source files compiled. One focused offline recovery check passed. No live publisher request, model call or full test suite ran. This patch has not been installed or executed on the Droplet by this chat.
