# SubstanceNet

SubstanceNet preserves a closed collection of public data for later explicit scientific dataset construction.

## Current work: Parquet master interface

The `first-2025-12` collection, native-data census, and off-host preservation/cleanup are complete. The next stage builds source-native Parquet tables, an indexed provenance companion, a read-only interface, and a linked package containing the originals and conversion code.

**Implementation is prepared; production conversion starts with the master launcher.** The census catalog is not the master dataset. Coverage and completion will be reported from actual conversion receipts.

- [Launch, resume, status, budgets, and stage work order](MASTER.md)
- [Current status](STATUS.md)
- [Complete representation, provenance, and release contract](protocols/parquet_master_handoff.md)
- [Closed census manifest](census/first-2025-12/MANIFEST.json)
- [Final cleanup restoration index](storage/cleanup/44f47fb56c17eb047092/AUDIT.json)
- [Scientific requirements and source list](protocols/dataset_specification.md)
- [Standing rules](protocols/standing_rules.md) and [owner rulings](QUESTIONS.md)

The master preserves native grains, editions, values, time/geography definitions, missingness and uncertainty. The later `SubstanceNet` dataset class chooses scientific parameters explicitly. Standard Parquet access does not require PyTorch.

Current code: `substancenet_master.py` coordinates the stage; `substancenet_master_catalog.py` reads frozen inventories and restores exact inputs; `substancenet_master_data.py` provides initial conversion and provenance access. Additional native reader families are implementation work during the stage.

The owner authorized a new master spending epoch starting at zero, with a **$200 project cap** and **$30 per run**. Previous accounting remains preserved. [Historical controls](docs/history/pre-master-20261214/README.md) document the preceding stages.


