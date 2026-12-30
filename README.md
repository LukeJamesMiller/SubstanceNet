# SubstanceNet

Source-native public data and reproducible scientific dataset construction for U.S. counties. The [public portable master](https://drive.google.com/drive/folders/11gdn4YkowKsgS-al0WyPjhE-J1w_z2Nn) is hosted separately on Google Drive. The reader preserves native tables and provenance; it does not harmonize data or construct county/time features.

## Start here

- [Open the Google Drive acceptance notebook in Colab](https://colab.research.google.com/github/LukeJamesMiller/SubstanceNet/blob/main/notebooks/Validate_SubstanceNet_Reader.ipynb) — bounded actual-master checks and a local JSON report.
- [Install and use the Python reader](reader/README.md) — source discovery, native Parquet access, record IDs, provenance and optional verification.
- [Scientific dataset specification](protocols/dataset_specification.md) — source list, conditions, and future construction requirements.
- [Current project status](STATUS.md) — master access, reader tests, and remaining acceptance work.

Install the released reader without cloning the repository:

```bash
python -m pip install https://raw.githubusercontent.com/LukeJamesMiller/SubstanceNet/main/releases/substancenet_reader-0.2.0-py3-none-any.whl
```

```python
from substancenet_reader import SubstanceNetMaster

with SubstanceNetMaster.from_public_drive(cache_dir=".substancenet-cache") as master:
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

The master folder and its transfer receipt are publicly accessible without signing in. The v0.2 reader uses direct HTTP byte ranges for selected TAR members. The first connection caches approximately 592 MB of metadata; later connections reuse the verified local cache. Local and mounted file paths remain supported. [Bounded actual-master acceptance passed](notebooks/reports/public-master-2026-12-30.json). The scientific SubstanceNet dataset constructor is separate work.

The earlier collection/conversion controller, source snapshots, census, detailed progress, repair journals and deployment tools remain preserved in [history](history/README.md). They are not active reader dependencies. Do not restart the historical controller or modify the master merely to run reader tests.
