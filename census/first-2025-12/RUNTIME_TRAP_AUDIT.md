# Census runtime audit and corrections

Prepared release: **2026-12-census-9**.

Reviewed baseline: census v8, its installed execution-13 interfaces, current GitHub control documents and progress, and the production failures supplied in this conversation. The review followed launch, source admission, reader execution, repair, owner control, publication, resume, and completion. This is a code and local integration audit; it is not a claim that the production census has completed.

## Material findings and changes

| Finding | Consequence in the earlier implementation | Correction in v9 |
|---|---|---|
| Default repair-count and assignment-duration ceilings | The agent could stop after 40 calls or a packet/time allowance while authorized dollars remained. | No default total call, packet, or repair-assignment duration cutoff. Optional explicit owner limits remain supported and visible. Existing dollar ceilings remain enforced. |
| Failed-attempt history became permanent suppression | Authentication, temporary capacity loss, or interruption could prevent later useful retries. | Retain history and continuation; reopen on recoverable dependencies or changed owner direction. Unknown pending API requests remain accounted for. |
| Repair review waited for the whole source pass | A long independent source delayed diagnosis or retry of an already-known failure. | Review failures during active work. Expired service retries also wake while unrelated workers remain active. |
| Repeated protocol/action errors created another hidden stop | A small number of malformed model responses or repeated tool actions could end repair without an owner-selected limit. | Give feedback and retain context without an implicit terminal count. Reuse unchanged paged reads. Authorized spending still bounds model work. |
| Questions and overrides were effectively disconnected | The owner could not alter the running supervisor or answer current dependencies. | Live GitHub settings, instructions, answers, local shell controls, private credential reload, and requested/applied acknowledgements. |
| Old answers could override newer instructions | Historical budget assignments could silently replace a later table edit during an unrelated status update. | Track the latest explicit direction per field. Agent commits do not replay answers. Conflicting new answers retain the last valid direction and report ambiguity. |
| A live allowance change could be consumed too early | An incomplete source stayed dormant after the owner increased its allowance while another source ran. | Track the revision used by each invocation; requeue affected incomplete work both before and after the old invocation finishes. Successful work remains reused. |
| `--no-publish` also disabled repairs | A publication flag silently removed agent capability. | Publication and repair controls are independent. Local-only mode activates hash-verified private repair bundles and preserves accounting. |
| An upgrade silently dropped previous reader repairs | A changed base-bundle digest made earlier checked activations disappear. | Preserve compatible immutable corrections for their exact targets. Incompatible corrections remain visible for migration. Current inventory policy is loaded separately from retained reader code. |
| Publishing failure aborted preparation | Fetch or push authentication failure stopped safe local work before repair supervision initialized. | Keep local work moving when the checkout permits it. Retain pending publication, ask for the specific dependency, and retry. |
| Later owner edits required another launch to merge | Independently advanced remote commits blocked status publication until restart. | Synchronize during the run. Merge generated question sections while preserving answers, rulings, and unrelated owner text. Substantive unresolved conflicts remain explicit. |
| Final reporting could fail after the findings push | A second push in shutdown could turn a completed live run into an avoidable failure exit. | Keep the final reporting retry path live as well. Publication confirmation remains distinct from completed local science. |
| Temporary capacity loss exited the run | Zero immediate worker capacity or low analysis RAM was treated as final failure. | Wait, remeasure, continue control polling, and resume. A working set larger than the machine becomes a code-repair task. |
| Worker concurrency was fixed at stage creation | Live increases could not affect the existing pool; an arbitrary 16-worker parser ceiling remained. | Threads are created lazily up to the finite source count. Actual admission follows current owner settings and measured RAM/disk, without a CPU-core cap. |
| Repair RAM guard confused virtual and resident memory | Normal interpreter mappings could violate a limit derived from available physical RAM. | Account for baseline virtual mappings when applying the repair process memory guard. Reserve repair capacity separately from source workers. |
| Production scratch became required scientific data | Fixtures, quarantine, backups, and assembly checkouts produced false native-reader failures. | Retain physical inventory evidence but classify unregistered working material separately. Registered or provenance-confirmed acquired originals keep their native-data obligations. |
| Conventional license notices were parsed as tables | `ODbL-1.0.txt` and related notices triggered fixed-width reader failures. | Recognize exact conventional documentary identifiers without excluding similarly named data. |
| Every isolated source walked the whole production volume | Process-local inventory caching caused redundant work. | One locked on-disk production index per launch/control generation is shared across source processes. |
| Completed receipts hid changed or newly supplied inputs | Cached inventories could miss filesystem changes and newly available local objects. | Compare current size/mtime and source-specific additions/candidate locations. Selectively refresh inventory without repeated payload hashing or claiming filename matches establish identity. |
| A stale guide could install an old release | GitHub guidance referred to v4 while v8 was running. | Publish the current guide and control reference. New installers reject accidental downgrade and preserve a backup for explicit rollback. Old downloaded installers cannot be retroactively changed. |
| `--batches` was a no-op presented as a scheduling control | The owner could tune a setting that changed nothing. | Mark it deprecated and state that it has no scheduling effect. The scheduler uses an event-driven source queue. |
| Repair tools could not perform ordinary dependency fixes | More model calls could not overcome a missing reader library. | Install ordinary Python packages into private recorded dependency bundles used by child workers and checks. The running supervisor's own imports remain stable. |
| Runtime catalogs accumulated indefinitely | Superseded decoded/profile/legacy catalogs consumed disk after durable replacement. | After complete, confirmed publication and idle execution, reclaim only recognized unreferenced runtime catalogs. Preserve referenced catalogs, originals, artifact checkpoints, and recovery material; write a private audit. |

## Verification

Focused local fixtures cover the actual control loop, source scheduler, repair worker/accounting interfaces, native inventory/profile code, child processes, and Git conflict/publication paths. API responses are scripted; no paid API or production operations are used in these checks.

- A repair worker completed 47 request/accounting iterations and continued after an explicit 40-call ceiling was removed in the same process.
- Authentication recovery, interrupted-request reservations, budget changes, retained tool steps, dependency installation, repeated invalid responses, and checked private activations were exercised.
- Owner pause, live concurrency increases, question-answer budget changes, temporary zero capacity, transient retry timers, and both read-allowance timing races were exercised without restarting the supervisor.
- A forced question-file conflict retained the remote answer, a new local question, historical ruling, and outside-block owner note in the confirmed remote commit.
- Concurrent inventory processes shared one scan. Changed inputs and newly supplied candidates invalidated the relevant inventory. Unknown remote schemas remained unfinished.
- Cleanup retained current and legacy references, originals, artifact checkpoints, nested repair files, and symlink targets; malformed or unknown references held cleanup.
- The six-stage lifecycle fixture uses actual local Git publication, native readers, PyArrow measurements, receipt resume, and an intentionally malformed source. Detailed release results are in `VERIFICATION.md`.

## Limits and boundaries that remain

| Control or boundary | Default / behavior | How it changes |
|---|---|---|
| Model spending | USD 10 this launch; USD 650 cumulative project. Retained pending reservations count. | Explicit live `budget_usd` / `project_budget_usd` owner setting. Installation does not raise either. |
| Total model calls / packets / assignment time | No default cutoff. | Optional live `max_model_calls`, `max_repair_packets`, `repair_minutes`. `none` removes the limit; zero calls/packets disables new model work. |
| Overall runtime | `--minutes 0` has no deadline. | A positive launch argument sets one. `--exit-when-blocked` explicitly chooses finite batch behavior. |
| Requested concurrency | 8 by default; actual work depends on available sources, memory, and disk. | Live `workers` / `max_workers`. No CPU-core or arbitrary 16-worker cap. |
| Operating / repair RAM reserve | 768 MiB / 512 MiB. Source working-set estimates start at at least 512 MiB when admitted and adapt from observations. | Fixed implementation parameters in this release. They constrain simultaneous memory, not total evidence. |
| Memory-pressure retry | Two larger-memory attempts, then agent diagnosis of a smaller working implementation. | The agent changes worker code; the whole census does not end at this threshold. |
| Disk reserve | 5 decimal GB before admission. | Live `reserve_gb`. Insufficient capacity waits and is reported. |
| Child checkpoint grace | 15 seconds after an explicit stop or cooperative restart. | Fixed implementation parameter; only owned child processes are terminated. Durable checkpoints remain. |
| No-progress diagnosis | 300 seconds. | Live `worker_stall_seconds`; zero disables the diagnostic trigger. This is not a source lifetime limit. |
| Total native-profile reads / metadata document size | Zero configured allowance means no total read / per-document size cutoff. | Live `profile_read_gib` / `metadata_max_mib`. Positive limits leave unfinished evidence pending. |
| Value statistics | 1,000 sampled rows; 2 MiB sample buffer. | Live `sample_rows` / `sample_bytes`. Required native structures remain fully enumerated. |
| Representation measurements | The complete finite source/schema/format/grain plan determines automatic allowance. | Live `probe_read_mib`, `probe_minutes`, `max_probes`; zero means workload-derived. Unmeasured groups remain unfinished. |
| One representation sample | Primary: 16 MiB / 10,000 rows / 120 seconds. One refinement: 64 MiB / 40,000 rows / 480 seconds. | Fixed measurement implementation parameters. Refinement follows multiple tables, more than 25% chunk-density difference, or no complete primary record. The repair agent can revise measurement code. |
| Aggregate measurement / temporary space | Per planned group: 80 MiB, 600 seconds, two attempts. Temporary-space estimate 512 MiB above disk reserve; interpreter check 30 seconds. | Aggregate probe controls do not change the per-attempt deadlines. A per-attempt timeout becomes a repairable issue and leaves its group unfinished. |
| Model request / shell-check operation | 120 seconds each. | Live `repair_request_seconds` / `repair_shell_seconds`; one operation timeout does not end the agent's lifetime. |
| Model context / response | 120,000 input bytes / 5,000 output tokens. | Live `repair_max_input_bytes` / `repair_max_output_tokens`; ranged reads and retained continuation support larger work. |
| Repair file / shell text buffers | 500,000 bytes per editable file; 20,000 command characters; 12,000-byte shell-output tail; 6,000-byte check-output tail; 24,000-byte paged-read target. | Fixed tool buffers; use helper modules, shorter commands, ranged reads, or output files. These do not cap census data or total repairs. |
| Model and effort | Existing `gpt-6.2-sol`; `low` effort. | Effort is live `low` / `medium` / `high`. Model selection is not a live setting in this release. |
| Polling / reporting | Local controls about 1 second; remote controls 15 seconds; terminal 30 seconds; normal GitHub report 300 seconds, plus events. | Remote control and reporting intervals are exposed. Network operations can delay acknowledgement; status shows requested versus applied revisions. |

Local settings explicitly pinned through `set` override remote settings until cleared. Malformed or contradictory owner changes retain a valid prior direction and remain visible. An ambiguous first observation does not authorize spending above an explicit table value. Model authentication errors hold model work after the first failure; valid credentials are supplied privately and reloaded. Unknown API charges are never silently erased.

Missing acquired objects, native layouts, dictionaries, or correct format readers remain real unfinished work. Naming a file or matching its size does not prove it is the required object. The agent must obtain retained evidence or implement a correct reader; it cannot declare success by relabeling an unresolved scientific input.

The repair agent can modify supported reader, inventory, analysis, measurement, and helper code and install private Python dependencies. It cannot hot-replace the running supervisor, publisher, or memory controller. Those require a runtime update. System packages, unavailable credentials, new acquisitions outside the closed collection, and unresolved scientific choices remain explicit dependencies. The live question interface reports them without abandoning independent work.

## Measurement scope and presentation bounds

Supported local delimited, JSON, and workbook tables receive conversion measurements. Remote-only payloads and unsupported native formats remain in their native representation, with reasons in `native_retained` and native storage totals. A missing supported row count or decoded size yields an `Unknown` estimate and native fallback; it does not justify an all-Parquet total. All planned measurement groups contribute to pending/completed counts.

The analysis uses fixed display bounds: 16 example table IDs/evidence references per identifier membership, 32 count and 64 coverage examples per source, 256 product member/shared-object examples, 20 largest objects, and the first 30 decision groups in Markdown. Full catalogs and membership selectors retain the complete evidence. Catalog files are sharded at 16 MiB; oversized records use lossless 1 MiB text fragments. These serialization and display bounds do not omit source obligations.

Temporary model-service retries start at 15 seconds, double to a 300-second maximum delay, and honor a longer provider `Retry-After`; there is no retry-count ceiling. RAM-held repair tools recheck after 5 seconds while retaining the tool step without another model request.
