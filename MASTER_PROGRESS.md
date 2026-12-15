# SubstanceNet Parquet master progress

State: **running**. Stage **3/6: Convert native tables**.

Checkpoint: 2026-12-15 07:13:59 CST (0s ago)

**Current work:** Frozen Census row-29-csv parallel batch

| Measure | Status |
|---|---|
| Tracked batch jobs | 83,254 / 84,299 (98.8%) validated; 83,254 converted, 0 reused in batch journals |
| Batch remaining | 1,037 need attention: 221 failed, 816 held; 0 pending, 8 running, 0 awaiting validation |
| Whole collection | 120,794 frozen catalog entries; whole-master coverage has not been reconciled |
| Conversion workers | 8 active / 8 requested; ceiling 8, admitted 8. Agent/owner paused admission; active chunks are draining |
| Repair agents | 0 active / 3 requested; ceiling 3; 0 queued, 2 ready for coordinator, 12 blocked. Repair results await supervisor application/review |
| Outputs | 5,438,601,049 records; 56.13 GiB in batch outputs |
| Budget | Run $18.68 / $30.00; $11.32 available this run. Project $18.68 / $200.00; reserved $0.00 |

Batch totals cover the tracked conversion jobs. Separately staged reuse and schema-only references require their own catalog dispositions. The batch percentage is not the whole-master percentage.

**Next:** Verify original payloads and derivative Parquet, adopt the verified tables, reconcile remaining source families, and assemble and validate the linked release.

**Issue:** TimeoutError: The selected command timeout elapsed; existing outputs and journal are retained.

## Active assignments

- Conversion: row-29-table-19b2be0b88d585ff9168d982 — Resolve exact input and convert native table
- Conversion: row-29-table-33d4bfec3d018de24c17d4b4 — Resolve exact input and convert native table
- Conversion: row-29-table-3b73ae124b1d77a9a87d5490 — Resolve exact input and convert native table
- Conversion: row-29-table-0289dbd1a07f0300adf6f9a8 — Resolve exact input and convert native table
- Conversion: row-29-table-5dbf6f6a0a5736f6dd6e151d — Resolve exact input and convert native table
- Conversion: row-29-table-504b1cb0e7e251cdcffee786 — Resolve exact input and convert native table
- Conversion: row-29-table-44afc656092839ccb26faea6 — Resolve exact input and convert native table
- Conversion: row-29-table-471158c53b3e47497a5c7d5a — Resolve exact input and convert native table

## Reported blockers

Sample from the published issue list; not a full classification.

- row-29-csv: UnicodeDecodeError: 'utf-8' codec can't decode byte 0x96 in position 7743: invalid start byte
- row-29-csv: UnicodeDecodeError: 'utf-8' codec can't decode byte 0x96 in position 3136: invalid start byte
- row-29-csv: SourceReferenceError: Pinned Git object is unavailable: 6dd302787fbf6995ac15d32c2b5fc8e37192d8e3:snapshots/first-2025-12/row_29/native-originals/Hospital_and_other.DATA.Q4_2025.csv.sidecar.json; fetch the recorded commit or use its preservation receipt

GitHub publication: **published**. Package: Private batch; package not assembled.

Run: `20261214T230036Z-parquet-master-125380b1`. Input revision: `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`.

[Machine-readable progress](master/first-2025-12/progress.json).
