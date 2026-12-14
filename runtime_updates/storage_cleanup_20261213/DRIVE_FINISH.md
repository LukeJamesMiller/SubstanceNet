# Deterministic Drive cleanup continuation

Implementation package dated December 14, 2026. This document describes the authorized continuation; it does not report a completed droplet run.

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
