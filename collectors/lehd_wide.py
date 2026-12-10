"""Derive lossless wide block-pair tables from registered LEHD release assets, offline."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import time

import pyarrow as arrow
import pyarrow.compute as compute
import pyarrow.csv as arrow_csv
import pyarrow.parquet as parquet

from census_gazetteer import SNAPSHOTS, save_json
from release_original import STAGING, verify_release_original

ROW = 'row_56'
MANIFEST = 'manifest.json'
FIELDS = 'w_geocode h_geocode S000 SA01 SA02 SA03 SE01 SE02 SE03 SI01 SI02 SI03 createdate'.split()
SCHEMA = arrow.schema([(field, arrow.string()) for field in FIELDS])
HEADER = (','.join(FIELDS) + '\n').encode('ascii')
FILE_NAME = re.compile(r'([a-z]{2})_od_(aux|main)_(JT0[0-5])_([0-9]{4})\.csv\.gz')
GROUPS_PER_PART = 32
BLOCK_BYTES = 1024 * 1024
MAX_BYTES = 100_000_000


def digest(path):
    """Hash exact saved bytes."""
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def preflight(directory, manifest, name):
    """Bind the original, public release record and sidecar to their recorded identities."""
    assert FILE_NAME.fullmatch(name) and name in manifest['external_originals']
    path = directory / (name + '.sidecar.json')
    assert digest(path) == manifest['files'][path.name]
    receipt = json.loads(path.read_bytes())
    assert receipt['file_name'] == name and receipt['snapshot'] == manifest['snapshot']
    verify_release_original(receipt, manifest, directory)
    original = (STAGING / receipt['staging_path']).resolve(strict=True)
    assert original.is_relative_to(STAGING) and original.name == name
    return receipt, original


def validate_fields(batch, part):
    """Check identifier widths, counts, creation-date literals and state-pair membership."""
    assert batch.schema == SCHEMA and batch.num_rows
    for position, column in enumerate(batch.columns):
        pattern = '^[0-9]{15}$' if position < 2 else '^[0-9]{8}$' if position == 12 else '^[0-9]+$'
        assert column.null_count == 0 and compute.all(compute.match_substring_regex(column, pattern)).as_py()
    workplace = compute.utf8_slice_codeunits(batch.column(0), 0, 2)
    residence = compute.utf8_slice_codeunits(batch.column(1), 0, 2)
    comparison = compute.equal if part == 'main' else compute.not_equal
    assert compute.all(comparison(workplace, residence)).as_py()


def reconstruct(path, checksum):
    """Append each CSV row reconstructed from Parquet to the decompressed-file hash."""
    count = 0
    with parquet.ParquetFile(path) as table:
        assert table.schema_arrow == SCHEMA
        for batch in table.iter_batches(batch_size=16384):
            lines = compute.binary_join_element_wise(*batch.columns, ',')
            checksum.update(('\n'.join(lines.to_pylist()) + '\n').encode('ascii'))
            count += batch.num_rows
    return count


def derive(directory, manifest, name, output):
    """Partition a single whole CSV, then verify its publisher checksum from the tables."""
    receipt, original = preflight(directory, manifest, name)
    workplace, kind, job_type, year = FILE_NAME.fullmatch(name).groups()
    assert receipt['coverage_start'][:4] == receipt['coverage_end'][:4] == year
    prefix = name.removesuffix('.csv.gz')
    destination = output / prefix
    destination.mkdir(parents=True, exist_ok=False)
    parts = []
    options = arrow_csv.ConvertOptions(column_types=SCHEMA, strings_can_be_null=False)
    read_options = arrow_csv.ReadOptions(block_size=BLOCK_BYTES, encoding='ascii')
    with arrow_csv.open_csv(original, read_options=read_options, convert_options=options) as reader:
        assert reader.schema == SCHEMA
        finished = False
        while not finished:
            path = destination / f'part-{len(parts):04d}.parquet'
            records = 0
            with parquet.ParquetWriter(path, SCHEMA, compression='zstd', version='2.6') as writer:
                for group in range(GROUPS_PER_PART):
                    batch = next(reader, None)
                    if batch is None:
                        finished = True
                        break
                    validate_fields(batch, kind)
                    writer.write_batch(batch)
                    records += batch.num_rows
            if not records and parts:
                path.unlink()  # EOF exactly on the part boundary; no source rows in this temporary file.
                break
            assert path.stat().st_size < MAX_BYTES
            parts.append(dict(file=path.name, records=records, bytes=path.stat().st_size, sha256=digest(path)))
    checksum = hashlib.sha256(HEADER)
    for entry in parts:
        assert reconstruct(destination / entry['file'], checksum) == entry['records']
    assert checksum.hexdigest() == receipt['publisher_checksum_decompressed_sha256'], name
    rows = sum(entry['records'] for entry in parts)
    assert rows == receipt['block_pair_records']
    save_json(destination / 'checks.json', dict(original=name, source_sha256=receipt['sha256'],
              reconstructed_csv_sha256=checksum.hexdigest(), records=rows, fields=FIELDS,
              native_geography='directed census tabulation block pair', workplace=workplace,
              year=year, job_type=job_type, state_file_part=kind, parts=parts,
              suppression_markers=0, missing_cells=0, parser_sha256=digest(Path(__file__))))
    return rows


def main():
    """Process a bounded number of unregistered originals for one published edition."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('year')
    parser.add_argument('output', type=Path)
    parser.add_argument('--limit', type=int, required=True)
    args = parser.parse_args()
    assert __debug__ and args.limit > 0 and re.fullmatch('[0-9]{4}', args.year)
    output = args.output.resolve()
    assert not output.is_relative_to(SNAPSHOTS.parent.resolve())
    directory = SNAPSHOTS / args.snapshot / ROW
    manifest = json.loads((directory / MANIFEST).read_bytes())
    assert manifest['snapshot'] == args.snapshot
    names = sorted(name for name in manifest['external_originals'] if name.endswith('_' + args.year + '.csv.gz'))
    assert names
    started = time.monotonic()
    processed = 0
    for name in names:
        if (directory / 'wide' / name.removesuffix('.csv.gz') / 'checks.json').is_file():
            continue
        records = derive(directory, manifest, name, output)
        processed += 1
        print(name, records, 'native records reconstructed;', round(time.monotonic() - started), 'seconds', flush=True)
        if processed == args.limit:
            break


if __name__ == '__main__':
    main()
