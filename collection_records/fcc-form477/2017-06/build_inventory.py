#!/usr/bin/env python3
"""Build the historical release inventory from the already saved FCC access evidence."""
import hashlib
import json
from pathlib import Path
import re
import sys

ROUTES = Path('access_test/row_50')
INITIAL = ROUTES / 'research_20261203T022819Z-35c5d659_04bab0d9fa1c/evidence'
SUPPLEMENT = ROUTES / 'research_20261203T193537Z-9fe6a610_93497959a100/evidence'
RELEASE_DATES = {
    '9tdg-7vpy': '2015-12-31', 'mx87-nb5s': '2016-06-30', 'jq92-z5tt': '2016-06-30',
    'b5f4-szwq': '2016-12-31', '9r8r-g7ut': '2017-06-30', 'pq3u-a6vs': '2017-12-31',
    'ehbi-rr4z': '2018-06-30', 'kydr-hyy5': '2018-12-31', 'c67e-jknh': '2019-06-30',
    'whue-6pnt': '2019-12-31', '4kuc-phrr': '2020-06-30', 'pp56-kd4g': '2020-06-30',
    'hicn-aujz': '2020-12-31', 'jdr4-3q4p': '2021-06-30',
}
EVIDENCE_COMMIT = 'a588fdb5d3e5b8f62d8bd3d604b63fe266b99a0e'


def main():
    """Record edition dates, exact catalog exports, dictionary and prior authorization."""
    repository = Path(sys.argv[1])
    catalog = json.loads((repository / INITIAL / 'opendata-catalog.body').read_bytes())
    releases = []
    terms = []
    for name in ('form477-profile.body', 'america-policy-current.body', 'robots-opendata.body'):
        relative = INITIAL / name
        digest = hashlib.sha256((repository / relative).read_bytes()).hexdigest()
        terms.append({'path': relative.as_posix(), 'sha256': digest, 'accepted_by_collector': False})
    for dataset in catalog['dataset']:
        if not dataset['title'].startswith('Fixed Broadband Deployment Data:'):
            continue
        export = [entry['downloadURL'] for entry in dataset['distribution']
                  if '/export.csv?' in entry.get('downloadURL', '')]
        if len(export) != 1:
            raise ValueError(f'Unexpected number of export routes for {dataset["title"]}')
        identifier = re.search(r'/views/([^/]+)/', export[0]).group(1)
        if identifier == '9r8r-g7ut':
            profile_path = INITIAL / 'form477-profile.body'
        elif identifier == 'kydr-hyy5':
            profile_path = INITIAL / 'form477-dec2018-profile.body'
        else:
            profile_path = SUPPLEMENT / f'profile-{identifier}.body'
        profile = json.loads((repository / profile_path).read_bytes())
        columns = profile['columns']
        first_column_counts = columns[0]['cachedContents']
        releases.append({'id': identifier, 'title': dataset['title'],
                         'observation_date': RELEASE_DATES[identifier], 'catalog_issue_date': dataset['issued'],
                         'profile_address': f'https://opendata.fcc.gov/api/views/{identifier}',
                         'profile_evidence': profile_path.as_posix(), 'license': profile.get('license'),
                         'catalog_license': dataset.get('license'), 'bulk_csv': export[0],
                         'cached_rows': int(first_column_counts['non_null']) + int(first_column_counts['null']),
                         'column_labels': [column['name'] for column in columns],
                         'column_ids': [column['fieldName'] for column in columns],
                         'eligible_for_pass': identifier == '9r8r-g7ut'})
        if identifier == '9r8r-g7ut':
            variables = [{'name': column['fieldName'], 'publisher_label': column['name'],
                          'publisher_definition': column.get('description'),
                          'publisher_data_type': column['dataTypeName'],
                          'unit': 'Mbps' if '(mbps)' in column['name'] else None} for column in columns]
            Path('variable_dictionary.json').write_text(json.dumps(variables, indent=2) + '\n')
    if {release['id'] for release in releases} != set(RELEASE_DATES):
        raise ValueError('Historical FCC inventory changed relative to saved access evidence')
    inventory = {'evidence_commit': EVIDENCE_COMMIT, 'terms': terms,
                 'attribution': 'FCC Wireless Competition Bureau. No FCC endorsement is implied.',
                 'releases': sorted(releases, key=lambda release: (release['observation_date'], release['id']))}
    Path('inventory.json').write_text(json.dumps(inventory, indent=2) + '\n')


if __name__ == '__main__':
    main()
