# SubstanceNet master reader

## Scope

The reader accesses one immutable, portable master (public Drive or local directory). It preserves
source-native tables; it does not create harmonized county/month features,
infer geography or time, impute suppressed values, allocate data, or write to
the master. Those are separate scientific dataset construction decisions.
Source-specific use restrictions remain applicable.

## Installation

Install the small reader wheel in the Python environment you already use
(Python 3.10 or newer):

```bash
python -m pip install https://raw.githubusercontent.com/LukeJamesMiller/SubstanceNet/main/releases/substancenet_reader-0.2.0-py3-none-any.whl
```

In Colab use the [acceptance notebook](../notebooks/Validate_SubstanceNet_Reader.ipynb), which verifies the release wheel's SHA-256 before installing it. PyArrow is the only runtime
dependency. No repository checkout is needed. The canonical source package is `reader/src/substancenet_reader/`. The older standalone module URLs under `runtime/tools/` remain frozen compatibility copies.

## Connect directly to the public master

```python
from substancenet_reader import SubstanceNetMaster

with SubstanceNetMaster.from_public_drive(cache_dir=".substancenet-cache") as master:
    sources = master.list_sources()
    tables = master.list_tables(source_row=46, limit=20)
    table_id = tables[0]["table_id"]
    details = master.describe(table_id)
    schema = master.schema(table_id)
```

The default is the [published master folder](https://drive.google.com/drive/folders/11gdn4YkowKsgS-al0WyPjhE-J1w_z2Nn).
No account, OAuth credential or Drive mount is needed. The reader downloads
`COMPLETE.json`, `members.csv` and `source-documents.sqlite3` (approximately
592 MB total) to a local cache on first use, checking the two metadata indexes
against the receipt's size and SHA-256. An explicit `cache_dir` allows reuse of
the verified snapshot-specific metadata. Omit it for temporary metadata that
is removed when the reader closes.

The remote backend reconstructs TAR member offsets from the original
deterministic assembly order. It checks archive sizes against the receipt,
validates each selected TAR header, then provides a seekable stream over
only that member's bytes. Small members (up to 1 MiB) are fetched in one range
and reused from a bounded 16 MiB/128-entry in-memory cache. Larger members
are streamed in ranges up to 1 MiB. Arrow can read selected row groups/columns
without retrieving the other members or entire TAR. Google may impose download
quotas, or stop honoring byte ranges. Refused ranges raise an error rather
than silently downloading the volume. If necessary, supply `api_key=`
from an environment variable or notebook secret to use the official Drive
v3 API. A project API key does not authenticate access to a user's Drive.
Do not commit credentials.

For another compatible public snapshot, pass `folder_url=` and either
`receipt_id=` (the public file ID of its COMPLETE.json) or a Google Drive API
key. Only use snapshots created by the same deterministic packer.

## Point the reader at an existing local master

Supply the directory containing `members.csv` and
`source-documents.sqlite3`. This can be a local or mounted Drive directory.
The local constructor does not authenticate, download files, or locate the master automatically. Only the TAR volumes required by the selected operation
need to be present.

```python
from substancenet_reader import SubstanceNetMaster

with SubstanceNetMaster("/path/to/master") as master:
    sources = master.list_sources()
    tables = master.list_tables(source_row=46, limit=20)
    matches = master.search_tables("2024", source_row=46, limit=20)
    table_id = "row-46-table-ded6022afe79c6c4a82e0c77"
    details = master.describe(table_id)
    archives = master.required_archives(table_id)
    schema = master.schema(table_id)
    data = master.load(table_id)
```

Choose an actual canonical table ID from the index. The example ID is the
California 2024 FBI part documented in the first portable master.
`list_sources` reports only represented source rows. The labels follow the
fixed 55-source list in section 3 of the project specification; they are
convenience labels, not normalized measures.

## Select and stream

```python
with SubstanceNetMaster("/path/to/master") as master:
    for batch in master.iter_batches(
        "row-46-table-ded6022afe79c6c4a82e0c77",
        batch_size=32768,
        include_record_id=True,
    ):
        print(batch.num_rows)
```

Use `columns=[...]` with exact physical column names to project a subset
in that order. Unsupported or ambiguous names raise an error. Omitting
columns preserves physical names, types, order, nulls, leading zeros,
duplicates, and stored native ordinals. `load` returns an in-memory Arrow
Table; convert explicitly to pandas if needed. Use batches for larger data.

`include_record_id=True` appends the stable
`__substancenet_master_record_id` column. Converted tables use stored native
row ordinals, including gaps. Adopted Parquet uses the recorded first ordinal
plus global row position across files and batches. Pass these IDs to `trace`
to resolve source records through the appropriate manifest. The option is off
by default, preserving raw-table behavior.

## Native identities and aliases

- `describe` resolves one exact canonical table ID, master table ID, or
  registered CMS occurrence alias.
- `resolve_table_ids` resolves an exact ID or registered archive-to-part
  association. FBI archive groups return retained canonical part IDs, not
  a merged dataset. Select or intentionally combine parts yourself.
- Canonical discovery excludes alternate record namespaces and duplicate CMS
  occurrence aliases. A trace may resolve an alternate record namespace.
- `manifest` returns the original, identity-checked TABLE.json, including
  native field definitions and source metadata. It requires the manifest TAR,
  not the Parquet TARs.
- `schema` inspects the first Parquet footer. A full load or fully exhausted
  batch iterator checks compatible physical schemas and total record count.

## Verification and errors

The reader indexes the member CSV once per instance on its first exact
lookup using a private temporary local SQLite cache. Later lookups reuse it;
it is rebuilt if the CSV changes. Use a context manager or `close()` to
release the cache. TAR members are read directly, without extraction.

Normal reads check selected member size, physical schemas and record counts;
they do not hash entire archives. `verify(table_id, include_manifest=True)`
explicitly streams and SHA-256 checks only that table's data members and
checks its original manifest. It does not verify the transfer receipt.
An early-stopped batch iterator has not checked whole-table record counts.
`COMPLETE.json` pertains to the full transfer; it is not required for a
partial local copy.

Public reads also raise `DriveTransportError` or `DriveRangeError` for transport or range failures.
Expect `MasterLookupError` for unknown or ambiguous identities,
`MissingVolumeError` for missing selected data TARs, and
`MasterIntegrityError` for mismatched metadata, counts, schemas or content.
Corrupt SQLite, CSV, TAR, and Parquet structures may also raise their
underlying library errors.

## Actual-master acceptance

For the public Google Drive master, run the [Colab acceptance notebook](https://colab.research.google.com/github/LukeJamesMiller/SubstanceNet/blob/main/notebooks/Validate_SubstanceNet_Reader.ipynb). It installs the versioned reader wheel, connects directly without mounting a Drive, automatically selects bounded canonical tables, and writes a local JSON test report without changing the master.

The public CLI can use a persistent cache: `substancenet-reader --public-drive --cache-dir .substancenet-cache sources`. The optional `GOOGLE_DRIVE_API_KEY` environment variable selects the official Drive API.

The installed command supports `sources`, `tables`, `search`, `describe`,
`manifest`, `resolve`, `trace`, `smoke`, and `verify`.

```bash
substancenet-reader --root "/path/to/master" sources
substancenet-reader --root "/path/to/master" tables --source-row 46 --limit 10
substancenet-reader --root "/path/to/master" describe row-46-table-ded6022afe79c6c4a82e0c77
substancenet-reader --root "/path/to/master" smoke row-46-table-ded6022afe79c6c4a82e0c77
substancenet-reader --root "/path/to/master" verify row-46-table-ded6022afe79c6c4a82e0c77 --manifest
```

The smoke command reads the schema and at most one row without printing
native values. Verification reads all selected member bytes, so run it only
when wanted. First run the metadata-only commands, then a smoke read for a
small converted table and an adopted/multipart table with available volumes.
Actual Drive data are not included in the offline fixtures or package.

## Development

From the repository's `reader/` directory:

```bash
python -m pip wheel --no-deps --no-build-isolation .
PYTHONPATH=src python -m unittest discover -s tests -p 'test_*.py' -v
```

The wheel contains only the reader modules and public import facade. Tests
use synthetic SQLite, CSV, TAR and real Parquet files. No original data,
secrets, collection workflow, or controller code is included.
