"""Reconstruct each companion CAINC35 file, keeping its distinct published geography."""
import argparse
from collections import Counter
import csv
import hashlib
import io
import json
from time import monotonic
from zipfile import ZipFile

from bea_transfer_receipts import (
    ARCHIVE_HASH, AUDIT, HEADER, MEMBER, NAME, ROW, SNAPSHOTS, derive_member, digest,
    kind, save_json,
)

STATISTICAL_AREAS = {'CSA':'combined statistical area','MDIV':'metropolitan division',
                     'MIC':'micropolitan statistical area','MSA':'metropolitan statistical area'}
PORTIONS = {'998':'metropolitan portion','999':'nonmetropolitan portion'}
OUTPUT = 'companions'
ISSUES = 'companion-issues.json'
EXPECTED_FILES = 57
EXPECTED_RECORDS = 104903


def geography(family, code, name):
    """Use the file and the published name; statistical area codes are not county identifiers."""
    if family in STATISTICAL_AREAS:
        unit = STATISTICAL_AREAS[family]
        assert '('+unit+')' in name.lower()
        return unit
    if family == 'PORT' and code[-3:] in PORTIONS:
        portion = PORTIONS[code[-3:]]
        assert '('+portion+')' in name.lower()
        return portion
    return kind(code)


def record_fingerprints(archive, member):
    """Compare parsed fields without conflating codes from distinct geographic levels."""
    with io.TextIOWrapper(archive.open(member),encoding='cp1252',newline='') as stream:
        reader = csv.reader(stream)
        assert tuple(next(reader)) == HEADER
        for record in reader:
            if len(record)==len(HEADER):
                yield hashlib.sha256(json.dumps(record,ensure_ascii=False).encode()).digest()
            else:
                assert len(record)==1


def companions(directory, archive):
    """Write independent ordered long tables, validate them, and measure actual overlap."""
    started = monotonic()
    variables = json.loads((directory/'variables.json').read_text())
    all_areas = set(record_fingerprints(archive,MEMBER))
    assert len(all_areas)==73600
    output = directory/OUTPUT
    output.mkdir(exist_ok=True)
    details = {}
    totals = Counter()
    families = (*AUDIT['JURISDICTIONS'],*STATISTICAL_AREAS,'US','PORT')
    members = {AUDIT['STATE_MEMBER_FORMAT'].format(family) for family in families}
    assert members|{MEMBER} == {name for name in archive.namelist() if name.endswith('.csv')}
    for family in sorted(families):
        member = AUDIT['STATE_MEMBER_FORMAT'].format(family)
        flags,codes,trailer,records = derive_member(archive,directory,member,
            lambda code,name: geography(family,code,name),variables,output/(family+'-layout.csv.gz'),
            output/(family+'.csv.gz'),output/(family+'-schema.json'))
        repeated = sum(signature in all_areas for signature in record_fingerprints(archive,member))
        details[member] = dict(records=records,value_flags=flags,identical_all_areas_records=repeated,
                               county_or_combination_codes=len(codes))
        totals.update(dict(records=records,identical_all_areas_records=repeated))
        totals.update(flags)
        print(f'{monotonic()-started:.1f}s: verified {len(details)}/{EXPECTED_FILES} {member}',flush=True)
    assert len(details)==EXPECTED_FILES and totals['records']==EXPECTED_RECORDS
    assert totals['missing_in_source']==101448
    save_json(directory/ISSUES,dict(input_sha256=ARCHIVE_HASH,member_counts=details,totals=totals,
        suppression_markers=0,unavailable='(NA) Not available.',geography='Codes are strings. Metropolitan and nonmetropolitan portions, combined statistical areas, metropolitan divisions, and metro and micro areas are not counties.',
        vintage='No common boundary vintage assigned.',release='November 16, 2023; no figures after 2022.'))


def extend_snapshot(label):
    """Add companion reconstructions to the existing incomplete snapshot without refetching."""
    directory = SNAPSHOTS/label/ROW
    manifest = json.loads((directory/'manifest.json').read_text())
    assert digest((directory/NAME).read_bytes()) == manifest['files'][NAME] == ARCHIVE_HASH
    with ZipFile(directory/NAME) as archive:
        companions(directory,archive)
    issues = json.loads((directory/'issues.json').read_text())
    issues['other_members'] = 'See companion-issues.json for the 57 separate member reconstructions.'
    save_json(directory/'issues.json',issues)
    paths = [directory/ISSUES,directory/'issues.json',*(directory/OUTPUT).iterdir()]
    for path in sorted(paths):
        manifest['files'][str(path.relative_to(directory))] = digest(path.read_bytes())
    save_json(directory/'manifest.json',manifest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    extend_snapshot(parser.parse_args().snapshot)
