# SubstanceNet

SubstanceNet preserves a closed collection of public data for later explicit scientific dataset construction.

## Current work

The `first-2025-12` collection, native-data census and storage cleanup are complete. The active deliverable is source-native Parquet and one indexed companion mapping output rows to the source document actually read. Public release packaging is separate.

**Substantial conversion output exists; the private master remains unfinished. The current run is stopped.** [STATUS.md](STATUS.md) gives the latest recorded state, observation time, active-work evidence, remaining work and spending. Published status does not by itself establish that a process is running on the droplet.

## Project interfaces

| Entry | Purpose |
|---|---|
| [STATUS.md](STATUS.md) | Overall progress, actual workers, blockers, budget and freshness |
| [MASTER_PROGRESS.md](MASTER_PROGRESS.md) | Detailed conversion, repair, coverage and package evidence |
| [QUESTIONS.md](QUESTIONS.md#open-questions) | Owner decisions, answers and recorded application |
| [OVERRIDES.md](OVERRIDES.md#current-owner-directions) | Current owner directions and acknowledgement/application |
| [Runtime source and provenance](runtime/README.md) | Reviewed controller sources, recovery changes, checksums and owner fetch instructions |
| [Owner commands](MASTER.md#owner-commands) | Status, budget, workers, pause, resume, stop, updates and answers |
| [AGENTS.md](AGENTS.md) | Concise objective, constraints, preferences and completion contract |
| [MASTER.md](MASTER.md) | Current components, runtime operations and evidence locations |

The master preserves native grains, editions, values, time/geography definitions, missingness and uncertainty. Later `SubstanceNet` dataset builders choose scientific parameters explicitly. Standard Parquet access does not require PyTorch.

## Portable master access

Use the [SubstanceNet master reader](runtime/tools/MASTER_READER.md) to search source-native tables and read the portable private master from a local or mounted directory. The versioned reader wheel is independent of the collection and controller; it contains no private data. Scientific dataset construction remains separate.

## Data and reference contracts

- [Active Parquet representation and source-mapping requirements](protocols/parquet_master_handoff.md)
- [Scientific requirements and source list](protocols/dataset_specification.md)
- [Closed census manifest](census/first-2025-12/MANIFEST.json)
- [Final cleanup restoration index](storage/cleanup/44f47fb56c17eb047092/AUDIT.json)
- [Runtime environments and dependencies](RUNTIME_NOTES.md)
- [Repository history and superseded workflows](docs/history/README.md)

The existing master epoch is `parquet-master-v1`, initially with a **$30 run limit and $200 cumulative project limit**. Its recorded spending continues across updates and runs. The epoch is not initialized again during this rework. Change limits through `substancenet budget` or the [settings table](OVERRIDES.md#supervisor-settings); JSON is internal storage. [Budget direction](OVERRIDES.md#master-budget-and-continuity)
