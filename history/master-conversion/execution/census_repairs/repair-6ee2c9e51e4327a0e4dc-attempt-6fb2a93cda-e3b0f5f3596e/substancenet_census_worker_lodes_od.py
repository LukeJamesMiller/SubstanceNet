"""Positional OD CSV layout transcribed from retained LODES 8.5 spec, pp. 5–6."""
import re
from pathlib import PurePosixPath

SPEC = ('access_test/row_56/research_20261203T022819Z-35c5d659_f745f545cc0e/'
        'evidence/lodes-tech.response')
FIELDS = [
    dict(name='w_geocode', data_type='Char15', description='Workplace Census Block Code'),
    dict(name='h_geocode', data_type='Char15', description='Residence Census Block Code'),
    *[dict(name=name, data_type='Num', unit='jobs', description=meaning) for name, meaning in (
        ('S000', 'Total number of jobs'),
        ('SA01', 'Jobs for workers age 29 or younger'),
        ('SA02', 'Jobs for workers age 30 to 54'),
        ('SA03', 'Jobs for workers age 55 or older'),
        ('SE01', 'Jobs with earnings $1250/month or less'),
        ('SE02', 'Jobs with earnings $1251/month to $3333/month'),
        ('SE03', 'Jobs with earnings greater than $3333/month'),
        ('SI01', 'Jobs in Goods Producing industry sectors'),
        ('SI02', 'Jobs in Trade, Transportation, and Utilities industry sectors'),
        ('SI03', 'Jobs in All Other Services industry sectors'),
    )],
    dict(name='createdate', data_type='Char', description='Data creation date (YYYYMMDD), not observation date'),
]


def matches(target, document):
    name = PurePosixPath(target['path']).name
    match = re.fullmatch(r'([a-z]{2})_od_(?:main|aux)_JT0[0-5]_\d{4}\.csv\.gz', name)
    digest = document.get('sha256')
    return bool(match and target['format'] == 'csv.gz' and target.get('acquired', True)
                and document.get('file_name') == name
                and isinstance(digest, str) and re.fullmatch(r'[a-f0-9]{64}', digest)
                and target.get('sha256') == digest
                and document.get('source_address') ==
                f'https://lehd.ces.census.gov/data/lodes/LODES8/{match[1]}/od/{name}'
                and 'Release Format Version 8.5' in str(document.get('release', '')).splitlines())
