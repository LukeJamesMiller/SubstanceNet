# Census v11 verification

Version: `2026-12-census-11`. Verification date: 2026-12-13.

## Production failures reproduced

- A lone source could receive one eighth of usable memory because eight slots were configured.
- Reader revisions reset the memory history key.
- A superseded worker cancellation could close the checked retry before the corrected invocation ran.
- Repeated candidate-location traversal and foreign-catalog copying could dominate work without contributing new census evidence.
- Disk-backed metadata summaries rendered proxy objects instead of their contents.

## Focused checks

The regression suite covers actual subprocess memory-limit growth, host pressure, competing reservations, stable history, invocation-bound repairs, throughput supervision, immutable dependency references, cleanup protection, missing dependencies, accurate metadata rendering, and compact public candidate references. Existing metadata, measurement and complete launch/resume checks also run.

The linked-catalog tests forbid candidate-list iteration during save. Whole read-only roots and nested packed views remain readable. Second-generation receipts declare transitive dependencies; count or dependency mismatches fail visibly. Mutable and temporary inputs retain the normal copy path.

The ACS scale fixture exercises the actual retained 2016 dictionary, 12,688 actual estimate/margin partition paths and 6,344 binding-receipt fixtures. Counts are supplied only where an actual retained receipt establishes them. The fixture includes large repeated candidate-location evidence and exercises input validation before profiling and durable output saving.

The five inspected ACS repairs from the running agent through 2026-12-13 14:56 UTC are retained. Archive-specific tests verify original hashes, complete member inventories, member CRCs and linked receipts before registering native layouts. Missing or mismatched provenance leaves the archive pending. Missing member counts remain unknown even if an archive-level count exists. Native names and positions survive normalization. The geography description explicitly covers its CSV layout; TXT/XLSX layouts remain unvalidated. Sequence groups distinguish recorded partition counts from unknown group totals; national template inference remains explicit. Text descriptors retain their recorded native headers and physical-line count scope. These bindings use zero payload reads, and the archive helper is included in the immutable worker code binding.

## Final results

**76 tests passed in 8.619 seconds; no tests skipped.** The combined run includes the actual six-stage supervisor/subprocess launch and a second launch reusing completed receipts, with zero paid model calls.

| ACS-shaped fixture phase | Seconds |
|---|---:|
| Input validation | 1.859 |
| Metadata profile | 3.566 |
| Durable catalog write | 6.951 |
| Readback and verification | 0.189 |
| **Total** | **12.565** |

Peak resident memory was **207.1 MB**. The output catalog was **98,684,928 bytes**. Results contained **12,688 tables, 122 schemas and 22,821 field definitions**, with **zero payload probes**. Each data artifact retained a view of a 20,000-entry candidate catalog; iteration was prohibited during profiling and saving. First and last candidate identities survived readback, the original inventory SHA-256 stayed unchanged, and the inventory dependency remained declared.

Only the two retained Alaska sequence 0001 tables had exact row counts (29 each), citing their real receipt. The remaining 12,686 test tables retained unknown counts. The 6,344 binding receipts used for scaling are synthetic except that retained Alaska receipt; they do not establish production counts.

The real worker memory-protocol check grew beyond a 96 MiB initial grant under a finite 256 MiB hard guard and completed without restart. Other tests verify that occupied peer reservations and actual host pressure cannot be borrowed away.

## Reproduction

Use the existing shared execution modules and PyArrow:

```bash
PYTHONPATH=/path/to/v11/source:/path/to/substancenet-runtime \
python -m unittest discover -s /path/to/v11/source/tests -p 'test_*.py' -v
```

The local integration environment uses recovered execution-10-compatible shared modules with the new census runtime. The exact Droplet execution-13 installation is not reproduced. No paid model requests or production-data changes occur in these checks.

The installer is separately checked for package/extraction integrity, held-lock rejection, matching backups, preservation of owner controls/credentials/checkpoints/spending and idempotent repeat installation. The published installer is compared to the verified artifact.

## Limits of the evidence

These are regression results and a scaled fixture, not a production completion-time guarantee. The update takes effect when installed on the Droplet. Existing compatible completed profiles are reused; genuinely missing evidence remains visible.
