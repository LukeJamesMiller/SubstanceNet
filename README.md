# SubstanceNet

SubstanceNet is building a county-level research dataset on substance use in the United States. The [first snapshot](snapshots/first-2025-12/) is **in progress**. The approved collection covers January 2017 through December 2025 and required predecessor releases. There is no dataset class or base configuration yet.

| Location | Contents |
|---|---|
| [Specification](protocols/dataset_specification.md#3-fixed-source-list) | The 53 selected sources and the requirements for each phase. |
| [Access inventory](access_test/SUMMARY.md) | Source routes, terms, access tests and failures for all 61 candidates. |
| [Collectors](collectors/) | Download programs, local parsers, checks and supporting evidence. Commands run from the repository root. See [working environments](RUNTIME_NOTES.md). |
| [Snapshots](snapshots/) | Files grouped by snapshot and source row. Each source manifest indexes original files, provenance sidecars and derived outputs. `check-2025-12` is a historical verification run, not a second required collection. |
| [Manual handoffs](manual/) | Owner-supplied originals by row. `manual/packages/` holds packages and their provenance. Templates are not rulings. |
| [Status](STATUS.md) and [decisions](QUESTIONS.md) | Collection coverage, next tasks and owner rulings. Only Luke changes [owner controls](OVERRIDES.md). |
| [Run reports](results/) and [history](docs/history/) | Current report and metrics, archived reports, previous status and full answered questions. |

For example, `python3 collectors/census_gazetteer.py LABEL 2025-12` collects the national Census Gazetteer county archives into a new snapshot. `python3 collectors/derive_gazetteer.py LABEL` builds and verifies their derived table. Use a new label rather than overwriting existing originals. Source-specific terms, attribution and confidentiality conditions travel with the data.
