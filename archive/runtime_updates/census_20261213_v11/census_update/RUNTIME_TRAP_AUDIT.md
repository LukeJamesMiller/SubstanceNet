# Census v11 correction review

Version: `2026-12-census-11`. Evidence contract: `census-metadata-1`.

## Observed production failure

The v10 progress record at 2026-12-13 14:28 UTC reported 53 of 54 data-bearing sources profiled, with ACS row 47 still running. It also reported repeated memory recovery, a failed checked retry with no pending repair target, and several GB of available RAM. The overall final-assessment counter remained zero because final synthesis had not completed.

Three actual agent repair bundles were inspected. They improved ACS context lookup and inferred-key reuse, bound the 2012–2016 template dictionary to checksum-matched retained receipts, and avoided eagerly materializing nested candidate-location catalogs. These improvements are incorporated into v11.

## Corrections

| Defect | Correction |
|---|---|
| The initial worker share was a hard ceiling even when other slots were idle. | Base initial admission on actual remaining concurrency. Admit growth from unreserved RAM before pressure, preserving other reservations, host headroom and a finite process address-space guard. |
| Every reader revision reset learned memory requirements. | Keep source/stage memory history independent of code revision. Retain the prior history and its provenance. |
| An old worker's cancellation could settle the newly checked retry as failed. | Record expected reader revision and dispatched invocation. Settle only the matching actual outcome; keep superseded or intermediate memory retries pending. |
| Preserving a retry target could conceal a new throughput problem. | Keep performance diagnosis available while the corrected invocation runs. |
| Every asset's ambiguous candidate list was expanded during input validation. | Use confirmed/private physical locations for row inventory checks. Compare each immutable candidate node once per query while retaining change detection. |
| Unchanged nested catalogs were expanded in RAM or copied during every profile save. | Preserve read-only evidence views and durable references to eligible immutable catalogs. Record transitive dependencies in receipts so cleanup retains them. |
| Schemas and value statistics were repeatedly constructed for equivalent partitions. | Cache shared schema structure without artifact-specific provenance in its identity, retain evidence separately, and reuse explicitly scoped type samples across compatible partitions. |
| Public catalogs repeated large runtime search-result lists per artifact. | Retain the complete list privately and publish its count and exact catalog node/path reference. Actual acquired artifacts, confirmed locations, sizes and schemas remain enumerated. |
| Reports displayed DiskSequence diagnostics instead of metadata. | Render structured values by content and invalidate old overview caches. Preserve recorded legacy datatypes separately from missing logical annotations. |
| Pending combined completed profiles with unfinished metadata. | Show metadata remaining, queued work and sources awaiting final analysis separately. |

## Preserved boundaries

No default total duration, profile-read, metadata-document size, repair-call count, repair-packet count or repair-assignment lifetime cutoff is introduced. Existing launch/project dollar allowances and owner controls remain effective. The default maximum concurrency remains eight, with actual RAM and runnable work determining admission.

Memory growth does not authorize unreserved allocation beyond the host guard. Source data are unchanged. Retained candidate lists remain unconfirmed location suggestions; they never establish acquired-object identity. Native schemas, estimates and margins remain distinct. New linked catalogs use a newer SQLite format so an older reader fails explicitly instead of misinterpreting a reference node.

Current and transitively referenced catalogs remain protected from runtime cleanup. Source cleanup remains a proposal. The full numeric operating parameters are in CENSUS.md.

## Verification boundary

The full ACS-shaped fixture uses the actual retained 2016 template dictionary and actual partition paths. Most binding receipts are test fixtures and deliberately omit record counts; only retained actual receipts supply counts. The fixture tests scaling and correctness of validation, profiling and saving. It is not a claim that the production collection has completed or that the Droplet has already installed v11.
