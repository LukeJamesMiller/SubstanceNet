# SubstanceNet

Source-native public data and reproducible scientific dataset construction for U.S. counties. The private portable master is stored separately from this repository. The reader preserves native tables and provenance; it does not harmonize data or construct county/time features.

## Start here

- [Open the Google Drive acceptance notebook in Colab](https://colab.research.google.com/github/LukeJamesMiller/SubstanceNet/blob/main/notebooks/Validate_SubstanceNet_Reader.ipynb) — bounded actual-master checks and a local JSON report.
- [Install and use the Python reader](reader/README.md) — source discovery, native Parquet access, record IDs, provenance and optional verification.
- [Scientific dataset specification](protocols/dataset_specification.md) — source list, conditions, and future construction requirements.
- [Current project status](STATUS.md) — owner-confirmed backup, reader tests, and remaining acceptance work.

Install the released reader without cloning the repository:

```bash
python -m pip install https://raw.githubusercontent.com/LukeJamesMiller/SubstanceNet/main/releases/substancenet_reader-0.1.0-py3-none-any.whl
```

```python
from substancenet_reader import SubstanceNetMaster

with SubstanceNetMaster("/path/to/private/master") as master:
    sources = master.list_sources()
    tables = master.list_tables(source_row=46, limit=10)
```

## Repository layout

| Location | Purpose |
| --- | --- |
| [reader/](reader/) | Canonical production package, tests and build configuration |
| [notebooks/](notebooks/) | Colab acceptance workflows |
| [releases/](releases/) | Versioned installable reader wheel |
| [protocols/](protocols/) | Scientific and source-use contracts |
| [QUESTIONS.md](QUESTIONS.md) | Retained source-use decisions and stable ruling IDs |
| [history/](history/) | Exact archived collection/conversion snapshot and recovery references |
| [runtime/](runtime/) | Frozen compatibility paths for previously published reader URLs |

## Current scope

The owner reported that the private master was backed up to Google Drive. The reader is released and has passed offline regression tests. Actual-drive acceptance remains pending. The scientific SubstanceNet dataset constructor is separate work.

The earlier collection/conversion controller, source snapshots, census, detailed progress, repair journals and deployment tools remain preserved in [history](history/README.md). They are not active reader dependencies. Do not restart the historical controller or modify the master merely to run reader tests.
