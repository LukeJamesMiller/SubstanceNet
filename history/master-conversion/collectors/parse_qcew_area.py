"""Parse the next bounded partition of the registered QCEW By Area archives. No network access."""
import argparse
import calendar
from collections import Counter
from contextlib import ExitStack
import csv
from functools import cache
import gzip
import io
import json
from pathlib import Path
import re
import time
import zipfile

from census_gazetteer import SNAPSHOTS, save_json
from drive_handoff_transfer import PRIVATE, RECEIPTS
from index_changed_source import index
from qcew_by_area import ROW, digest

LIMIT = 80_000_000  # Sum of uncompressed member sizes per batch, not a source filter.
MAX_PRIVATE_PARTITIONS = 128
LAYOUT = 'naics-based-quarterly-layout-csv.csv'
COLUMNS = 'geo_type geo_code geo_vintage period_start period_end variable value_as_published value value_flag source_release context_id'.split()
NUMERIC = re.compile(r'-?\d+(?:\.\d+)?')
GROUP = ('disclosure_code','lq_disclosure_code','oty_disclosure_code')
FLAGS = {'':'observed','N':'group_nondisclosure','-':'undocumented_disclosure_dash'}
STATE = re.compile(r'\d{2}000')
COUNTY = re.compile(r'\d{5}')


def quantities():
    """Read publisher definitions, retaining actual field names from the CSV data header."""
    path, = PRIVATE.glob('*/'+LAYOUT)
    receipt = json.loads((RECEIPTS/(path.parent.name+'.json')).read_bytes())
    assert digest(path)==receipt['sha256'] and path.stat().st_size==receipt['file_bytes']
    with path.open(encoding='ascii',newline='') as stream:
        layout = list(csv.DictReader(stream))
    assert len(layout)==47
    for field in layout:
        field['variable'] = field['field_name'].replace('qtrly_estabs','qtrly_estabs_count')
    return layout,receipt


@cache
def dates(year,quarter,month):
    """Return the individual employment month or the quarter for a quarterly measure."""
    first = 3*int(quarter)-2
    last = first+2
    if month:
        first = last = first+int(month)-1
    return f'{year}-{first:02}-01',f'{year}-{last:02}-{calendar.monthrange(int(year),last)[1]:02}'


def geography(code):
    """Retain other published BLS areas as areas, never assign them to counties."""
    if STATE.fullmatch(code):
        return 'state'
    if COUNTY.fullmatch(code) and not code.endswith('999'):
        return 'county'
    return 'bls_area'


def outfile(stack,path):
    """Write deterministic gzip without materializing uncompressed tables."""
    stream = stack.enter_context(gzip.GzipFile(path,'wb',compresslevel=5,mtime=0))
    return csv.writer(stack.enter_context(io.TextIOWrapper(stream,encoding='utf8',newline='')))


def source_rows(archive,names,header):
    """Parse all member records in archive order and assert the schema and area for each one."""
    for name in names:
        code = Path(name).name.split(' ')[1]
        with archive.open(name) as raw, io.TextIOWrapper(raw,encoding='latin1',newline='') as stream:
            reader = csv.reader(stream)
            assert next(reader)==header,name
            for record in reader:
                assert len(record)==len(header) and record[0]==code and record[5]==name[:4] and record[6] in ('1','2','3','4')
                yield name,record


def partition(directory,archive,names,prefix,release,layout):
    """Keep every identifying field in context; write one long record per numeric source field."""
    header = [field['variable'] for field in layout]
    categorical = [pos for pos,field in enumerate(layout) if field['data_type']=='Text']
    measures = []
    for pos,field in enumerate(layout):
        if field['data_type']=='Text':
            continue
        assert field['data_type']=='Numeric'
        variable = header[pos]
        match = re.search(r'month([123])_emplvl',variable)
        group = GROUP[1] if variable.startswith('lq_') else GROUP[2] if variable.startswith('oty_') else GROUP[0]
        measures.append((pos,variable,match[1] if match else '',header.index(group)))
    cells = directory/(prefix+'-values.csv.gz')
    context = directory/(prefix+'-context.csv.gz')
    counts,flags,codes,quarters = Counter(),Counter(),Counter(),Counter()
    started = time.monotonic()
    with ExitStack() as stack:
        writer = outfile(stack,cells)
        writer.writerow(COLUMNS)
        identifiers = outfile(stack,context)
        identifiers.writerow(['context_id','member']+[header[pos] for pos in categorical])
        for ordinal,(name,record) in enumerate(source_rows(archive,names,header),1):
            identifiers.writerow([ordinal,name]+[record[pos] for pos in categorical])
            code,year,quarter = record[0],record[5],record[6]
            area = geography(code)
            counts[code]+=1
            quarters[quarter]+=1
            for group in GROUP:
                codes[group+':'+record[header.index(group)]]+=1
            for pos,variable,month,disclosure in measures:
                start,end = dates(year,quarter,month)
                value = record[pos]
                assert NUMERIC.fullmatch(value), (name,variable)
                flag = FLAGS[record[disclosure]]
                writer.writerow((area,code,'not stated',start,end,variable,value,value,flag,release,ordinal))
                flags[flag]+=1
            if ordinal%50000==0:
                print(ordinal,'source rows;',round(time.monotonic()-started),'seconds',flush=True)
    # Reconstruct all 47 fields from the two saved tables and compare to each parsed source row.
    with gzip.open(cells,'rt',newline='') as stream,gzip.open(context,'rt',newline='') as keys:
        values,identifiers = csv.reader(stream),csv.reader(keys)
        assert next(values)==COLUMNS
        next(identifiers)
        for ordinal,(name,original) in enumerate(source_rows(archive,names,header),1):
            key,member,*fields = next(identifiers)
            assert key==str(ordinal) and member==name
            restored = ['']*len(header)
            for pos,field in zip(categorical,fields,strict=True):
                restored[pos]=field
            for pos,variable,month,disclosure in measures:
                area,code,vintage,start,end,field,raw,numeric,flag,source,key = next(values)
                assert (field,key,code,source)==(variable,str(ordinal),original[0],release)
                assert flag==FLAGS[original[disclosure]] and raw==numeric
                assert (start,end)==dates(original[5],original[6],month)
                restored[pos]=raw
            assert restored==original
        assert next(values,None) is None and next(identifiers,None) is None
    return dict(members=names,source_rows=ordinal,area_counts=counts,quarter_counts=quarters,group_codes=codes,long_cells=sum(flags.values()),cell_flags=flags)


def verified_identity(path, expected, verified):
    """Hash an immutable staging file once; reject observed stat changes within the batch."""
    before = path.stat()
    identity = (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns, before.st_ctime_ns, expected)
    if path in verified:
        assert verified[path] == identity, path
    else:
        assert digest(path) == expected, path
        after = path.stat()
        assert before.st_ino == after.st_ino and before.st_ctime_ns == after.st_ctime_ns
        verified[path] = identity


def run(label, private_output=None, prior_parts=(), verified=None, wide=False, release_year=None):
    """Find the next contiguous unread block; advance only after reconstruction and indexing."""
    directory = SNAPSHOTS/label/ROW
    destination = directory
    if private_output is not None:
        destination = private_output.resolve()
        assert not destination.is_relative_to(SNAPSHOTS.parent.resolve())
    manifest = json.loads((directory/'manifest.json').read_bytes())
    layout,receipt = quantities()
    for release,entry in sorted(manifest['external_originals'].items()):
        if release_year and release[:4] != release_year:
            continue
        if not release.endswith('.zip'):
            continue
        path = PRIVATE/entry['drive_file_id']/release
        previous = []
        for check in sorted(directory.glob(release[:4]+'-part-*-checks.json')):
            previous.extend(json.loads(check.read_bytes())['members'])
        # Advance within a private batch using only finished, reconstructed parts.
        for prior in prior_parts:
            for check in sorted(prior.glob(release[:4]+'-part-*-checks.json')):
                previous.extend(json.loads(check.read_bytes())['members'])
        with zipfile.ZipFile(path) as archive:
            inventory = [info for info in archive.infolist() if info.filename.endswith('.csv')]
            assert [info.filename for info in inventory[:len(previous)]]==previous
            pending = inventory[len(previous):]
            if not pending:
                continue
            # Create a partition only when the archive has pending members.
            if private_output is not None:
                destination.mkdir(parents=True, exist_ok=False)
            verified_identity(path, entry['sha256'], verified if verified is not None else {})
            names,size = [],0
            for info in pending:
                if names and size+info.file_size>LIMIT:
                    break
                size+=info.file_size
                names.append(info.filename)
            prefix = f'{release[:4]}-part-{len(previous):05}'
            if wide:
                assert private_output is not None
                from qcew_wide_partition import partition as write_wide
                result = write_wide(destination,archive,names,prefix,release,layout)
            else:
                result = partition(destination,archive,names,prefix,release,layout)
        result.update(source_sha256=entry['sha256'],layout_sha256=receipt['sha256'],archive_csv_members=len(inventory),uncompressed_member_bytes=size)
        save_json(destination/(prefix+'-checks.json'),result)
        if private_output is not None:
            # The coordinator checks the contiguous source-member interval before import.
            outputs = {path.name: digest(path) for path in destination.iterdir()}
            save_json(destination/'partition-hashes.json', outputs)
            print(prefix,len(names),result['source_rows'],result['long_cells'],flush=True)
            return True
        save_json(directory/'variables.json',dict(fields=layout,layout_receipt='collection_records/drive/transfers/'+receipt['drive_file_id']+'.json',notes='The BLS layout calls establishment counts qtrly_estabs; the By Area CSV adds _count. Location quotients are ratios; pct_chg fields are percentages. Employment fields count jobs, establishment fields count establishments, wage and contribution amounts are dollars. Month-specific fields cover individual calendar months. N is a disclosure marker at group level, not evidence that every numeric cell in that group is suppressed. Dash disclosure codes are not defined in this layout. No published zero is replaced or interpreted as independently observed in a flagged group.'))
        for output in list(directory.glob(prefix+'-*'))+[directory/'variables.json']:
            manifest['files'][output.name]=digest(output)
        save_json(directory/'manifest.json',manifest)
        index(label,ROW)
        print(prefix,len(names),result['source_rows'],result['long_cells'])
        return
    if release_year:
        assert any(name.startswith(release_year) and name.endswith('.zip') for name in manifest['external_originals'])
    print('No unparsed members remain in the requested registered editions.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('--private-output',type=Path)
    parser.add_argument('--parts',type=int,default=1,choices=range(1, MAX_PRIVATE_PARTITIONS + 1))
    parser.add_argument('--wide', action='store_true', help='Write all native fields as lossless Parquet strings')
    parser.add_argument('--release-year', help='Schedule one registered edition independently')
    arguments = parser.parse_args()
    if arguments.parts == 1:
        run(arguments.snapshot, arguments.private_output, wide=arguments.wide, release_year=arguments.release_year)
    else:
        assert arguments.private_output is not None
        prior_parts = []
        verified = {}
        for number in range(arguments.parts):
            output = arguments.private_output / f'partition-{number:02}'
            if not run(arguments.snapshot, output, prior_parts, verified, wide=arguments.wide, release_year=arguments.release_year):
                break
            prior_parts.append(output)
