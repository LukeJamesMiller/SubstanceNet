"""Check the annual SAHIE release geography and record widths without altering the archives."""
import argparse
from collections import Counter
import csv
import io
import json
from zipfile import ZipFile

from census_health_insurance import SNAPSHOTS, ROW, digest, inventory, save_json
from check_gazetteer_codes import county_codes

FIELDS = ('year version statefips countyfips geocat agecat racecat sexcat iprcat NIPR nipr_moe NUI nui_moe '
          'NIC nic_moe PCTUI pctui_moe PCTIC pctic_moe PCTELIG pctelig_moe PCTLIIC pctliic_moe state_name county_name').split()
OUTPUT = 'annual-coverage.json'


def profile(label):
    """Read every source row and compare code strings to the available observation-year roster."""
    directory = SNAPSHOTS / label / ROW
    manifest_path = directory / 'manifest.json'
    manifest = json.loads(manifest_path.read_text())
    profiles = {}
    for year, name in inventory():
        checksum = digest((directory / name).read_bytes())
        assert checksum == manifest['files'][name]
        state_codes = set()
        county_identifiers = set()
        record_types = Counter()
        with ZipFile(directory / name) as archive:
            member, = archive.namelist()
            delimiter = ',' if member.endswith('.csv') else '|'
            with io.TextIOWrapper(archive.open(member), encoding='latin1', newline='') as stream:
                for line in stream:
                    if line.startswith('year' + delimiter):
                        break
                assert line.rstrip('\r\n').split(delimiter) == FIELDS + [''], name
                for record in csv.reader(stream, delimiter=delimiter):
                    assert len(record) == len(FIELDS) + 1 and not record[-1] and record[0] == str(year), name
                    state, county, level = record[2:5]
                    assert state.isdigit() and len(state) == 2 and county.isdigit() and len(county) == 3
                    if level == '40':
                        assert county == '000'
                        state_codes.add(state)
                    else:
                        assert level == '50' and county != '000'
                        county_identifiers.add(state + county)
                    record_types[level] += 1
        assert len(state_codes) == 51 and len(county_identifiers) > 3100
        roster = directory.parent / 'row_01' / f'all-geocodes-v{year}.xlsx'
        unmatched = sorted(county_identifiers - county_codes(roster)) if roster.exists() else 'roster unavailable'
        profiles[name] = dict(sha256=checksum, records_by_geocat=record_types, state_count=len(state_codes),
                              county_count=len(county_identifiers), absent_from_observation_year_roster=unmatched)
        print(name, record_types, len(county_identifiers), flush=True)
    save_json(directory / OUTPUT, profiles)
    manifest['files'][OUTPUT] = digest((directory / OUTPUT).read_bytes())
    save_json(manifest_path, manifest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    profile(parser.parse_args().snapshot)
