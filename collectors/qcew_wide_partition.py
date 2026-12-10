"""Write one Parquet row group per native BLS By Area member, without type inference."""
from collections import Counter
from pathlib import Path
import time

import pyarrow as arrow
import pyarrow.compute as compute
import pyarrow.csv as arrow_csv
import pyarrow.parquet as parquet

from parse_qcew_area import FLAGS, GROUP

FORMAT = 'wide-parquet-v1'
ENCODING = 'latin1'
QUARTERS = {'1', '2', '3', '4'}
NUMERIC_LITERAL = r'^-?[0-9]+(?:\.[0-9]+)?$'
PROGRESS_INTERVAL = 20
MAX_FILE_BYTES = 100_000_000


def read_member(archive, name, schema):
    """Read all native fields as text, including empty strings and padded identifiers."""
    options = arrow_csv.ConvertOptions(column_types=schema, strings_can_be_null=False)
    with archive.open(name) as stream:
        table = arrow_csv.read_csv(stream, read_options=arrow_csv.ReadOptions(encoding=ENCODING),
                                   convert_options=options)
    assert table.schema == schema and table.num_rows > 0, name
    return table


def frequencies(column):
    """Count exact string literals without converting missing or disclosure flags."""
    return {item['values']: item['counts'] for item in compute.value_counts(column).to_pylist()}


def check_numeric_literals(table, layout):
    """Require the same numeric literal grammar as the existing long-table parser."""
    for field in layout:
        if field['data_type'] == 'Numeric':
            column = table[field['variable']]
            assert column.null_count == 0
            assert compute.all(compute.match_substring_regex(column, NUMERIC_LITERAL)).as_py()


def partition(directory, archive, names, prefix, release, layout):
    """Validate native codes and reconstruct each complete CSV table from saved Parquet."""
    schema = arrow.schema([(field['variable'], arrow.string()) for field in layout])
    assert len(schema) == 47 and not directory.joinpath(prefix + '-wide.parquet').exists()
    path = directory / (prefix + '-wide.parquet')
    areas, quarters, flags, disclosures = Counter(), Counter(), Counter(), Counter()
    sizes = []
    # Group qualifiers apply to different sets of numeric columns. The class can
    # expose these flags in long output without multiplying the stored records.
    widths = Counter()
    for field in layout:
        if field['data_type'] == 'Numeric':
            variable = field['variable']
            group = GROUP[1] if variable.startswith('lq_') else GROUP[2] if variable.startswith('oty_') else GROUP[0]
            widths[group] += 1
    assert sum(widths.values()) == 32
    started = last_progress = time.monotonic()
    with parquet.ParquetWriter(path, schema, compression='zstd', version='2.6') as writer:
        for name in names:
            table = read_member(archive, name, schema)
            check_numeric_literals(table, layout)
            code = Path(name).name.split(' ')[1]
            assert frequencies(table['area_fips']) == {code: table.num_rows}
            assert frequencies(table['year']) == {release[:4]: table.num_rows}
            counts = frequencies(table['qtr'])
            assert set(counts) <= QUARTERS
            quarters.update(counts)
            areas[code] += table.num_rows
            for group in GROUP:
                for literal, count in frequencies(table[group]).items():
                    disclosures[group + ':' + literal] += count
                    flags[FLAGS[literal]] += count * widths[group]
            writer.write_table(table, row_group_size=table.num_rows)
            sizes.append(table.num_rows)
            if time.monotonic() - last_progress >= PROGRESS_INTERVAL:
                print(len(sizes), 'members written;', round(time.monotonic() - started), 'seconds', flush=True)
                last_progress = time.monotonic()
    with parquet.ParquetFile(path) as saved:
        assert saved.num_row_groups == len(names) and saved.schema_arrow == schema
        for ordinal, name in enumerate(names):
            original = read_member(archive, name, schema)
            assert saved.read_row_group(ordinal).equals(original), name
    assert path.stat().st_size < MAX_FILE_BYTES
    return dict(representation=FORMAT, members=names, member_rows=sizes, source_rows=sum(sizes),
                area_counts=areas, quarter_counts=quarters, group_codes=disclosures,
                long_cells=sum(flags.values()), cell_flags=flags, reconstructed_fields=sum(sizes)*len(schema))
