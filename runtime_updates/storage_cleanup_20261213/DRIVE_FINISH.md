# Deterministic Drive cleanup continuation

Implementation package dated December 14, 2026. This document describes the authorized continuation; it does not report a completed droplet run.

## Held-file correction: version 2026-12-14-drive-finish-2

The last confirmed bulk audit left 115 files / 464,922,513 bytes held because their tracked worktree bytes differed from Git HEAD. The v1 guard could reject those files even when their exact contents had already been uploaded. This version accepts their content-specific private Drive backups while preserving the Git index and history. Each remaining file's current backup coverage must still be checked during resume. Its restoration record recovers the backed-up worktree bytes, rather than substituting a different Git version.

The runner first matches completed upload descriptors against the remaining current file identities. Valid matches require only current Drive size/checksum metadata and receipt publication before deletion. It skips the full preservation-candidate rebuild when completed uploads cover the remaining work. A missing or invalid prior upload returns its current source files to the ordinary parallel backup queue. A new backup hashes content while copying it; no backup-payload download or historical-version comparison is required.

The staging-root symlink is resolved without traversing it. An alias is considered covered only when its target directory was reached by the actual declared-root inventory. Protected/excluded targets are described explicitly, and an ordinary unvisited target remains unresolved. Reports now aggregate all held reasons with file and byte totals.

If the Sol supervisor is still active, stop it and wait for the shared lock before this continuation:

```bash
~/substancenet-runtime/.venv/bin/python \
  ~/substancenet_census_closeout.py \
  --repo ~/SubstanceNet --task-mode storage-cleanup --stop &&
flock -w 60 ~/.substancenet-runtime/e9ec1268e482f85d/supervisor.lock true &&
curl -fsSL https://raw.githubusercontent.com/LukeJamesMiller/SubstanceNet/main/substancenet_storage_finish.py \
  -o ~/substancenet_storage_finish.py &&
~/substancenet-runtime/.venv/bin/python -u ~/substancenet_storage_finish.py \
  --repo ~/SubstanceNet --task-id 44f47fb56c17eb047092 \
  --pack-workers 4 --transfer-workers 8
```

The shared lock still prevents concurrent supervisors. Resume retains the existing task, completed transfers, receipts, and spending records. These routine operations use no model calls; useful agent diagnosis remains available for a concrete unexpected failure. The objective is efficient completion, not an artificial prohibition on useful model work.

Focused checks used real Git publication and a fake Drive provider. They covered modified direct files and archive members, receipt confirmation before unlink, retained changed/staged/protected files, symlink coverage, successful completed-upload replay without new hash/pack/upload workers, and missing-backup fallback. These are implementation checks; live completion must still be confirmed by the droplet's final audit.

## Existing task and destination

Continue cleanup task `44f47fb56c17eb047092`. The runner opens its existing inventory, preservation receipts, completed deletions, and task state. It retains previous spending records and uses **zero new model calls**. Collection and census processing are not restarted.

| Setting | Value |
|---|---|
| Droplet account | `substancenet` |
| Repository | `/home/substancenet/SubstanceNet` |
| Runtime | `/home/substancenet/substancenet-runtime` |
| Rclone remote | `substancenet_drive` |
| Drive root folder | `1bvZm4DISzN42ZxqBFVIiuROpzLsU6NMi` |
| Task state | `/home/substancenet/.substancenet-runtime/e9ec1268e482f85d/storage-cleanup/44f47fb56c17eb047092` |
| Existing ledger | Task state plus `/storage/storage.sqlite` |
| Private work | `/mnt/substancenet_data/storage-cleanup/44f47fb56c17eb047092/drive-finish` |

The owner completed rclone authentication on the droplet. The recorded folder stat result identifies a directory; it does not prove write access or privacy. The runner reads the selected remote's private rclone configuration, checks destination metadata, and establishes an effectively private destination before uploading private originals. Credential values are not command arguments or published audit fields.

## Authorized resume command

After the updated standalone runner is installed in the repository, run as `substancenet`:

```bash
/home/substancenet/substancenet-runtime/.venv/bin/python \
  /home/substancenet/SubstanceNet/substancenet_storage_finish.py \
  --repo /home/substancenet/SubstanceNet \
  --runtime /home/substancenet/substancenet-runtime \
  --task-id 44f47fb56c17eb047092 \
  --drive-remote substancenet_drive \
  --drive-folder-id 1bvZm4DISzN42ZxqBFVIiuROpzLsU6NMi
```

The standalone file embeds the Drive adapter, cleanup helper, and preservation-candidate module. It uses the existing runtime's controls, Git publication, and authentication modules. The shared supervisor lock prevents overlapping SubstanceNet supervisors. The same command resumes retained jobs and receipts after interruption; it does not create a new task or reset spending.

### Status

```bash
/home/substancenet/substancenet-runtime/.venv/bin/python \
  /home/substancenet/SubstanceNet/substancenet_storage_finish.py \
  --repo /home/substancenet/SubstanceNet \
  --runtime /home/substancenet/substancenet-runtime \
  --task-id 44f47fb56c17eb047092 --status
```

### Stop

```bash
/home/substancenet/substancenet-runtime/.venv/bin/python \
  /home/substancenet/SubstanceNet/substancenet_storage_finish.py \
  --repo /home/substancenet/SubstanceNet \
  --runtime /home/substancenet/substancenet-runtime \
  --task-id 44f47fb56c17eb047092 --stop
```

Stop records the existing task's stop request. Completed worker results, uploaded objects, and published receipts remain available for resume. Existing owner pause/stop controls are also respected.

## Parallelism and resource monitoring

Packing and hashing share a default worker ceiling equal to effective CPU capacity. Uploading has a separate ceiling of twice that capacity. CPU affinity and cgroup CPU quota constrain the detected capacity. `--pack-workers` and `--transfer-workers` set explicit ceilings; they do not bypass memory admission.

Worker admission uses current available RAM, cgroup memory limits and usage, each worker process tree's resident memory (RSS), and reserved room for worker growth. The runner retains system headroom and pauses new admissions when capacity is insufficient. Disk staging capacity also limits archive work. Resource monitoring continues while the supervisor publishes; terminal progress includes active workers, available RAM, worker RSS, remaining bytes, and the reason for throttling.

Default archive targets are 1 GiB and 4,096 members. Files of at least 128 MiB use the direct-file path. These thresholds bound work units; they are not total cleanup limits.

## Preservation, publication, and deletion

Existing valid hashes and durable destinations are reused when their evidence remains applicable. Archive members receive SHA-256 and MD5 digests during their source read. Archive digests are computed while the tar file is written. The completed archive is not extracted or reread solely to reconstruct the same member proofs.

Drive preservation uses exact file metadata, size, and a matching available checksum. Private destinations require effective permission evidence. Verification does not download backup payloads. Local identity checks reject changed sources. In-flight worker sources are protected from retirement of hard-link siblings.

The existing published restoration and disposition shards remain the audit base. New immutable restoration shards and disposition changes are published incrementally with a small current report. The ledger confirms the exact new shard bytes in the published Git commit before authorizing local deletion. Existing durable pre-unlink intents and batched retirement remain in effect.

Progress is written to `STORAGE_CLEANUP_PROGRESS.md`, the storage section of `STATUS.md`, and `storage/cleanup/44f47fb56c17eb047092/`. `AUDIT.json` identifies the retained audit base and ordered deltas. Final completion requires resolved file dispositions and confirmed audit publication; unresolved originals remain held with recorded reasons.

## Live Git authentication repair

If uploads are active but publication reports `could not read Username for 'https://github.com': terminal prompts disabled`, keep the cleanup running. The authentication helper must receive a repository path in Git's credential prompt. A setting scoped to one exact push URL can miss an equivalent fetch/push spelling, including a different case or `.git` suffix.

Apply this repository-local setting in a second SSH terminal:

```bash
git -C ~/SubstanceNet config --local credential.https://github.com.useHttpPath true
```

The existing helper still releases a credential only for the expected canonical repository. The running publisher reads Git configuration for each attempt, so this repair does not require a worker restart. The corrected helper source is [substancenet_census_auth.py](substancenet_census_auth.py) in this cleanup update. It uses temporary GitHub host settings for prompt paths and credential-helper bypass; repository identity validation remains in the askpass response guard. The sealed v12 package and its manifest are unchanged. Publishing this source does not replace an already imported function in the running process; use the live repository setting for the current run.

Credential availability is a separate requirement. The running controller records only available credential names and control errors in the private state's `census/controls-requested.json`. If no supported GitHub credential is available, the installed live-control command accepts the existing token through a hidden prompt:

```bash
~/substancenet-runtime/.venv/bin/python \
  ~/substancenet-runtime/substancenet_census_control.py \
  --repo ~/SubstanceNet credentials SUBSTANCENET_RELEASE_TOKEN
```

Use the existing GitHub credential. Do not supply a Google OAuth token or include any token in a command argument, chat message, or report. Saved credential changes are loaded by the controller's next control poll. Pending receipt publication retries after a short delay; originals remain intact until publication is confirmed.
