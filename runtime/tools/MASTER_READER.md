# SubstanceNet master reader

## Scope

The reader accesses one immutable, portable, private master. It preserves
source-native tables; it does not create harmonized county/month features,
infer geography or time, impute suppressed values, allocate data, or write to
the master. Those are separate scientific dataset construction decisions.
Source-specific use restrictions remain applicable.

## Installation

Install the small reader wheel in the Python environment you already use
(Python 3.10 or newer):

```bash
python -m pip install https://raw.githubusercontent.com/LukeJamesMiller/SubstanceNet/main/runtime/releases/substancenet_reader-0.1.0-py3-none-any.whl
```

In Colab use the same URL with `%pip install`. PyArrow is the only runtime
dependency. No repository checkout is needed. The files
`substancenet_dataset.py` and `read_master.py` can also be placed together
on the Python import path for standalone use.

## Point the reader at the master

Supply the directory containing `members.csv` and
`source-documents.sqlite3`. This can be a local or mounted Drive directory.
The reader does not authenticate, download files, or locate the master
automatically. Only the TAR volumes required by the selected operation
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

Expect `MasterLookupError` for unknown or ambiguous identities,
`MissingVolumeError` for missing selected data TARs, and
`MasterIntegrityError` for mismatched metadata, counts, schemas or content.
Corrupt SQLite, CSV, TAR, and Parquet structures may also raise their
underlying library errors.

## Actual-master acceptance

For a mounted Google Drive master, run the [Colab acceptance notebook](https://colab.research.google.com/github/LukeJamesMiller/SubstanceNet/blob/main/runtime/tools/Validate_SubstanceNet_Reader.ipynb). It installs the pinned reader wheel, automatically selects bounded canonical tables, and writes a local JSON test report without changing the master.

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
Actual private Drive data are not included in the offline fixtures or package.

## Development

From the directory containing the reader modules and `pyproject.toml`:

```bash
python -m pip wheel --no-deps --no-build-isolation .
python -m unittest discover -p 'test_substancenet*.py' -v
python -m unittest test_read_master -v
```

The wheel contains only the reader modules and public import facade. Tests
use synthetic SQLite, CSV, TAR and real Parquet files. No original data,
secrets, collection workflow, or controller code is included.
