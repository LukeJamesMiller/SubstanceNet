"""Write domestic County Business Patterns long tables in ordered, Git-sized partitions."""
import argparse
from collections import Counter
import csv
import gzip
import io
import json
from itertools import islice
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic
from zipfile import ZipFile

from derive_island_business_patterns import (LONG, MANIFEST, NOISED, PROFILE, ROW, SIZE_MARKER,
    SNAPSHOTS, definitions, digest, save_json, screen, treatment)

PART_RECORDS = 200000
REPORT_INTERVAL = 50000


def write_partition(table, rows, measures, dimensions, periods, release, counts, areas, prior, started):
    """Write each source cell with its full context; assert the unquoted TSV is lossless."""
    with table.open('wb') as raw, gzip.GzipFile(filename='', fileobj=raw, mode='wb', compresslevel=4, mtime=0) as compressed, io.TextIOWrapper(compressed, encoding='ascii') as output:
        output.write('\t'.join((*LONG, *dimensions))+'\n')
        count = 0
        for count, record in enumerate(rows, 1):
            assert None not in record and all(value.isascii() or value == '' for value in record.values())
            assert not any(char in value for value in record.values() for char in '\t\r\n')
            code = record['fipstate']+record['fipscty']
            assert len(code) == 5 and code.isdigit()
            geography = 'county_unspecified' if record['fipscty'] == '999' else 'county'
            areas[geography] += 1
            prefix = f'{geography}\t{code}\tnot stated\t'
            context = '\t'.join(record[name] for name in dimensions)
            suffix = f'\t{release}\t{prior+count}\t{context}\n'
            for name in measures:
                number, flag = treatment(name, record)
                counts[flag] += 1
                output.write(prefix+periods[name]+f'\t{name}\t{record[name]}\t{number}\t{flag}'+suffix)
            if count % REPORT_INTERVAL == 0:
                print(f'Wrote {prior+count} records in {monotonic()-started:.1f}s', flush=True)
    return count


def verify_partition(table, original, fields, measures, dimensions, start, count):
    """Read back the partition and independently recover every parsed source field in order."""
    with gzip.open(table, 'rt', encoding='ascii') as stream:
        assert stream.readline().rstrip('\n').split('\t') == list(LONG)+dimensions
        for position in range(start+1, start+count+1):
            rebuilt = {}
            for name in measures:
                cell = stream.readline().rstrip('\n').split('\t')
                assert cell[5] == name and cell[10] == str(position)
                if not rebuilt:
                    context = cell[11:]
                    rebuilt.update(zip(dimensions, context, strict=True))
                assert cell[11:] == context and cell[1] == rebuilt['fipstate']+rebuilt['fipscty']
                rebuilt[name] = cell[6]
                assert tuple(cell[7:9]) == treatment(name, rebuilt)
            assert [rebuilt[name] for name in fields] == next(original)
        assert not stream.readline()


def derive(label, year):
    """Use the edition layout, then check source counts and flags before registering outputs."""
    directory = SNAPSHOTS/label/ROW
    prefix = f'cbp{year%100:02}co'
    path = directory/(prefix+'.zip')
    manifest = json.loads((directory/MANIFEST).read_text())
    side = json.loads(path.with_suffix('.zip.sidecar.json').read_text())
    facts = json.loads((directory/PROFILE).read_text())[path.name]
    checksum = digest(path.read_bytes())
    assert checksum == side['sha256'] == facts['sha256'] == manifest['files'][path.name]
    started = monotonic()
    counts = Counter()
    areas = Counter()
    with TemporaryDirectory(dir=directory) as scratch, ZipFile(path) as archive:
        staging = Path(scratch)
        with io.TextIOWrapper(archive.open(prefix+'.txt'), newline='') as source, io.TextIOWrapper(archive.open(prefix+'.txt'), newline='') as comparison:
            reader = csv.DictReader(source)
            original = csv.reader(comparison)
            assert reader.fieldnames == facts['fields'] == next(original)
            fields = [name.lower() for name in reader.fieldnames]
            reader.fieldnames = fields
            measures = [*NOISED, *fields[fields.index('est'):fields.index('n1000_4')+1]]
            dimensions = [name for name in fields if name not in measures]
            periods = dict.fromkeys(measures, f'{year}-01-01\t{year}-12-31')
            periods.update(emp='\t', qp1=f'{year}-01-01\t{year}-03-31')
            prior = 0
            while prior < facts['records']:
                table = staging/f'{prefix}-from-{prior+1:07}.tsv.gz'
                count = write_partition(table, islice(reader, PART_RECORDS), measures, dimensions, periods,
                                        side['release'], counts, areas, prior, started)
                assert count == min(PART_RECORDS, facts['records']-prior)
                verify_partition(table, original, fields, measures, dimensions, prior, count)
                prior += count
            assert next(reader, None) is None and next(original, None) is None
        withheld = sum(tally.get('D', 0)+tally.get('S', 0) for tally in facts['noise_flag_counts'].values())
        assert counts['suppressed_by_source'] == withheld and counts[SIZE_MARKER] == facts['size_class_N_cells']
        assert sum(counts.values()) == prior*len(measures)
        save_json(staging/(prefix+'-variables.json'), definitions(year, measures))
        save_json(staging/(prefix+'-issues.json'), dict(original=path.name, sha256=checksum, records=prior,
            geographic_records=areas, measure_cells=counts, reference_year_roster_exceptions=facts['reference_year_roster_exceptions'],
            geography='County code 999 is unspecified. Boundary vintage not established.',
            timing='Employment covers the pay period including March 12. Its exact dates are not stated.',
            flags='D and S qualify printed zeros as withheld. G, H and J identify noise infusion. N means not available or not comparable. Absent industries are not zeros.'))
        for artifact in sorted(staging.iterdir()):
            payload = artifact.read_bytes()
            screen(payload)
            assert len(payload) < 100000000
            manifest['files'][artifact.name] = digest(payload)
            artifact.replace(directory/artifact.name)
    save_json(directory/MANIFEST, manifest)
    print(f'{year}: reconstructed {prior} records, {dict(counts)}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('year', type=int)
    arguments = parser.parse_args()
    derive(arguments.snapshot, arguments.year)
