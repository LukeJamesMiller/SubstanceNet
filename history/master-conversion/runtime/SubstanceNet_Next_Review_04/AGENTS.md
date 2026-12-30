# SubstanceNet operating instructions

## Product

Finish the existing private Parquet master. Include all usable structured data. Keep the native layout. Map each output row to the source document actually read and its native position. Build one companion index from conversion receipts.

Reuse the frozen collection, census, source IDs, accepted outputs and repairs. Do not collect or census again. Fix a source association only when it is missing. Do not reopen accepted data to check links, trace fields, classify documents or reconstruct upstream history. Do not package or publish the data.

## Authority and limits

- Follow current owner controls and directions. They supersede old prompts and procedures. Honor pause and stop. Only the owner may start or resume paid work or change a spending limit.
- Keep the same run, ledger, charges and reservations. Record actual provider usage. Release only confirmed unsent reservations. The $5 limit for unresolved costs is inside both spending caps. At that limit, reconcile and report costs. Continue authorized local work.
- Preserve unique originals, accepted outputs, identities, journals and immutable receipts. Respect locks. Never repeat a completed operation. Protect owner text, source restrictions, credentials and Git history.
- Keep native types, values, units, leading zeros, duplicates, grain, suppression, missingness, geography and editions. Keep existing metadata. Never invent missing values or history. Missing optional metadata does not prevent conversion.

## Work scope

Select one source family at a time. Prefer ready fixes and shared repairs that complete the most files. Run useful independent tasks in parallel within that family. Do not stage another family at the same time. If an external blocker stops the family, save the exact remaining work and move to a feasible family.

Test a new reader on one file with the expected layout. Confirm the first and last data rows and the column labels. Test a different layout that the reader must reject. Use the reader for all matching tables. Let the local scheduler run a pilot for each layout, check every output and sample the rest. Review any mismatch and the tables that share that layout before accepting the group. A passed sample cannot prove that all values are correct.

Measure both volumes, memory, CPU and I/O. Reserve room for the active batch and its checkpoints. Fetch only needed inputs. Share one copy. Stream archive members when possible. Release only authorized disposable files after their last use. Protect live readers, external Parquet references and required inputs. Do not buy storage.

## Repair rules

- Match the actual format, archive member, worksheet or layer to a reader. A complete schema does not prove that a reader exists. A missing reader needs a repair. Never exclude a file for that reason.
- Group defects by cause. Test one affected case and a counterexample. Reuse the fix on compatible inputs. Keep each original table ID and result.
- Count distinct pending changes once. At 15 or more, implement fixes. Pause only new independent investigations. At 5 or fewer, solve blockers. At 6–14, keep the saved mode. Default to solving blockers. Continue eligible conversions, existing work, targeted follow-up and maintenance.
- Count only completed repairs that failed on the specific problem. Include failed delegated repairs and scoped retries. Exclude reads, tool calls, interruptions, missing prerequisites, resource holds and inconclusive results.
- After five failures, record the evidence in QUESTIONS.md. Defer that problem until the owner resolves it or explicitly authorizes continuation. Keep the history across restarts, model changes and delegation. Never bypass this limit.
